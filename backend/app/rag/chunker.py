from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_core.documents import Document
from app.utils.logger import logger

def chunk_pages(
    pages: list[dict],
    source: str,
    chunk_size: int = 800,
    chunk_overlap: int = 200,
    doc_id: str | None = None
):
    """Split each PDF page independently so chunks preserve page numbers and don't cross page boundaries."""
    logger.info("Starting page-aware text chunking")

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap
    )

    documents = []
    chunk_idx = 0
    for page_item in pages:
        page_num = page_item["page"]
        chunks = splitter.split_text(page_item["text"])
        for chunk in chunks:
            metadata = {
                "source": source,
                "chunk_id": chunk_idx,
                "page": page_num,
            }
            if doc_id is not None:
                metadata["doc_id"] = doc_id
            documents.append(Document(page_content=chunk, metadata=metadata))
            chunk_idx += 1

    logger.info(f"Created {len(documents)} page-aware chunks")
    return documents


def chunk_text(
    text: str,
    source: str,
    chunk_size: int = 800,
    chunk_overlap: int = 200,
    doc_id: str | None = None
):
    """
    Split text into overlapping chunks with metadata
    """

    logger.info("Starting text chunking")

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap
    )

    chunks = splitter.split_text(text)

    documents = []
    for i, chunk in enumerate(chunks):
        metadata = {
            "source": source,
            "chunk_id": i
        }
        if doc_id is not None:
            metadata["doc_id"] = doc_id
        documents.append(
            Document(
                page_content=chunk,
                metadata=metadata
            )
        )

    logger.info(f"Created {len(documents)} chunks")

    return documents
