import os
from langchain_community.vectorstores import FAISS
from app.core.config import settings
from app.rag.embeddings import get_embeddings_model
from app.utils.logger import logger

VECTOR_DB_PATH = settings.VECTOR_DB_PATH


def get_indexed_sources(vector_store) -> set:
    """Return the set of source filenames already stored in the FAISS docstore."""
    if not hasattr(vector_store, "docstore") or not hasattr(vector_store.docstore, "_dict"):
        return set()
    return {
        doc.metadata.get("source")
        for doc in vector_store.docstore._dict.values()
        if doc.metadata.get("source")
    }


def create_vector_store(documents):
    """Create a new FAISS index or append new documents without duplicates."""
    logger.info("Updating FAISS vector store")

    # ✅ GUARD: no documents → no FAISS
    if not documents:
        logger.error("No documents provided for vector store creation")
        raise ValueError("No text chunks found. Vector store not created.")

    embeddings = get_embeddings_model()
    index_file = os.path.join(VECTOR_DB_PATH, "index.faiss")

    if os.path.exists(index_file):
        logger.info("Loading existing FAISS vector store to append documents")
        vector_store = FAISS.load_local(
            VECTOR_DB_PATH,
            embeddings,
            allow_dangerous_deserialization=True
        )
        existing_sources = get_indexed_sources(vector_store)
        new_docs = [
            doc for doc in documents
            if doc.metadata.get("source") not in existing_sources
        ]
        if not new_docs:
            logger.info("All documents are already indexed; skipping duplicate indexing")
            return vector_store

        vector_store.add_documents(new_docs)
        vector_store.save_local(VECTOR_DB_PATH)
        logger.info(f"Appended {len(new_docs)} chunks to existing vector store")
        return vector_store

    vector_store = FAISS.from_documents(
        documents=documents,
        embedding=embeddings
    )

    os.makedirs(VECTOR_DB_PATH, exist_ok=True)
    vector_store.save_local(VECTOR_DB_PATH)

    logger.info("New vector store created and saved to disk")

    return vector_store


def load_vector_store():
    embeddings = get_embeddings_model()

    if not os.path.exists(VECTOR_DB_PATH):
        logger.error("Vector store not found on disk")
        raise FileNotFoundError("Vector store not found. Please upload a document first.")

    logger.info("Loading FAISS vector store from disk")

    return FAISS.load_local(
        VECTOR_DB_PATH,
        embeddings,
        allow_dangerous_deserialization=True
    )


def delete_document_from_vector_store(doc_id: str, filename: str | None = None) -> int:
    """Delete all vectors belonging to doc_id from FAISS and persist the updated index."""
    index_file = os.path.join(VECTOR_DB_PATH, "index.faiss")
    pkl_file = os.path.join(VECTOR_DB_PATH, "index.pkl")
    if not os.path.exists(index_file):
        return 0

    vector_store = load_vector_store()
    ids_to_delete = [
        vec_id
        for vec_id, doc in vector_store.docstore._dict.items()
        if doc.metadata.get("doc_id") == doc_id
        or (filename and not doc.metadata.get("doc_id") and doc.metadata.get("source") == filename)
    ]

    if not ids_to_delete:
        logger.warning(f"No vectors found in FAISS for doc_id={doc_id}")
        return 0

    vector_store.delete(ids=ids_to_delete)

    if len(vector_store.index_to_docstore_id) == 0:
        for path in (index_file, pkl_file):
            if os.path.exists(path):
                os.remove(path)
        logger.info("Deleted last document; removed empty FAISS index files")
    else:
        vector_store.save_local(VECTOR_DB_PATH)
        logger.info(f"Deleted {len(ids_to_delete)} vectors for doc_id={doc_id} and saved FAISS index")

    return len(ids_to_delete)
