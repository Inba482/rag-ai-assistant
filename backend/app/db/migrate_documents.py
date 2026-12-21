import os
import uuid
from collections import defaultdict
from app.db.database import engine, SessionLocal
from app.db import models
from app.rag.vector_store import load_vector_store, VECTOR_DB_PATH
from app.utils.logger import logger

UPLOAD_DIR = "app/data/documents"


def migrate_existing_documents():
    """Idempotently migrate existing FAISS chunks and PDFs into DocumentRecord."""
    models.Base.metadata.create_all(bind=engine)

    index_file = os.path.join(VECTOR_DB_PATH, "index.faiss")
    if not os.path.exists(index_file):
        print("No existing FAISS index found. Nothing to migrate.")
        return

    vector_store = load_vector_store()
    chunks_by_source = defaultdict(list)
    unmatched_chunks = 0

    for doc in vector_store.docstore._dict.values():
        source = doc.metadata.get("source")
        if not source:
            unmatched_chunks += 1
            continue
        chunks_by_source[source].append(doc)

    if unmatched_chunks:
        print(f"WARNING: {unmatched_chunks} chunk(s) have no 'source' metadata and were skipped.")

    db = SessionLocal()
    updated_faiss = False
    try:
        for source, docs in chunks_by_source.items():
            existing = db.query(models.DocumentRecord).filter(
                models.DocumentRecord.filename == source
            ).first()

            if existing:
                doc_id = existing.doc_id
            else:
                doc_id = str(uuid.uuid4())
                file_path = os.path.join(UPLOAD_DIR, source)
                file_size = os.path.getsize(file_path) if os.path.exists(file_path) else 0
                record = models.DocumentRecord(
                    doc_id=doc_id,
                    filename=source,
                    file_size=file_size,
                    chunks_count=len(docs),
                    status="indexed",
                )
                db.add(record)
                db.commit()
                print(f"Registered: {source} -> doc_id={doc_id} ({len(docs)} chunks, {file_size} bytes)")

            for d in docs:
                if d.metadata.get("doc_id") != doc_id:
                    d.metadata["doc_id"] = doc_id
                    updated_faiss = True

        if updated_faiss:
            vector_store.save_local(VECTOR_DB_PATH)
            print("Updated FAISS chunk metadata with doc_id.")
        else:
            print("FAISS chunk metadata already up to date.")

        if os.path.exists(UPLOAD_DIR):
            for fname in os.listdir(UPLOAD_DIR):
                if fname.lower().endswith(".pdf") and fname not in chunks_by_source:
                    print(f"UNMATCHED PDF on disk (not in FAISS): {fname}")
    finally:
        db.close()


if __name__ == "__main__":
    migrate_existing_documents()
