"""
chat_memory.py
---------------
Simple short-term conversational memory: remembers the last few turns
of a conversation so follow-up questions with pronouns ("its", "that",
"they") can be understood.

DESIGN CHOICE -- keep it simple (explain this in your viva):
Memory here is a small, in-process Python dict mapping
conversation_id -> a bounded list of recent {role, content} turns
(capped at MAX_MEMORY_TURNS exchanges). This is NOT a database and
does NOT persist across server restarts -- for a college PBL demo
that's a reasonable, easy-to-explain tradeoff. A production system
would back this with Redis or a database table instead, but the
mechanism (a bounded recent-turn buffer, evicting the oldest turn
once full) would be conceptually identical.

IMPORTANT -- memory does not replace retrieval:
This memory is used ONLY to help REWRITE an ambiguous follow-up
question into a standalone one (see rag_pipeline.py's use of
build_condense_prompt). It never substitutes for retrieval -- every
query, rewritten or not, still goes through the full
embed -> FAISS search -> threshold check pipeline. Memory changes
WHAT we ask the knowledge base, never WHETHER we ask it.
"""

from collections import deque

from backend.config import settings

# conversation_id -> deque of {"role": "user"|"assistant", "content": str}
_conversations: dict[str, deque] = {}


def _get_deque(conversation_id: str) -> deque:
    if conversation_id not in _conversations:
        # Each "turn" is one user+assistant exchange, so keep
        # 2 * MAX_MEMORY_TURNS individual messages.
        _conversations[conversation_id] = deque(maxlen=settings.MAX_MEMORY_TURNS * 2)
    return _conversations[conversation_id]


def add_turn(conversation_id: str, role: str, content: str) -> None:
    """Record one message (user or assistant) in the conversation's history."""
    _get_deque(conversation_id).append({"role": role, "content": content})


def get_history(conversation_id: str) -> list[dict]:
    """Return the recent turns for a conversation, oldest first."""
    return list(_get_deque(conversation_id))


def format_history_as_text(conversation_id: str) -> str:
    """Format recent history as readable text for injecting into a prompt."""
    history = get_history(conversation_id)
    if not history:
        return ""
    lines = []
    for turn in history:
        speaker = "User" if turn["role"] == "user" else "Assistant"
        lines.append(f"{speaker}: {turn['content']}")
    return "\n".join(lines)


def clear_conversation(conversation_id: str) -> None:
    """Forget a conversation's history (e.g. when the user clicks 'Clear chat')."""
    _conversations.pop(conversation_id, None)
