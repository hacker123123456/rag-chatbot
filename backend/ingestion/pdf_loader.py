"""
pdf_loader.py
-------------
Extracts text from PDF files using pypdf.

Why page-by-page extraction matters for this project:
Our whole "Source Citations" feature (showing "Document.pdf — Page 4")
depends on knowing WHICH page each piece of text came from. So instead
of extracting the whole PDF as one big blob, we extract text per page
and keep the page number attached.
"""

from pypdf import PdfReader
from pathlib import Path


def load_pdf(file_path: str) -> list[dict]:
    """
    Extract text from a PDF file, one entry per page.

    Returns:
        List of dicts: [{"text": "...", "page": 1}, {"text": "...", "page": 2}, ...]
        Pages with no extractable text (e.g. scanned images with no OCR)
        are skipped, but we don't fail the whole document because of one
        bad page.
    """
    path = Path(file_path)
    if not path.exists():
        raise FileNotFoundError(f"PDF not found: {file_path}")

    reader = PdfReader(str(path))

    if len(reader.pages) == 0:
        raise ValueError(f"PDF has no pages: {file_path}")

    pages_content = []
    for page_num, page in enumerate(reader.pages, start=1):
        try:
            text = page.extract_text()
        except Exception as e:
            # A single corrupt page shouldn't kill the whole ingestion
            print(f"Warning: failed to extract page {page_num} of {path.name}: {e}")
            continue

        if text and text.strip():
            pages_content.append({"text": text, "page": page_num})

    if not pages_content:
        raise ValueError(
            f"No extractable text found in {path.name}. "
            "This usually means it's a scanned/image-only PDF (would need OCR, "
            "which is out of scope for this project)."
        )

    return pages_content