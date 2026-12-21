import json
import re
import time
from app.core.config import settings
from app.rag.qa_chain import answer_question_detailed
from app.rag.vector_store import load_vector_store

_STOPWORDS = {
    "the", "a", "an", "is", "are", "was", "were", "in", "on", "at", "to", "for",
    "of", "and", "or", "with", "by", "from", "as", "it", "this", "that", "be",
    "not", "no", "can", "will", "which", "what", "who", "how", "when", "where",
}


def _tokenize(text: str) -> set[str]:
    words = re.findall(r"[a-z0-9]+", (text or "").lower())
    return {w for w in words if w not in _STOPWORDS and len(w) > 1}


def is_chunk_relevant(chunk_meta: dict, chunk_text: str, target_filename: str, reference_text: str, target_page: int | None = None) -> bool:
    """Consistent relevance check: filename must match AND reference terms (or page) must match."""
    if chunk_meta.get("source") != target_filename:
        return False
    if target_page is not None and chunk_meta.get("page") is not None:
        if chunk_meta.get("page") != target_page:
            return False
    ref_tokens = _tokenize(reference_text)
    if not ref_tokens:
        return True
    chunk_tokens = _tokenize(chunk_text)
    overlap = len(ref_tokens & chunk_tokens) / len(ref_tokens)
    return overlap >= 0.30


def compute_retrieval_metrics(retrieved_docs: list, all_store_docs: list, target_filename: str, reference_text: str, target_page: int | None = None) -> tuple[float, float, float]:
    total_retrieved = len(retrieved_docs)
    if total_retrieved == 0:
        return 0.0, 0.0, 0.0

    rel_flags = [
        is_chunk_relevant(d.metadata, d.page_content, target_filename, reference_text, target_page)
        for d in retrieved_docs
    ]
    relevant_retrieved = sum(1 for flag in rel_flags if flag)
    precision_at_k = relevant_retrieved / total_retrieved

    total_known_relevant = sum(
        1
        for d in all_store_docs
        if is_chunk_relevant(d.metadata, d.page_content, target_filename, reference_text, target_page)
    )
    if total_known_relevant == 0:
        recall_at_k = 1.0 if relevant_retrieved > 0 else 0.0
    else:
        recall_at_k = min(1.0, relevant_retrieved / total_known_relevant)

    rr = 0.0
    for rank, flag in enumerate(rel_flags, 1):
        if flag:
            rr = 1.0 / rank
            break

    return round(precision_at_k, 4), round(recall_at_k, 4), round(rr, 4)


def compute_answer_quality(generated: str, expected: str) -> float:
    """Deterministic F1 token-overlap score between generated and expected answers."""
    gen_tokens = _tokenize(generated)
    exp_tokens = _tokenize(expected)
    if not gen_tokens or not exp_tokens:
        return 0.0
    common = len(gen_tokens & exp_tokens)
    if common == 0:
        return 0.0
    prec = common / len(gen_tokens)
    rec = common / len(exp_tokens)
    return round(2 * prec * rec / (prec + rec), 4)


def compute_grounding(generated: str, expected: str, source_details: list[dict]) -> tuple[float, str]:
    """Evaluate whether generated answer is grounded in retrieved source passages."""
    gen_lower = (generated or "").lower()
    exp_lower = (expected or "").lower()
    is_refusal = (
        "couldn't find sufficient information" in gen_lower
        or "i don't know" in gen_lower
        or "not found in the selected documents" in gen_lower
    )
    if is_refusal:
        if any(k in exp_lower for k in ("not found", "don't know", "unavailable", "not in", "insufficient")):
            return 1.0, "Correct Refusal"
        return 0.0, "Unsupported"

    if not source_details:
        return 0.0, "Unsupported"

    evidence_tokens = set()
    for s in source_details:
        evidence_tokens |= _tokenize(s.get("supporting_passage", ""))

    gen_tokens = _tokenize(generated)
    if not gen_tokens:
        return 0.0, "Unsupported"

    ratio = len(gen_tokens & evidence_tokens) / len(gen_tokens)
    score = round(min(1.0, ratio), 4)
    if score >= 0.65:
        return score, "Supported"
    if score >= 0.35:
        return score, "Partially Supported"
    return score, "Unsupported"


def evaluate_single_question(q_obj) -> dict:
    """Run retrieval + generation + metric scoring for one EvaluationQuestion."""
    t_start = time.perf_counter()

    # 1. Measure retrieval
    t_ret0 = time.perf_counter()
    vs = load_vector_store()
    raw_results = vs.similarity_search_with_score(q_obj.question, k=settings.RETRIEVAL_TOP_K)
    retrieved_docs = [doc for doc, score in raw_results if float(score) <= settings.SIMILARITY_THRESHOLD]
    all_store_docs = list(vs.docstore._dict.values()) if hasattr(vs, "docstore") and hasattr(vs.docstore, "_dict") else []
    retrieval_ms = (time.perf_counter() - t_ret0) * 1000.0

    precision, recall, rr = compute_retrieval_metrics(
        retrieved_docs, all_store_docs, q_obj.filename, q_obj.reference_text, q_obj.page
    )

    # 2. Measure generation
    t_gen0 = time.perf_counter()
    answer, _, source_details, _ = answer_question_detailed(q_obj.question)
    generation_ms = (time.perf_counter() - t_gen0) * 1000.0
    total_ms = (time.perf_counter() - t_start) * 1000.0

    quality = compute_answer_quality(answer, q_obj.expected_answer)
    grounding_score, grounding_status = compute_grounding(answer, q_obj.expected_answer, source_details)

    return {
        "question_id": q_obj.id,
        "question": q_obj.question,
        "expected_answer": q_obj.expected_answer,
        "generated_answer": answer,
        "relevant_filename": q_obj.filename,
        "retrieved_sources_json": json.dumps(source_details),
        "precision_at_k": precision,
        "recall_at_k": recall,
        "reciprocal_rank": rr,
        "answer_quality_score": quality,
        "grounding_score": grounding_score,
        "grounding_status": grounding_status,
        "retrieval_time_ms": round(retrieval_ms, 2),
        "generation_time_ms": round(generation_ms, 2),
        "total_time_ms": round(total_ms, 2),
        "status": "ok",
        "error_message": None,
    }
