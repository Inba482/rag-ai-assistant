import os
import uuid
from datetime import datetime
from fastapi import APIRouter, HTTPException
from app.core.config import settings
from app.models.schema import ChatRequest, ChatResponse
from app.rag.qa_chain import answer_question_detailed
from app.db.database import SessionLocal
from app.db.models import ChatHistory, Conversation
from app.utils.logger import logger

router = APIRouter()

VECTOR_DB_PATH = settings.VECTOR_DB_PATH


@router.post("/chat", response_model=ChatResponse)
def chat(request: ChatRequest):
    # ✅ Guard 1: empty question
    if not request.question.strip():
        raise HTTPException(status_code=400, detail="Question cannot be empty")

    # ✅ Guard 2: vector store must exist
    if not os.path.exists(VECTOR_DB_PATH):
        return ChatResponse(
            answer="Please upload a document before asking questions."
        )

    conversation_id = request.conversation_id or str(uuid.uuid4())
    conversation_history = []
    if request.conversation_id:
        db_hist = SessionLocal()
        try:
            recent = (
                db_hist.query(ChatHistory)
                .filter(ChatHistory.conversation_id == request.conversation_id)
                .order_by(ChatHistory.id.desc())
                .limit(settings.MAX_HISTORY_TURNS)
                .all()
            )
            conversation_history = [
                {"question": r.question, "answer": r.answer}
                for r in reversed(recent)
            ]
        finally:
            db_hist.close()

    sources = []
    source_details = []
    follow_up_questions = []
    try:
        answer, sources, source_details, follow_up_questions = answer_question_detailed(
            request.question,
            doc_ids=request.doc_ids,
            conversation_history=conversation_history,
        )

        # ✅ Guard 3: answer must not be empty
        if not answer:
            raise ValueError("Empty answer generated")

    except Exception as e:
        logger.error(f"Chat processing failed: {e}")
        answer = (
            "I could not generate an answer. "
            "Please try another question or upload a different document."
        )

    # ✅ SAFE DB INSERT (answer is ALWAYS non-null now)
    db = SessionLocal()
    try:
        chat_entry = ChatHistory(
            conversation_id=conversation_id,
            question=request.question,
            answer=answer,
            source=", ".join(sources) if sources else None
        )
        db.add(chat_entry)

        conv = db.query(Conversation).filter(Conversation.conversation_id == conversation_id).first()
        if not conv:
            clean_q = " ".join(request.question.split()).strip()
            auto_title = clean_q[:50] + ("..." if len(clean_q) > 50 else "")
            db.add(Conversation(
                conversation_id=conversation_id,
                title=auto_title or "New Conversation",
                is_title_customized=False,
            ))
        else:
            conv.updated_at = datetime.utcnow()

        db.commit()
    finally:
        db.close()

    logger.info("Chat saved to database")

    return ChatResponse(
        answer=answer,
        sources=sources,
        source_details=source_details,
        follow_up_questions=follow_up_questions,
        conversation_id=conversation_id,
    )

