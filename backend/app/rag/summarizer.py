import json
import time
import requests
from langchain_text_splitters import RecursiveCharacterTextSplitter
from app.core.config import settings
from app.rag.loader import load_pdf_pages
from app.utils.logger import logger


def _estimate_tokens(text: str) -> int:
    return max(1, len(text) // 4)


def _call_ollama(prompt: str, num_predict: int | None = None) -> tuple[str, str]:
    options: dict = {"temperature": 0}
    if num_predict is not None:
        options["num_predict"] = num_predict
    payload = {
        "model": settings.OLLAMA_MODEL,
        "prompt": prompt,
        "stream": True,
        "options": options,
    }

    chunks = []
    completed = False
    done_reason = "stop"

    with requests.post(
        f"{settings.OLLAMA_BASE_URL}/api/generate",
        json=payload,
        stream=True,
        timeout=settings.OLLAMA_SUMMARIZE_TIMEOUT,
    ) as res:
        res.raise_for_status()
        for line in res.iter_lines(decode_unicode=True):
            if not line:
                continue
            try:
                data = json.loads(line)
            except json.JSONDecodeError as e:
                raise RuntimeError(f"Malformed JSON chunk from Ollama stream: {e}") from e

            if "response" in data:
                chunks.append(data["response"])
            if data.get("done") is True:
                completed = True
                done_reason = data.get("done_reason", "stop")
                break

    if not completed:
        raise RuntimeError("Incomplete stream from Ollama (stream ended before done=true).")

    return "".join(chunks).strip(), done_reason


def _generate_with_retry(prompt: str, initial_num_predict: int, label: str) -> str:
    t0 = time.perf_counter()
    result = _call_ollama(prompt, num_predict=initial_num_predict)
    if isinstance(result, tuple):
        text, done_reason = result
    else:
        text, done_reason = result, "stop"
    elapsed = time.perf_counter() - t0
    logger.info(f"{label} completed in {elapsed:.2f}s (done_reason={done_reason})")

    if done_reason == "length":
        retry_limit = int(initial_num_predict * 1.5)
        logger.warning(f"{label} truncated at {initial_num_predict} tokens; retrying with {retry_limit}")
        t1 = time.perf_counter()
        retry_res = _call_ollama(prompt, num_predict=retry_limit)
        if isinstance(retry_res, tuple):
            text, done_reason = retry_res
        else:
            text, done_reason = retry_res, "stop"
        logger.info(f"{label} retry completed in {time.perf_counter() - t1:.2f}s (done_reason={done_reason})")
        if done_reason == "length":
            raise RuntimeError(f"Summary generation truncated at {retry_limit} tokens for {label}.")

    return text


def _summary_instructions(summary_type: str) -> str:
    if summary_type == "detailed":
        return (
            "Generate a comprehensive, strictly grounded Detailed Summary using ONLY the text below. "
            "Never invent facts, figures, or technologies. Include:\n"
            "- Introduction and background\n"
            "- Main objectives\n"
            "- Important concepts\n"
            "- Technologies or methodologies\n"
            "- Key processes and functionalities\n"
            "- Important findings\n"
            "- Limitations (if mentioned; otherwise state 'Not specified in this document')\n"
            "- Conclusion"
        )
    if summary_type == "section":
        return (
            "Generate a strictly grounded Section-wise Summary organized by the actual structure of the text below. "
            "Do NOT invent section headings if none exist. For each identifiable section, provide:\n"
            "- Section heading\n"
            "- Main explanation\n"
            "- Important points\n"
            "- Relevant technical details\n"
            "- Page references (from the [Page X] tags)"
        )
    return (
        "Generate a concise, strictly grounded Quick Summary using ONLY the text below. "
        "Never invent facts. Include:\n"
        "- Document purpose\n"
        "- Main topic\n"
        "- Key points\n"
        "- Important findings\n"
        "- Overall conclusion"
    )


def _split_oversized_page(page_item: dict) -> list[dict]:
    text = (page_item.get("text") or "").strip()
    if not text:
        return []
    if _estimate_tokens(text) <= settings.SUMMARIZE_BATCH_TOKENS:
        return [{"page": page_item["page"], "text": text}]

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=settings.SUMMARIZE_BATCH_TOKENS * 4,
        chunk_overlap=0,
        separators=["\n\n", "\n", ". ", " ", ""],
    )
    return [
        {"page": page_item["page"], "text": part.strip()}
        for part in splitter.split_text(text)
        if part.strip()
    ]


def _batch_pages(pages: list[dict]) -> list[list[dict]]:
    normalized = []
    for p in pages:
        normalized.extend(_split_oversized_page(p))

    batches = []
    current_batch = []
    current_tokens = 0
    for p in normalized:
        p_tokens = _estimate_tokens(p["text"])
        if current_batch and current_tokens + p_tokens > settings.SUMMARIZE_BATCH_TOKENS:
            batches.append(current_batch)
            current_batch = [p]
            current_tokens = p_tokens
        else:
            current_batch.append(p)
            current_tokens += p_tokens
    if current_batch:
        batches.append(current_batch)
    return batches


def _split_batch_in_half(batch: list[dict]) -> tuple[list[dict], list[dict]]:
    if len(batch) > 1:
        mid = len(batch) // 2
        return batch[:mid], batch[mid:]
    item = batch[0]
    text = item["text"]
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=max(200, len(text) // 2 + 50),
        chunk_overlap=0,
        separators=["\n\n", "\n", ". ", " ", ""],
    )
    parts = [p.strip() for p in splitter.split_text(text) if p.strip()]
    if len(parts) <= 1:
        mid = len(text) // 2
        parts = [text[:mid].strip(), text[mid:].strip()]
    mid_p = len(parts) // 2
    left = [{"page": item["page"], "text": p} for p in parts[:mid_p] if p]
    right = [{"page": item["page"], "text": p} for p in parts[mid_p:] if p]
    return left, right


def _summarize_batch_with_split(batch: list[dict], filename: str, label: str, depth: int = 0) -> list[str]:
    context = "\n\n".join(f"[Page {p['page']}] {p['text'].strip()}" for p in batch)
    map_prompt = (
        f"Write concise, information-dense bullet notes (target 150-200 words) from {filename} using ONLY the text below. "
        "Preserve actual section headings, technologies, API names, numbers/specs, workflows, and [Page X] tags. "
        "No introduction, no repetition, no filler, no conclusion.\n\n"
        f"{context}\n\nNotes:"
    )
    try:
        return [_generate_with_retry(map_prompt, settings.SUMMARIZE_MAP_MAX_TOKENS, label)]
    except RuntimeError:
        if depth >= 2:
            raise
        left, right = _split_batch_in_half(batch)
        if not left or not right:
            raise
        logger.warning(f"{label} remained truncated; splitting into sub-batches (depth={depth + 1})")
        notes = []
        notes.extend(_summarize_batch_with_split(left, filename, f"{label}.1", depth + 1))
        notes.extend(_summarize_batch_with_split(right, filename, f"{label}.2", depth + 1))
        return notes


def _hierarchical_reduce(notes: list[str], filename: str, instructions: str, group_size: int = 3, level: int = 1) -> str:
    """Combine intermediate summaries in groups so the final reduction stays concise and grounded."""
    if len(notes) <= group_size:
        combined = "\n\n".join(f"[Part {i}]\n{txt}" for i, txt in enumerate(notes, 1))
        reduce_prompt = (
            f"{instructions}\n"
            "Combine all parts below without repeating duplicate points. "
            "Keep the output concise while preserving actual section headings, technical details, numbers, and [Page X] references.\n\n"
            f"Combined Document Notes ({filename}):\n{combined}\n\nFinal Summary:"
        )
        return _generate_with_retry(reduce_prompt, settings.SUMMARIZE_FINAL_MAX_TOKENS, f"Final reduce ({filename})")

    groups = [notes[i : i + group_size] for i in range(0, len(notes), group_size)]
    logger.info(f"Hierarchical reduction level {level}: {len(notes)} notes -> {len(groups)} group(s)")
    group_summaries = []
    for g_idx, grp in enumerate(groups, 1):
        grp_text = "\n\n".join(f"[Note {i}]\n{txt}" for i, txt in enumerate(grp, 1))
        grp_prompt = (
            f"Merge these notes from {filename} (Group {g_idx}/{len(groups)}) into one concise, grounded summary. "
            "Preserve all actual section headings, technologies, API names, numbers/specs, workflows, and [Page X] references. "
            "Do not invent facts or omit key technical details.\n\n"
            f"{grp_text}\n\nGroup Summary:"
        )
        group_summaries.append(
            _generate_with_retry(grp_prompt, settings.SUMMARIZE_GROUP_MAX_TOKENS, f"Group {level}.{g_idx}/{len(groups)}")
        )

    return _hierarchical_reduce(group_summaries, filename, instructions, group_size=group_size, level=level + 1)


def _assemble_section_summary(notes: list[str], filename: str) -> str:
    """Deterministically assemble map notes in document order without LLM reduction."""
    seen_lines = set()
    sections = []
    for idx, note in enumerate(notes, 1):
        cleaned_lines = []
        for raw_line in note.splitlines():
            line = raw_line.strip()
            if not line:
                continue
            norm = line.lower()
            if norm in seen_lines:
                continue
            seen_lines.add(norm)
            cleaned_lines.append(line)
        if cleaned_lines:
            sections.append("\n".join(cleaned_lines))
    header = f"## Section-wise Summary: {filename}\n\n"
    return header + "\n\n".join(sections)


def summarize_document(file_path: str, filename: str, doc_id: str, summary_type: str = "quick") -> tuple[str, list[dict]]:
    pages = load_pdf_pages(file_path)
    if not pages:
        raise ValueError("No extractable text found in this PDF (it may be empty or scanned).")

    batches = _batch_pages(pages)
    logger.info(f"Summarizing {filename} ({len(pages)} pages, {len(batches)} batch(es), type={summary_type})")

    instructions = _summary_instructions(summary_type)

    if len(batches) == 1:
        context = "\n\n".join(f"[Page {p['page']}] {p['text'].strip()}" for p in batches[0])
        prompt = f"{instructions}\n\nDocument ({filename}):\n{context}\n\nSummary:"
        summary = _generate_with_retry(prompt, settings.SUMMARIZE_FINAL_MAX_TOKENS, f"Final summary ({filename})")
    else:
        intermediate = []
        for idx, batch in enumerate(batches, 1):
            intermediate.extend(
                _summarize_batch_with_split(batch, filename, f"Batch {idx}/{len(batches)}")
            )

        if summary_type == "section":
            summary = _assemble_section_summary(intermediate, filename)
        else:
            summary = _hierarchical_reduce(intermediate, filename, instructions, group_size=3)

    source_details = [
        {
            "doc_id": doc_id,
            "filename": filename,
            "page": p["page"],
            "supporting_passage": p["text"].strip()[:240],
        }
        for p in pages[:6]
    ]
    return summary, source_details
