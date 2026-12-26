"""
text_cleaner.py
----------------
Cleans raw extracted text before chunking.

Why cleaning matters for retrieval quality:
PDF extraction especially tends to produce messy text — multiple
spaces, stray newlines in the middle of sentences, weird control
characters, repeated headers/footers on every page, etc. If we embed
this messy text directly, the embedding vectors get noisier and
similarity search becomes less accurate. Cleaning is a cheap step
that measurably improves retrieval quality.

We deliberately do NOT do aggressive cleaning like lowercasing or
removing punctuation — modern sentence-transformer embedding models
are trained on natural, cased text with punctuation, so stripping
that out would actually hurt embedding quality (this is different
from classical/TF-IDF-style IR, where lowercasing+stopword removal
is standard — worth mentioning in your viva as a contrast point).
"""

import re


def clean_text(text: str) -> str:
    """
    Normalize whitespace and remove common PDF-extraction artifacts.

    Steps:
    1. Replace all runs of whitespace (spaces, tabs, multiple newlines)
       with a single space, EXCEPT we preserve paragraph breaks.
    2. Remove non-printable / control characters.
    3. Strip leading/trailing whitespace.
    """
    if not text:
        return ""

    # Normalize Windows/Mac line endings to \n
    text = text.replace("\r\n", "\n").replace("\r", "\n")

    # Replace non-printable control characters with a space (not empty —
    # deleting them outright can accidentally merge two words/sentences
    # that had a control char, like a PDF page-break, between them)
    text = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", " ", text)

    # Collapse 3+ consecutive newlines into a paragraph break (2 newlines)
    text = re.sub(r"\n{3,}", "\n\n", text)

    # Collapse runs of spaces/tabs into a single space
    text = re.sub(r"[ \t]+", " ", text)

    # Collapse a single newline surrounded by text into a space
    # (this joins lines that were broken mid-sentence by PDF extraction),
    # but keep double-newlines (paragraph breaks) intact.
    text = re.sub(r"(?<!\n)\n(?!\n)", " ", text)

    # Clean up any double spaces created by the above
    text = re.sub(r" {2,}", " ", text)

    return text.strip()