from datetime import datetime
from typing import List, Literal, Optional
from pydantic import BaseModel, ConfigDict

class ChatRequest(BaseModel):
    question: str
    doc_ids: Optional[List[str]] = None
    conversation_id: Optional[str] = None

class SourceReference(BaseModel):
    doc_id: Optional[str] = None
    filename: str
    page: Optional[int] = None
    supporting_passage: str

class ChatResponse(BaseModel):
    answer: str
    sources: List[str] = []
    source_details: List[SourceReference] = []
    follow_up_questions: List[str] = []
    conversation_id: Optional[str] = None

class UploadFileResult(BaseModel):
    filename: str
    status: str
    chunks: int = 0
    doc_id: Optional[str] = None

class UploadResponse(BaseModel):
    uploaded: List[UploadFileResult]
    failed: List[UploadFileResult] = []
    total_chunks: int = 0

class DocumentItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    doc_id: str
    filename: str
    file_size: int
    uploaded_at: datetime
    chunks_count: int
    status: str

class DeleteDocumentResponse(BaseModel):
    doc_id: str
    filename: str
    status: str

class ConversationSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    conversation_id: str
    title: str
    is_title_customized: bool = False
    created_at: datetime
    updated_at: datetime
    latest_message: Optional[str] = None

class ConversationMessageItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    question: str
    answer: str
    source: Optional[str] = None
    created_at: datetime

class ConversationDetail(BaseModel):
    conversation_id: str
    title: str
    created_at: datetime
    updated_at: datetime
    messages: List[ConversationMessageItem] = []

class RenameConversationRequest(BaseModel):
    title: str

class EvaluationQuestionCreate(BaseModel):
    question: str
    expected_answer: str
    doc_id: Optional[str] = None
    filename: str
    page: Optional[int] = None
    reference_text: str

class EvaluationQuestionItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    question: str
    expected_answer: str
    doc_id: Optional[str] = None
    filename: str
    page: Optional[int] = None
    reference_text: str
    created_at: datetime
    updated_at: datetime

class EvaluationResultItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    run_id: int
    question_id: int
    question: str
    expected_answer: str
    generated_answer: str
    relevant_filename: str
    retrieved_sources_json: str
    precision_at_k: float
    recall_at_k: float
    reciprocal_rank: float
    answer_quality_score: float
    grounding_score: float
    grounding_status: str
    retrieval_time_ms: float
    generation_time_ms: float
    total_time_ms: float
    status: str
    error_message: Optional[str] = None

class EvaluationRunItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    status: str
    total_questions: int
    avg_precision: float
    avg_recall: float
    mrr: float
    avg_answer_quality: float
    avg_grounding_score: float
    avg_response_time_ms: float
    created_at: datetime

class EvaluationDashboardResponse(BaseModel):
    total_questions: int
    latest_run: Optional[EvaluationRunItem] = None
    latest_results: List[EvaluationResultItem] = []

class SummarizeRequest(BaseModel):
    doc_id: str
    summary_type: Literal["quick", "detailed", "section"] = "quick"

class SummarizeResponse(BaseModel):
    doc_id: str
    filename: str
    summary_type: str
    summary: str
    sources: List[SourceReference] = []
