from sqlalchemy import Boolean, Column, Float, Integer, String, Text, DateTime
from datetime import datetime
from app.db.database import Base

class ChatHistory(Base):
    __tablename__ = "chat_history"

    id = Column(Integer, primary_key=True, index=True)
    conversation_id = Column(String, index=True, nullable=True)
    question = Column(Text, nullable=False)
    answer = Column(Text, nullable=False)
    source = Column(String, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)


class DocumentRecord(Base):
    __tablename__ = "documents"

    id = Column(Integer, primary_key=True, index=True)
    doc_id = Column(String, unique=True, index=True, nullable=False)
    filename = Column(String, nullable=False, index=True)
    file_size = Column(Integer, nullable=False, default=0)
    uploaded_at = Column(DateTime, default=datetime.utcnow)
    chunks_count = Column(Integer, nullable=False, default=0)
    status = Column(String, nullable=False, default="indexed")


class Conversation(Base):
    __tablename__ = "conversations"

    id = Column(Integer, primary_key=True, index=True)
    conversation_id = Column(String, unique=True, index=True, nullable=False)
    title = Column(String, nullable=False, index=True)
    is_title_customized = Column(Boolean, nullable=False, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow)


class EvaluationQuestion(Base):
    __tablename__ = "evaluation_questions"

    id = Column(Integer, primary_key=True, index=True)
    question = Column(Text, nullable=False)
    expected_answer = Column(Text, nullable=False)
    doc_id = Column(String, nullable=True, index=True)
    filename = Column(String, nullable=False)
    page = Column(Integer, nullable=True)
    reference_text = Column(Text, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow)


class EvaluationRun(Base):
    __tablename__ = "evaluation_runs"

    id = Column(Integer, primary_key=True, index=True)
    status = Column(String, nullable=False, default="completed")
    total_questions = Column(Integer, nullable=False, default=0)
    avg_precision = Column(Float, nullable=False, default=0.0)
    avg_recall = Column(Float, nullable=False, default=0.0)
    mrr = Column(Float, nullable=False, default=0.0)
    avg_answer_quality = Column(Float, nullable=False, default=0.0)
    avg_grounding_score = Column(Float, nullable=False, default=0.0)
    avg_response_time_ms = Column(Float, nullable=False, default=0.0)
    created_at = Column(DateTime, default=datetime.utcnow)


class EvaluationResult(Base):
    __tablename__ = "evaluation_results"

    id = Column(Integer, primary_key=True, index=True)
    run_id = Column(Integer, index=True, nullable=False)
    question_id = Column(Integer, index=True, nullable=False)
    question = Column(Text, nullable=False)
    expected_answer = Column(Text, nullable=False)
    generated_answer = Column(Text, nullable=False, default="")
    relevant_filename = Column(String, nullable=False)
    retrieved_sources_json = Column(Text, nullable=False, default="[]")
    precision_at_k = Column(Float, nullable=False, default=0.0)
    recall_at_k = Column(Float, nullable=False, default=0.0)
    reciprocal_rank = Column(Float, nullable=False, default=0.0)
    answer_quality_score = Column(Float, nullable=False, default=0.0)
    grounding_score = Column(Float, nullable=False, default=0.0)
    grounding_status = Column(String, nullable=False, default="Unsupported")
    retrieval_time_ms = Column(Float, nullable=False, default=0.0)
    generation_time_ms = Column(Float, nullable=False, default=0.0)
    total_time_ms = Column(Float, nullable=False, default=0.0)
    status = Column(String, nullable=False, default="ok")
    error_message = Column(Text, nullable=True)
