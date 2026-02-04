"""ChromaDB vector store for semantic search over conversations."""

import chromadb
from chromadb.config import Settings
from typing import List, Optional, Dict, Any
import hashlib


class VectorStore:
    """ChromaDB-based vector store for semantic search."""

    def __init__(self, persist_directory: str):
        self.client = chromadb.PersistentClient(
            path=persist_directory,
            settings=Settings(anonymized_telemetry=False),
        )

        # Create or get collections
        self.conversations_collection = self.client.get_or_create_collection(
            name="conversations",
            metadata={"description": "Conversation messages for semantic search"},
        )

        self.sources_collection = self.client.get_or_create_collection(
            name="sources",
            metadata={"description": "Retrieved sources for deduplication and search"},
        )

    def add_message(
        self,
        message_id: str,
        conversation_id: str,
        content: str,
        role: str,
        metadata: Optional[Dict[str, Any]] = None,
    ):
        """Add a message to the vector store."""
        full_metadata = {
            "conversation_id": conversation_id,
            "role": role,
            **(metadata or {}),
        }

        self.conversations_collection.add(
            ids=[message_id],
            documents=[content],
            metadatas=[full_metadata],
        )

    def search_messages(
        self,
        query: str,
        conversation_id: Optional[str] = None,
        limit: int = 5,
    ) -> List[Dict[str, Any]]:
        """Search for relevant messages."""
        where_filter = None
        if conversation_id:
            where_filter = {"conversation_id": conversation_id}

        results = self.conversations_collection.query(
            query_texts=[query],
            n_results=limit,
            where=where_filter,
        )

        messages = []
        if results and results["ids"] and results["ids"][0]:
            for i, msg_id in enumerate(results["ids"][0]):
                messages.append({
                    "id": msg_id,
                    "content": results["documents"][0][i] if results["documents"] else "",
                    "metadata": results["metadatas"][0][i] if results["metadatas"] else {},
                    "distance": results["distances"][0][i] if results["distances"] else 0,
                })

        return messages

    def add_source(
        self,
        source_url: str,
        title: str,
        content: str,
        source_type: str,
        metadata: Optional[Dict[str, Any]] = None,
    ):
        """Add a source to the vector store for deduplication and search."""
        # Use URL hash as ID to avoid duplicates
        source_id = hashlib.md5(source_url.encode()).hexdigest()

        full_metadata = {
            "url": source_url,
            "title": title,
            "source_type": source_type,
            **(metadata or {}),
        }

        # Check if source already exists
        existing = self.sources_collection.get(ids=[source_id])
        if existing and existing["ids"]:
            # Update existing source
            self.sources_collection.update(
                ids=[source_id],
                documents=[content],
                metadatas=[full_metadata],
            )
        else:
            # Add new source
            self.sources_collection.add(
                ids=[source_id],
                documents=[content],
                metadatas=[full_metadata],
            )

    def search_sources(
        self,
        query: str,
        source_type: Optional[str] = None,
        limit: int = 5,
    ) -> List[Dict[str, Any]]:
        """Search for relevant sources."""
        where_filter = None
        if source_type:
            where_filter = {"source_type": source_type}

        results = self.sources_collection.query(
            query_texts=[query],
            n_results=limit,
            where=where_filter,
        )

        sources = []
        if results and results["ids"] and results["ids"][0]:
            for i, source_id in enumerate(results["ids"][0]):
                sources.append({
                    "id": source_id,
                    "content": results["documents"][0][i] if results["documents"] else "",
                    "metadata": results["metadatas"][0][i] if results["metadatas"] else {},
                    "distance": results["distances"][0][i] if results["distances"] else 0,
                })

        return sources

    def get_relevant_context(
        self,
        query: str,
        conversation_id: str,
        max_messages: int = 5,
        max_sources: int = 3,
    ) -> Dict[str, List[Dict[str, Any]]]:
        """Get relevant context from both conversations and sources."""
        # Search for relevant past messages (excluding current conversation)
        all_messages = self.search_messages(query, limit=max_messages * 2)

        # Filter out messages from current conversation and get past context
        past_messages = [
            m for m in all_messages
            if m.get("metadata", {}).get("conversation_id") != conversation_id
        ][:max_messages]

        # Search for relevant cached sources
        relevant_sources = self.search_sources(query, limit=max_sources)

        return {
            "past_messages": past_messages,
            "cached_sources": relevant_sources,
        }

    def delete_conversation_messages(self, conversation_id: str):
        """Delete all messages from a conversation."""
        # Get all messages for this conversation
        results = self.conversations_collection.get(
            where={"conversation_id": conversation_id}
        )

        if results and results["ids"]:
            self.conversations_collection.delete(ids=results["ids"])
