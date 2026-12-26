"""
text_loader.py
--------------
Extracts text from plain .txt files.

Handles common encoding issues (some files on Windows are saved as
latin-1/cp1252 instead of UTF-8) by falling back gracefully.
"""

from pathlib import Path


def load_txt(file_path: str) -> list[dict]:
    """
    Read a plain text file.

    Returns:
        [{"text": "...", "page": None}]
    """
    path = Path(file_path)
    if not path.exists():
        raise FileNotFoundError(f"Text file not found: {file_path}")

    try:
        text = path.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        # Fallback for files not saved as UTF-8
        text = path.read_text(encoding="latin-1")

    if not text.strip():
        raise ValueError(f"Text file is empty: {path.name}")

    return [{"text": text, "page": None}]