"""Pydantic models for request/response schemas."""

from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime
from enum import Enum
import uuid


class SourceType(str, Enum):
    """Types of sources that can be searched."""
    YOUTUBE = "youtube"
    REDDIT = "reddit"
    STACKOVERFLOW = "stackoverflow"
    GOOGLE = "google"
    WIKIPEDIA = "wikipedia"
    WEB = "web"


class Source(BaseModel):
    """A source used to generate a response."""
    type: SourceType
    title: str
    url: str
    snippet: str
    relevance_score: float = Field(default=0.0, ge=0.0, le=1.0)
    metadata: dict = Field(default_factory=dict)


class ChatRequest(BaseModel):
    """Request model for chat endpoint."""
    message: str = Field(..., min_length=1, max_length=10000)
    conversation_id: Optional[str] = None


class ChatResponse(BaseModel):
    """Response model for chat endpoint."""
    response: str
    sources: List[Source]
    conversation_id: str
    message_id: str


class StreamChunk(BaseModel):
    """A chunk of streaming response."""
    type: str  # "text", "source", "done", "error"
    content: Optional[str] = None
    source: Optional[Source] = None
    error: Optional[str] = None


class Message(BaseModel):
    """A single message in a conversation."""
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    role: str  # "user" or "assistant"
    content: str
    sources: List[Source] = Field(default_factory=list)
    timestamp: datetime = Field(default_factory=datetime.utcnow)


class Conversation(BaseModel):
    """A conversation with message history."""
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    title: Optional[str] = None
    messages: List[Message] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)


class ConversationSummary(BaseModel):
    """Summary of a conversation for listing."""
    id: str
    title: Optional[str]
    message_count: int
    created_at: datetime
    updated_at: datetime


class QueryAnalysis(BaseModel):
    """Analysis of a user query to determine search strategy."""
    query: str
    search_terms: List[str]
    sources_to_search: List[SourceType]
    is_technical: bool = False
    is_factual: bool = False
    is_opinion_based: bool = False
    needs_recent_info: bool = False


class HealthResponse(BaseModel):
    """Health check response."""
    status: str
    version: str = "1.0.0"
