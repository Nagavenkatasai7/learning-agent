"""Context management for conversations."""

from typing import List, Dict, Any, Optional

from models import Message, Source
from memory.conversation import ConversationStorage
from memory.vector_store import VectorStore


class ContextManager:
    """Manages context for conversations, combining recent history and semantic search."""

    def __init__(
        self,
        conversation_storage: ConversationStorage,
        vector_store: VectorStore,
        max_recent_messages: int = 10,
        max_semantic_messages: int = 5,
    ):
        self.conversation_storage = conversation_storage
        self.vector_store = vector_store
        self.max_recent_messages = max_recent_messages
        self.max_semantic_messages = max_semantic_messages

    def get_context(
        self,
        conversation_id: str,
        current_query: str,
    ) -> Dict[str, Any]:
        """
        Get context for a conversation.

        Returns:
            Dict with:
            - recent_messages: Last N messages from current conversation
            - relevant_past: Semantically relevant messages from past conversations
            - cached_sources: Relevant sources from previous searches
        """
        # Get recent messages from current conversation
        recent_messages = self.conversation_storage.get_recent_messages(
            conversation_id, limit=self.max_recent_messages
        )

        # Get semantically relevant context
        semantic_context = self.vector_store.get_relevant_context(
            query=current_query,
            conversation_id=conversation_id,
            max_messages=self.max_semantic_messages,
            max_sources=3,
        )

        return {
            "recent_messages": recent_messages,
            "relevant_past": semantic_context.get("past_messages", []),
            "cached_sources": semantic_context.get("cached_sources", []),
        }

    def build_conversation_history(
        self,
        recent_messages: List[Message],
        relevant_past: Optional[List[Dict[str, Any]]] = None,
    ) -> List[Dict[str, str]]:
        """
        Build conversation history for the LLM.

        Returns list of messages in the format expected by Claude API.
        """
        history = []

        # Add relevant past context if available
        if relevant_past:
            past_context = "\n".join([
                f"[From past conversation] {m.get('metadata', {}).get('role', 'user')}: {m.get('content', '')}"
                for m in relevant_past
            ])
            if past_context:
                history.append({
                    "role": "user",
                    "content": f"[Relevant context from past conversations:]\n{past_context}",
                })
                history.append({
                    "role": "assistant",
                    "content": "I'll keep this context in mind for our conversation.",
                })

        # Add recent messages
        for message in recent_messages:
            history.append({
                "role": message.role,
                "content": message.content,
            })

        return history

    def store_message(
        self,
        conversation_id: str,
        message: Message,
    ):
        """Store a message in both conversation storage and vector store."""
        # Store in SQLite
        self.conversation_storage.add_message(conversation_id, message)

        # Store in vector store for semantic search
        self.vector_store.add_message(
            message_id=message.id,
            conversation_id=conversation_id,
            content=message.content,
            role=message.role,
            metadata={
                "has_sources": len(message.sources) > 0,
            },
        )

    def store_sources(self, sources: List[Source]):
        """Store sources in vector store for future reference."""
        for source in sources:
            self.vector_store.add_source(
                source_url=source.url,
                title=source.title,
                content=source.snippet,
                source_type=source.type.value,
                metadata={
                    "relevance_score": source.relevance_score,
                },
            )

    def generate_conversation_title(
        self, first_message: str, max_length: int = 50
    ) -> str:
        """Generate a title for a conversation based on the first message."""
        # Simple title generation: take first sentence or truncate
        title = first_message.split(".")[0].split("?")[0].split("!")[0]
        if len(title) > max_length:
            title = title[:max_length - 3] + "..."
        return title.strip()
