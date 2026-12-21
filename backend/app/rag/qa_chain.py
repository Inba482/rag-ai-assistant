import requests
from transformers import pipeline
from fastapi import HTTPException
from app.core.config import settings
from app.utils.logger import logger
from app.rag.vector_store import load_vector_store


_flan_t5_llm = None


def get_flan_t5_llm():
    """Lazy-load FLAN-T5-base only when explicitly selected or used as fallback."""
    global _flan_t5_llm
    if _flan_t5_llm is None:
        logger.info("Loading HuggingFace LLM (flan-t5-base)")
        _flan_t5_llm = pipeline(
            "text2text-generation",
            model="google/flan-t5-base",
            max_length=512
        )
    return _flan_t5_llm


def _is_comparison_question(question: str) -> bool:
    q = question.lower()
    keywords = ("compare", "comparison", "difference", "differences", "similarities", "versus", " vs ")
    return any(kw in q for kw in keywords)


def _parse_answer_and_followups(raw_text: str, original_question: str) -> tuple[str, list[str]]:
    """Safely extract optional FOLLOW_UP_QUESTIONS without ever failing the main answer."""
    try:
        marker = "FOLLOW_UP_QUESTIONS:"
        if marker not in raw_text:
            return raw_text.strip(), []

        answer_part, followup_part = raw_text.split(marker, 1)
        clean_answer = answer_part.strip()

        lower_ans = clean_answer.lower()
        if (
            "couldn't find sufficient information" in lower_ans
            or "i don't know" in lower_ans
            or "not found in the selected documents" in lower_ans
        ):
            return clean_answer, []

        orig_norm = original_question.strip().lower()
        questions = []
        for line in followup_part.splitlines():
            q = line.strip().lstrip("-*0123456789.) ").strip()
            if not q or len(q) < 8:
                continue
            if q.lower() == orig_norm:
                continue
            if q not in questions:
                questions.append(q)
            if len(questions) >= 3:
                break
        return clean_answer, questions
    except Exception:
        return raw_text.strip(), []


def _build_retrieval_query(question: str, conversation_history: list[dict] | None) -> str:
    """Expand pronoun/reference follow-up queries with the previous turn's topic for FAISS retrieval."""
    if not conversation_history:
        return question
    q_lower = f" {question.lower()} "
    ref_markers = (
        " it ", " its ", " that ", " this ", " they ", " them ", " their ",
        " second ", " first ", " third ", " previous ", " earlier ", " above ", " discussed ",
    )
    if any(m in q_lower for m in ref_markers) or len(question.split()) <= 6:
        last_turn = conversation_history[-1]
        prev_q = (last_turn.get("question") or "").strip()
        prev_a = (last_turn.get("answer") or "").strip()[:220]
        return f"{prev_q} {prev_a} {question}".strip()
    return question


def _format_history(conversation_history: list[dict] | None, max_tokens: int) -> str:
    """Format recent conversation turns chronologically within max_tokens."""
    if not conversation_history:
        return ""
    blocks = []
    used = 0
    for turn in reversed(conversation_history):
        q = (turn.get("question") or "").strip()
        a = (turn.get("answer") or "").strip()
        entry = f"User: {q}\nAssistant: {a}"
        tokens = max(1, len(entry) // 4)
        if blocks and used + tokens > max_tokens:
            break
        blocks.append(entry)
        used += tokens
    blocks.reverse()
    return "\n\n".join(blocks)


def _build_prompt_and_sources(
    question: str,
    relevant: list,
    safe_max_tokens: int,
    tokenizer=None,
    conversation_history: list[dict] | None = None,
) -> tuple[str, list[str], list[dict], str | None]:
    if _is_comparison_question(question):
        prompt_prefix = (
            "Answer using ONLY the retrieved context below. Never invent facts or use outside knowledge. "
            "If an attribute is missing for a document, state 'Not specified in this document.' "
            "If documents contradict each other, state both statements with their source names and page numbers. "
            "If the answer is not in the context, say \"I couldn't find sufficient information about this in the selected documents.\"\n"
            "Structure your comparison with:\n"
            "1. Overview\n2. Similarities\n3. Differences\n4. Important Findings\n5. Final Comparison Summary\n"
            "Use a Markdown table when comparing technical specifications or multiple attributes.\n\n"
            "Context:\n"
        )
    else:
        prompt_prefix = (
            "Answer using ONLY the retrieved context below. Never invent facts, dates, names, or technologies, "
            "and never use general knowledge as if it came from the documents. "
            "If only part of the answer is available, provide the supported part and clearly state what is missing. "
            "If documents contradict each other, identify the disagreement and attribute each statement to its source. "
            "If the answer is not in the context, say \"I couldn't find sufficient information about this in the selected documents.\"\n\n"
            "Context:\n"
        )
    history_text = _format_history(conversation_history, settings.MAX_HISTORY_TOKENS)
    history_block = (
        "Conversation History (for resolving references only, NOT verified document evidence):\n"
        f"{history_text}\n\n"
        if history_text
        else ""
    )
    prompt_suffix = f"\n\n{history_block}Question:\n{question}\n\nAnswer:"

    def count_tokens(text: str, add_special: bool = False) -> int:
        if tokenizer:
            return len(tokenizer.encode(text, add_special_tokens=add_special))
        return max(1, len(text) // 4)

    base_tokens = count_tokens(prompt_prefix + prompt_suffix, add_special=True)
    if base_tokens >= safe_max_tokens - 20:
        return "", [], [], (
            f"Your question is too long for the model's {safe_max_tokens}-token input limit. "
            "Please shorten your question and try again."
        )

    available_context_tokens = safe_max_tokens - base_tokens
    seen_texts = set()
    context_parts = []
    used_sources = []
    source_details = []
    total_context_tokens = 0
    sep_tokens = count_tokens("\n\n")

    for doc, score in relevant:
        text = doc.page_content.strip()
        if not text or text in seen_texts:
            continue
        seen_texts.add(text)

        src = doc.metadata.get("source", "Document")
        page = doc.metadata.get("page")
        doc_id = doc.metadata.get("doc_id")
        label = f"{src}, p.{page}" if page else src
        entry = f"[{label}] {text}"

        entry_tokens = count_tokens(entry)
        needed = entry_tokens + (sep_tokens if context_parts else 0)

        if total_context_tokens + needed > available_context_tokens:
            if not context_parts:
                if tokenizer:
                    token_ids = tokenizer.encode(entry, add_special_tokens=False)[:available_context_tokens]
                    entry = tokenizer.decode(token_ids, skip_special_tokens=True)
                else:
                    entry = entry[: available_context_tokens * 4]
                context_parts.append(entry)
                if src and src not in used_sources:
                    used_sources.append(src)
                source_details.append({
                    "doc_id": doc_id,
                    "filename": src,
                    "page": page,
                    "supporting_passage": text,
                })
            break

        context_parts.append(entry)
        total_context_tokens += needed
        if src and src not in used_sources:
            used_sources.append(src)
        source_details.append({
            "doc_id": doc_id,
            "filename": src,
            "page": page,
            "supporting_passage": text,
        })

    context = "\n\n".join(context_parts)
    followup_instruction = ""
    if tokenizer is None:
        followup_instruction = (
            "\n\nIf you answered the question from the context, append at the very end:\n"
            "FOLLOW_UP_QUESTIONS:\n"
            "- <short grounded follow-up question 1>\n"
            "- <short grounded follow-up question 2>"
        )
    prompt = f"{prompt_prefix}{context}{prompt_suffix}{followup_instruction}"
    logger.info(f"Prompt tokens (~): {count_tokens(prompt, add_special=True)}/{safe_max_tokens}")
    return prompt, used_sources, source_details, None


def _generate_with_ollama(prompt: str) -> str:
    res = requests.post(
        f"{settings.OLLAMA_BASE_URL}/api/generate",
        json={"model": settings.OLLAMA_MODEL, "prompt": prompt, "stream": False},
        timeout=120,
    )
    res.raise_for_status()
    return res.json().get("response", "").strip()


def answer_question_detailed(
    question: str,
    doc_ids: list[str] | None = None,
    conversation_history: list[dict] | None = None,
) -> tuple[str, list[str], list[dict], list[str]]:
    logger.info(f"Answering question: {question} (doc_ids={len(doc_ids) if doc_ids else 'all'}, history={len(conversation_history) if conversation_history else 0})")

    try:
        vector_store = load_vector_store()
    except Exception:
        raise HTTPException(
            status_code=400,
            detail="No documents uploaded yet"
        )

    retrieval_query = _build_retrieval_query(question, conversation_history)

    if doc_ids:
        unique_ids = list(dict.fromkeys(doc_ids))
        total_vectors = len(vector_store.index_to_docstore_id)
        fetch_k = total_vectors if total_vectors > 0 else 20
        per_doc_k = settings.RETRIEVAL_TOP_K if len(unique_ids) == 1 else 3

        results = []
        for did in unique_ids:
            doc_results = vector_store.similarity_search_with_score(
                retrieval_query,
                k=per_doc_k,
                filter=lambda m, target=did: m.get("doc_id") == target,
                fetch_k=fetch_k,
            )
            results.extend(doc_results)

        results.sort(key=lambda item: float(item[1]))
    else:
        results = vector_store.similarity_search_with_score(
            retrieval_query,
            k=settings.RETRIEVAL_TOP_K
        )

    relevant = [
        (doc, float(score))
        for doc, score in results
        if float(score) <= settings.SIMILARITY_THRESHOLD
    ]

    if not relevant:
        logger.warning("No sufficiently relevant documents found within threshold")
        return "I couldn't find sufficient information about this in the selected documents.", [], [], []

    use_ollama = settings.LLM_PROVIDER.lower() == "ollama"
    source_details = []
    follow_ups: list[str] = []

    if use_ollama:
        prompt, sources, source_details, err_msg = _build_prompt_and_sources(
            question,
            relevant,
            safe_max_tokens=settings.OLLAMA_SAFE_INPUT_TOKENS,
            tokenizer=None,
            conversation_history=conversation_history,
        )
        if err_msg:
            return err_msg, [], [], []
        try:
            raw_answer = _generate_with_ollama(prompt)
            answer, follow_ups = _parse_answer_and_followups(raw_answer, question)
        except Exception as e:
            logger.error(f"Ollama generation failed: {e}")
            if not settings.OLLAMA_FALLBACK_TO_FLAN_T5:
                return (
                    "The local Ollama service is currently unavailable. "
                    "Please ensure Ollama is running and try again.",
                    sources,
                    source_details,
                    [],
                )
            logger.info("Falling back to FLAN-T5-base")
            use_ollama = False

    if not use_ollama:
        flan = get_flan_t5_llm()
        tokenizer = getattr(flan, "tokenizer", None)
        prompt, sources, source_details, err_msg = _build_prompt_and_sources(
            question,
            relevant,
            safe_max_tokens=500,
            tokenizer=tokenizer,
            conversation_history=conversation_history,
        )
        if err_msg:
            return err_msg, [], [], []
        result = flan(prompt)
        answer = result[0]["generated_text"].strip() if result and "generated_text" in result[0] else ""

    if not answer:
        logger.error("Generated answer is empty")
        return "I couldn't find sufficient information about this in the selected documents.", sources, source_details, []

    logger.info("Answer generated successfully")
    return answer, sources, source_details, follow_ups


def answer_question_with_sources(question: str, doc_ids: list[str] | None = None) -> tuple[str, list[str]]:
    answer, sources, _, _ = answer_question_detailed(question, doc_ids=doc_ids)
    return answer, sources


def answer_question(question: str) -> str:
    answer, _ = answer_question_with_sources(question)
    return answer
