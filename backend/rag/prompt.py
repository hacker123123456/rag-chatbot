"""
prompt.py
---------
Builds the prompt sent to the LLM for RAG-based answer generation,
and formats retrieved chunks into a labeled context block.
"""

# System instructions given to the LLM. Improved from the brief's
# original template with two additions:
#   1. An EXACT refusal phrase (so the /chat endpoint can reliably
#      detect "not found" answers programmatically, not just by prompting)
#   2. An explicit ban on outside knowledge, worded strongly, since
#      LLMs otherwise tend to "help" by filling gaps with what they
#      already know -- exactly the hallucination behavior this project
#      is designed to prevent.
RAG_SYSTEM_INSTRUCTIONS = """You are an information retrieval assistant for a college knowledge base. Answer the user's question using ONLY the information in the provided context below.

Rules:
- Do not use any outside knowledge, even if you are confident about the answer.
- If the answer is not present in the context, respond with exactly this sentence and nothing else: "I could not find this information in the knowledge base."
- Do not guess, infer beyond what is explicitly stated, or fabricate details.
- Keep your answer concise and directly address the question.
- Write the answer in your own words; you may reference specific facts from the context but do not copy long passages verbatim."""


def build_context_from_chunks(chunks: list[dict]) -> str:
    """
    Concatenate retrieved chunks into a single labeled context block.

    Each chunk is tagged with its source (document + page, if known)
    so the LLM can see where each piece of information came from --
    this also makes it easier for us to visually verify, during
    testing, that the right chunks are actually reaching the LLM.
    """
    if not chunks:
        return ""

    parts = []
    for i, chunk in enumerate(chunks, start=1):
        page_info = f", Page {chunk['page']}" if chunk.get("page") is not None else ""
        parts.append(f"[Source {i}: {chunk['document']}{page_info}]\n{chunk['text']}")

    return "\n\n".join(parts)


def build_rag_prompt(context: str, question: str) -> str:
    """
    Combine system instructions + retrieved context + question into
    a single prompt string for Ollama's /api/generate endpoint.

    (Ollama's /api/generate takes one flat prompt string. If this
    project later switches to /api/chat instead, this would become a
    list of {role, content} messages, but the CONTENT built here
    would stay essentially the same.)
    """
    return f"""{RAG_SYSTEM_INSTRUCTIONS}

Context:
{context}

Question:
{question}

Answer:"""


# --- Conversational memory support ---
#
# This prompt implements the standard "condense question" pattern used
# in multi-turn RAG systems: before retrieval, an ambiguous follow-up
# question ("What are its applications?") gets rewritten into a
# standalone one ("What are the applications of information
# retrieval?") using the recent chat history. The REWRITTEN question is
# what gets embedded and searched against FAISS -- the original
# knowledge-base retrieval logic is completely unchanged, it just
# receives a clearer query when there's conversation context to use.
CONDENSE_QUESTION_INSTRUCTIONS = """Given the conversation history and a follow-up question, rewrite the follow-up question as a standalone question that can be understood without the history -- for example, replace pronouns like "it", "that", or "they" with what they actually refer to.

If the follow-up question is already standalone and does not depend on the history, return it exactly as written, unchanged.

Output ONLY the rewritten question itself. No explanation, no quotation marks, nothing else."""


def build_condense_prompt(history_text: str, follow_up_question: str) -> str:
    """Build the prompt that asks the LLM to rewrite a follow-up question as standalone."""
    return f"""{CONDENSE_QUESTION_INSTRUCTIONS}

Conversation History:
{history_text}

Follow-up Question: {follow_up_question}

Standalone Question:"""
