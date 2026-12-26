"""
document_loader.py
-------------------
Single entry point for document ingestion. Looks at the file extension
and dispatches to the correct loader (pdf_loader / docx_loader / text_loader).

This is the ONLY function the rest of the app should call to extract
text from an uploaded file — it hides which specific loader is used,
so adding support for a new file type later (e.g. .md, .html) only
means adding one new loader + one new branch here.
"""

from pathlib import Path

from backend.ingestion.pdf_loader import load_pdf
from backend.ingestion.docx_loader import load_docx
from backend.ingestion.text_loader import load_txt

SUPPORTED_EXTENSIONS = {".pdf", ".docx", ".txt"}


def load_document(file_path: str) -> list[dict]:
    """
    Extract text from a document, regardless of type.

    Args:
        file_path: path to a .pdf, .docx, or .txt file

    Returns:
        List of dicts, each representing one "unit" of extracted text
        (a page for PDF, the whole doc for DOCX/TXT):
        [{"text": "...", "page": 1 or None}, ...]

    Raises:
        ValueError: unsupported file type or empty extracted content
        FileNotFoundError: file doesn't exist
    """
    path = Path(file_path)
    ext = path.suffix.lower()

    if ext not in SUPPORTED_EXTENSIONS:
        raise ValueError(
            f"Unsupported file type '{ext}'. Supported types: {sorted(SUPPORTED_EXTENSIONS)}"
        )

    if ext == ".pdf":
        return load_pdf(str(path))
    elif ext == ".docx":
        return load_docx(str(path))
    elif ext == ".txt":
        return load_txt(str(path))