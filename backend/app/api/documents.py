import os
from typing import List
from fastapi import APIRouter, HTTPException
from app.core.config import settings
from app.db.database import SessionLocal
from app.db.models import DocumentRecord
from app.models.schema import DocumentItem, DeleteDocumentResponse
from app.rag.vector_store import delete_document_from_vector_store
from app.utils.logger import logger

router = APIRouter()

UPLOAD_DIR = settings.UPLOAD_DIR


@router.get("/documents", response_model=List[DocumentItem])
def list_documents():
    db = SessionLocal()
    try:
        return db.query(DocumentRecord).order_by(DocumentRecord.uploaded_at.desc()).all()
    finally:
        db.close()


@router.delete("/documents/{doc_id}", response_model=DeleteDocumentResponse)
def delete_document(doc_id: str):
    db = SessionLocal()
    try:
        record = db.query(DocumentRecord).filter(DocumentRecord.doc_id == doc_id).first()
        if not record:
            raise HTTPException(status_code=404, detail="Document not found")

        filename = record.filename

        try:
            delete_document_from_vector_store(doc_id=doc_id, filename=filename)
        except Exception as e:
            logger.error(f"FAISS deletion failed for doc_id={doc_id}: {e}")
            raise HTTPException(status_code=500, detail=f"Failed to remove embeddings from vector store: {e}")

        file_path = os.path.join(UPLOAD_DIR, filename)
        if os.path.exists(file_path):
            os.remove(file_path)

        db.delete(record)
        db.commit()

        return DeleteDocumentResponse(
            doc_id=doc_id,
            filename=filename,
            status="deleted"
        )
    finally:
        db.close()
