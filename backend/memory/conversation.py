"""SQLite-based conversation storage."""

import sqlite3
import json
from datetime import datetime
from typing import Optional, List
from contextlib import contextmanager

from models import Conversation, Message, ConversationSummary, Source


class ConversationStorage:
    """SQLite-based storage for conversations."""

    def __init__(self, db_path: str):
        self.db_path = db_path
        self._init_db()

    def _init_db(self):
        """Initialize the database schema."""
        with self._get_connection() as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS conversations (
                    id TEXT PRIMARY KEY,
                    title TEXT,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                )
            """)
            conn.execute("""
                CREATE TABLE IF NOT EXISTS messages (
                    id TEXT PRIMARY KEY,
                    conversation_id TEXT NOT NULL,
                    role TEXT NOT NULL,
                    content TEXT NOT NULL,
                    sources TEXT,
                    timestamp TEXT NOT NULL,
                    FOREIGN KEY (conversation_id) REFERENCES conversations(id)
                )
            """)
            conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_messages_conversation
                ON messages(conversation_id)
            """)
            conn.commit()

    @contextmanager
    def _get_connection(self):
        """Get a database connection."""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
        finally:
            conn.close()

    def create_conversation(self, conversation_id: str, title: Optional[str] = None) -> Conversation:
        """Create a new conversation."""
        now = datetime.utcnow().isoformat()
        with self._get_connection() as conn:
            conn.execute(
                "INSERT INTO conversations (id, title, created_at, updated_at) VALUES (?, ?, ?, ?)",
                (conversation_id, title, now, now),
            )
            conn.commit()

        return Conversation(
            id=conversation_id,
            title=title,
            messages=[],
            created_at=datetime.fromisoformat(now),
            updated_at=datetime.fromisoformat(now),
        )

    def get_conversation(self, conversation_id: str) -> Optional[Conversation]:
        """Get a conversation by ID."""
        with self._get_connection() as conn:
            row = conn.execute(
                "SELECT * FROM conversations WHERE id = ?",
                (conversation_id,),
            ).fetchone()

            if not row:
                return None

            # Get messages
            message_rows = conn.execute(
                "SELECT * FROM messages WHERE conversation_id = ? ORDER BY timestamp",
                (conversation_id,),
            ).fetchall()

            messages = []
            for msg_row in message_rows:
                sources = []
                if msg_row["sources"]:
                    sources_data = json.loads(msg_row["sources"])
                    sources = [Source(**s) for s in sources_data]

                messages.append(
                    Message(
                        id=msg_row["id"],
                        role=msg_row["role"],
                        content=msg_row["content"],
                        sources=sources,
                        timestamp=datetime.fromisoformat(msg_row["timestamp"]),
                    )
                )

            return Conversation(
                id=row["id"],
                title=row["title"],
                messages=messages,
                created_at=datetime.fromisoformat(row["created_at"]),
                updated_at=datetime.fromisoformat(row["updated_at"]),
            )

    def add_message(
        self,
        conversation_id: str,
        message: Message,
    ) -> Message:
        """Add a message to a conversation."""
        with self._get_connection() as conn:
            # Ensure conversation exists
            existing = conn.execute(
                "SELECT id FROM conversations WHERE id = ?",
                (conversation_id,),
            ).fetchone()

            if not existing:
                self.create_conversation(conversation_id)

            # Insert message
            sources_json = json.dumps([s.model_dump() for s in message.sources]) if message.sources else None
            conn.execute(
                """
                INSERT INTO messages (id, conversation_id, role, content, sources, timestamp)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    message.id,
                    conversation_id,
                    message.role,
                    message.content,
                    sources_json,
                    message.timestamp.isoformat(),
                ),
            )

            # Update conversation timestamp
            conn.execute(
                "UPDATE conversations SET updated_at = ? WHERE id = ?",
                (datetime.utcnow().isoformat(), conversation_id),
            )
            conn.commit()

        return message

    def update_conversation_title(self, conversation_id: str, title: str) -> bool:
        """Update the title of a conversation."""
        with self._get_connection() as conn:
            cursor = conn.execute(
                "UPDATE conversations SET title = ?, updated_at = ? WHERE id = ?",
                (title, datetime.utcnow().isoformat(), conversation_id),
            )
            conn.commit()
            return cursor.rowcount > 0

    def list_conversations(self) -> List[ConversationSummary]:
        """List all conversations."""
        with self._get_connection() as conn:
            rows = conn.execute(
                """
                SELECT c.id, c.title, c.created_at, c.updated_at,
                       COUNT(m.id) as message_count
                FROM conversations c
                LEFT JOIN messages m ON c.id = m.conversation_id
                GROUP BY c.id
                ORDER BY c.updated_at DESC
                """
            ).fetchall()

            return [
                ConversationSummary(
                    id=row["id"],
                    title=row["title"],
                    message_count=row["message_count"],
                    created_at=datetime.fromisoformat(row["created_at"]),
                    updated_at=datetime.fromisoformat(row["updated_at"]),
                )
                for row in rows
            ]

    def delete_conversation(self, conversation_id: str) -> bool:
        """Delete a conversation and its messages."""
        with self._get_connection() as conn:
            # Delete messages first
            conn.execute(
                "DELETE FROM messages WHERE conversation_id = ?",
                (conversation_id,),
            )
            # Delete conversation
            cursor = conn.execute(
                "DELETE FROM conversations WHERE id = ?",
                (conversation_id,),
            )
            conn.commit()
            return cursor.rowcount > 0

    def get_recent_messages(
        self, conversation_id: str, limit: int = 10
    ) -> List[Message]:
        """Get the most recent messages from a conversation."""
        with self._get_connection() as conn:
            rows = conn.execute(
                """
                SELECT * FROM messages
                WHERE conversation_id = ?
                ORDER BY timestamp DESC
                LIMIT ?
                """,
                (conversation_id, limit),
            ).fetchall()

            messages = []
            for row in reversed(rows):  # Reverse to get chronological order
                sources = []
                if row["sources"]:
                    sources_data = json.loads(row["sources"])
                    sources = [Source(**s) for s in sources_data]

                messages.append(
                    Message(
                        id=row["id"],
                        role=row["role"],
                        content=row["content"],
                        sources=sources,
                        timestamp=datetime.fromisoformat(row["timestamp"]),
                    )
                )

            return messages

    def close(self):
        """Close the database connection (no-op for SQLite with context manager)."""
        pass
