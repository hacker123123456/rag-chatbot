"""
rag_pipeline.py
----------------
Orchestrates the full RAG pipeline:
    (optional: condense follow-up question using memory) ->
    retrieve -> confidence gate -> build context -> build prompt ->
    call LLM -> format answer + sources -> record turn in memory

This is the single function the /chat endpoint calls. Every other
module (retriever, prompt, ollama_service, chat_memory) is a building
block; this file is where they get wired together into one coherent
flow.
"""

from backend.retrieval.retriever import retrieve
from backend.rag.prompt import build_context_from_chunks, build_rag_prompt, build_condense_prompt
from backend.llm.ollama_service import get_ollama_service, OllamaError
from backend.memory.chat_memory import format_history_as_text, add_turn

NOT_FOUND_MESSAGE = "I could not find this information in the knowledge base."


def _condense_query(query: str, conversation_id: str | None) -> str:
    """
    If there's prior conversation history for this conversation_id,
    ask the LLM to rewrite the (possibly ambiguous) follow-up question
    into a standalone one before it gets embedded and searched.

    If there's no history (first turn) or no conversation_id was
    given, this is skipped entirely -- no extra LLM call, and the
    original query is used as-is. This keeps single-turn usage (e.g.
    the /search debug endpoint's typical use, or a one-off question)
    exactly as fast as it was before memory was added.

    If the condense LLM call itself fails for any reason (Ollama
    down, timeout), we silently fall back to the original query
    rather than failing the whole request -- memory is a nice-to-have
    enhancement, not something that should ever block an answer.
    """
    if not conversation_id:
        return query

    history_text = format_history_as_text(conversation_id)
    if not history_text:
        return query

    try:
        llm = get_ollama_service()
        condense_prompt = build_condense_prompt(history_text, query)
        rewritten = llm.generate(condense_prompt).strip()
        return rewritten if rewritten else query
    except OllamaError:
        return query


def answer_query(query: str, top_k: int | None = None, conversation_id: str | None = None) -> dict:
    """
    Run the full RAG pipeline for a single query.

    Args:
        query: the user's question, exactly as typed
        top_k: override for how many chunks to retrieve
        conversation_id: if provided, enables short-term memory --
            recent turns for this ID are used to resolve follow-up
            questions, and this turn is appended to that history.

    Returns:
        {
            "answer": "...",
            "sources": [ {"document", "page", "chunk", "score"}, ... ],
            "is_confident": bool,
            "rewritten_query": str or None,  # set only if memory changed the query
        }

    HALLUCINATION-PREVENTION GATE (unchanged from before memory was added):
    If retrieval isn't confident, we return the "not found" message
    WITHOUT ever calling the LLM for answer generation. Memory changes
    WHAT gets searched (via query condensing above); it never changes
    WHETHER a low-confidence result still gets answered.
    """
    # Step 0 (memory): resolve pronouns/ambiguity using recent history
    effective_query = _condense_query(query, conversation_id)
    was_rewritten = effective_query != query

    # Steps 1-4: query processing -> query embedding -> vector search -> Top-K retrieval
    retrieval = retrieve(effective_query, top_k=top_k)

    if not retrieval["is_confident"] or not retrieval["results"]:
        answer = NOT_FOUND_MESSAGE
        if conversation_id:
            add_turn(conversation_id, "user", query)
            add_turn(conversation_id, "assistant", answer)
        return {
            "answer": answer,
            "sources": [],
            "is_confident": False,
            "rewritten_query": effective_query if was_rewritten else None,
        }

    # Step 5: Build context from retrieved chunks
    context = build_context_from_chunks(retrieval["results"])

    # Step 6: Build the final prompt (system instructions + context + question)
    # NOTE: we use the ORIGINAL query text here, not the condensed one --
    # the condensed version's only job is to make retrieval find the right
    # chunks; the LLM itself gets the user's actual wording plus context,
    # since it doesn't need the rewritten form to answer well.
    prompt = build_rag_prompt(context, query)

    # Step 7: Generate the answer from the LLM
    llm = get_ollama_service()
    try:
        answer = llm.generate(prompt)
    except OllamaError as e:
        return {
            "answer": f"LLM generation failed: {e}",
            "sources": [],
            "is_confident": False,
            "error": True,
            "rewritten_query": effective_query if was_rewritten else None,
        }

    # Step 8: Format sources for the API response
    sources = [
        {
            "document": chunk["document"],
            "page": chunk["page"],
            "chunk": chunk["text"],
            "score": round(chunk["score"], 4),
        }
        for chunk in retrieval["results"]
    ]

    # Step 9 (memory): record this exchange for future follow-up questions
    if conversation_id:
        add_turn(conversation_id, "user", query)
        add_turn(conversation_id, "assistant", answer)

    return {
        "answer": answer,
        "sources": sources,
        "is_confident": True,
        "rewritten_query": effective_query if was_rewritten else None,
    }
