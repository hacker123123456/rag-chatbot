"""
chunker.py
----------
Splits cleaned document text into overlapping chunks, each carrying
metadata needed for citations later (document name, page, chunk ID).

CHUNKING STRATEGY (explain this in your viva):
We use character-based chunk sizing (not token-based) for simplicity —
CHUNK_SIZE=800 characters is roughly 150-200 English words, which is
a reasonable "paragraph-ish" unit: small enough that a chunk stays
topically focused (good for precise retrieval), large enough to give
the LLM enough surrounding context to answer from.

We chunk at SENTENCE boundaries rather than cutting mid-sentence,
because splitting a sentence in half can destroy its meaning and hurt
both embedding quality and LLM comprehension of the retrieved chunk.

OVERLAP (CHUNK_OVERLAP=150 characters, ~20% of chunk size):
Without overlap, a fact that happens to sit right at a chunk boundary
gets split across two chunks and neither chunk alone contains the full
context. Overlap means the tail of one chunk reappears at the start of
the next, so boundary information isn't lost. 150/800 = ~19% overlap
is a common, reasonable default — enough to catch boundary-split facts
without excessively duplicating content across the index.
"""

import re

# Basic sentence boundary detector: splits after . ! or ? followed by
# whitespace and a capital letter/quote/digit (a simple heuristic —
# not perfect, e.g. doesn't handle "Dr. Smith", but good enough for
# college notes/documents and easy to explain in a viva).
_SENTENCE_SPLIT_RE = re.compile(r"(?<=[.!?])\s+(?=[A-Z0-9\"'])")


def split_into_sentences(text: str) -> list[str]:
    """Split text into sentences using a simple regex heuristic."""
    if not text:
        return []
    sentences = _SENTENCE_SPLIT_RE.split(text)
    return [s.strip() for s in sentences if s.strip()]


def chunk_text(text: str, chunk_size: int, chunk_overlap: int) -> list[str]:
    """
    Split a block of text into overlapping chunks, breaking only at
    sentence boundaries (never mid-sentence).

    Args:
        text: cleaned text to split
        chunk_size: target max characters per chunk
        chunk_overlap: characters of overlap carried into the next chunk

    Returns:
        List of chunk strings.
    """
    sentences = split_into_sentences(text)
    if not sentences:
        return []

    chunks = []
    current_sentences: list[str] = []
    current_len = 0

    for sentence in sentences:
        sentence_len = len(sentence) + 1  # +1 for the joining space

        # If adding this sentence would exceed chunk_size AND we already
        # have content, finalize the current chunk first.
        if current_len + sentence_len > chunk_size and current_sentences:
            chunks.append(" ".join(current_sentences))

            # Build the overlap: carry sentences from the end of the
            # just-finished chunk until we've covered ~chunk_overlap chars.
            overlap_sentences = []
            overlap_len = 0
            for s in reversed(current_sentences):
                if overlap_len >= chunk_overlap:
                    break
                overlap_sentences.insert(0, s)
                overlap_len += len(s) + 1

            current_sentences = overlap_sentences
            current_len = overlap_len

        current_sentences.append(sentence)
        current_len += sentence_len

    # Add the final chunk if anything is left
    if current_sentences:
        chunks.append(" ".join(current_sentences))

    return chunks


def chunk_document(
    cleaned_units: list[dict],
    filename: str,
    chunk_size: int,
    chunk_overlap: int,
) -> list[dict]:
    """
    Chunk an already-cleaned document (list of {"text", "page"} units,
    one per PDF page or one unit for TXT/DOCX) into metadata-tagged chunks.

    Returns:
        List of chunk dicts:
        [{
            "chunk_id": "filename.pdf_p1_c0",
            "document": "filename.pdf",
            "page": 1,           # None for TXT/DOCX
            "text": "...",
        }, ...]
    """
    all_chunks = []
    global_chunk_index = 0

    for unit in cleaned_units:
        page = unit.get("page")
        text_chunks = chunk_text(unit["text"], chunk_size, chunk_overlap)

        for local_idx, chunk_str in enumerate(text_chunks):
            chunk_id = f"{filename}_p{page if page is not None else 'na'}_c{local_idx}"
            all_chunks.append({
                "chunk_id": chunk_id,
                "document": filename,
                "page": page,
                "text": chunk_str,
            })
            global_chunk_index += 1

    return all_chunks