"""
docx_loader.py
--------------
Extracts text from Word (.docx) files using python-docx.

Important note (explain this in your viva):
Unlike PDF, a .docx file does NOT store fixed "page" boundaries — page
breaks depend on font, margins, and the rendering application. So for
DOCX files we cannot report a real page number. Instead we return the
whole document as one text block with page=None, and the citation
system will just show the filename (no page number) for DOCX sources.
"""

from docx import Document
from pathlib import Path


def load_docx(file_path: str) -> list[dict]:
    """
    Extract text from a .docx file.

    Returns:
        List with a single dict (kept as a list for a consistent
        interface with load_pdf/load_txt):
        [{"text": "...", "page": None}]
    """
    path = Path(file_path)
    if not path.exists():
        raise FileNotFoundError(f"DOCX not found: {file_path}")

    try:
        doc = Document(str(path))
    except Exception as e:
        raise ValueError(f"Failed to open DOCX file {path.name}: {e}")

    # Collect non-empty paragraphs, joined with newlines
    paragraphs = [p.text for p in doc.paragraphs if p.text and p.text.strip()]

    # Also pull text out of any tables (common in reports/notes)
    for table in doc.tables:
        for row in table.rows:
            row_text = " | ".join(cell.text.strip() for cell in row.cells if cell.text.strip())
            if row_text:
                paragraphs.append(row_text)

    full_text = "\n".join(paragraphs)

    if not full_text.strip():
        raise ValueError(f"No extractable text found in {path.name} (document appears empty).")

    return [{"text": full_text, "page": None}]