from langchain_community.document_loaders import PyPDFLoader

from app.utils.logger import logger

def load_pdf_pages(file_path: str) -> list[dict]:
    """Load PDF file and return a list of {page, text} dicts (1-indexed)."""
    logger.info(f"Loading PDF pages from {file_path}")
    loader = PyPDFLoader(file_path)
    pages = loader.load()

    result = []
    for idx, page in enumerate(pages):
        page_num = page.metadata.get("page", idx) + 1
        if page.page_content and page.page_content.strip():
            result.append({"page": page_num, "text": page.page_content})
    return result


def load_pdf(file_path: str) -> str:
    """
    Load PDF file and extract text
    """
    return "\n".join(p["text"] for p in load_pdf_pages(file_path))
