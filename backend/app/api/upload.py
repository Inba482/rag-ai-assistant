import os
import uuid
from typing import List
from fastapi import APIRouter, UploadFile, File, HTTPException
from app.core.config import settings
from app.models.schema import UploadResponse, UploadFileResult
from app.rag.loader import load_pdf_pages
from app.rag.chunker import chunk_pages
from app.rag.vector_store import create_vector_store, load_vector_store, get_indexed_sources, VECTOR_DB_PATH
from app.db.database import SessionLocal
from app.db.models import DocumentRecord
from app.utils.logger import logger

router = APIRouter()

UPLOAD_DIR = settings.UPLOAD_DIR
os.makedirs(UPLOAD_DIR, exist_ok=True)


@router.post("/upload", response_model=UploadResponse)
def upload_files(files: List[UploadFile] = File(...)):
    if not files:
        raise HTTPException(status_code=400, detail="No files provided")

    existing_sources = set()
    if os.path.exists(os.path.join(VECTOR_DB_PATH, "index.faiss")):
        try:
            existing_sources = get_indexed_sources(load_vector_store())
        except Exception as e:
            logger.warning(f"Could not read existing sources: {e}")

    uploaded: List[UploadFileResult] = []
    failed: List[UploadFileResult] = []
    total_chunks = 0

    for file in files:
        filename = os.path.basename(file.filename or "")
        if not filename.lower().endswith(".pdf"):
            failed.append(UploadFileResult(
                filename=filename or "unknown",
                status="Rejected: Only PDF files are allowed",
                chunks=0
            ))
            continue

        if filename in existing_sources:
            uploaded.append(UploadFileResult(
                filename=filename,
                status="Already indexed (skipped duplicate)",
                chunks=0
            ))
            continue

        try:
            doc_id = str(uuid.uuid4())
            content = file.file.read()
            file_path = os.path.join(UPLOAD_DIR, filename)
            with open(file_path, "wb") as f:
                f.write(content)
            logger.info(f"File saved at {file_path}")

            pages = load_pdf_pages(file_path)
            documents = chunk_pages(pages=pages, source=filename, doc_id=doc_id)
            if not documents:
                failed.append(UploadFileResult(
                    filename=filename,
                    status="Failed: No extractable text found in PDF",
                    chunks=0
                ))
                continue

            create_vector_store(documents)
            existing_sources.add(filename)
            chunk_count = len(documents)

            db = SessionLocal()
            try:
                db.add(DocumentRecord(
                    doc_id=doc_id,
                    filename=filename,
                    file_size=len(content),
                    chunks_count=chunk_count,
                    status="indexed",
                ))
                db.commit()
            finally:
                db.close()

            total_chunks += chunk_count
            uploaded.append(UploadFileResult(
                filename=filename,
                status=f"Uploaded, chunked & indexed ({chunk_count} chunks)",
                chunks=chunk_count,
                doc_id=doc_id,
            ))
        except Exception as e:
            logger.error(f"Failed to process {filename}: {e}")
            failed.append(UploadFileResult(
                filename=filename,
                status=f"Failed: {str(e)}",
                chunks=0
            ))

    return UploadResponse(
        uploaded=uploaded,
        failed=failed,
        total_chunks=total_chunks
    )
