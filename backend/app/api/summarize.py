import os
import requests
from fastapi import APIRouter, HTTPException
from app.core.config import settings
from app.db.database import SessionLocal
from app.db.models import DocumentRecord
from app.models.schema import SummarizeRequest, SummarizeResponse
from app.rag.summarizer import summarize_document
from app.utils.logger import logger

router = APIRouter()


@router.post("/summarize", response_model=SummarizeResponse)
def summarize_pdf(request: SummarizeRequest):
    db = SessionLocal()
    try:
        record = db.query(DocumentRecord).filter(DocumentRecord.doc_id == request.doc_id).first()
        if not record:
            raise HTTPException(status_code=404, detail="Document not found")
        filename = record.filename
    finally:
        db.close()

    file_path = os.path.join(settings.UPLOAD_DIR, filename)
    if not os.path.exists(file_path):
        raise HTTPException(status_code=404, detail=f"PDF file '{filename}' not found on disk")

    try:
        summary, sources = summarize_document(
            file_path=file_path,
            filename=filename,
            doc_id=request.doc_id,
            summary_type=request.summary_type,
        )
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))
    except requests.Timeout as e:
        logger.error(f"Ollama timed out during summarization of {filename}: {e}")
        raise HTTPException(status_code=504, detail="Summarization timed out while waiting for Ollama. Please try again.")
    except requests.RequestException as e:
        logger.error(f"Ollama unavailable during summarization: {e}")
        raise HTTPException(status_code=503, detail="Ollama service is unavailable. Please ensure Ollama is running.")
    except Exception as e:
        logger.error(f"Summarization failed for {filename}: {e}")
        raise HTTPException(status_code=500, detail=f"Summarization failed: {e}")

    return SummarizeResponse(
        doc_id=request.doc_id,
        filename=filename,
        summary_type=request.summary_type,
        summary=summary,
        sources=sources,
    )
