"""FastAPI entry point for the learning agent backend."""

import os
from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sse_starlette.sse import EventSourceResponse
import json

from config import get_settings
from models import (
    ChatRequest,
    ChatResponse,
    ConversationSummary,
    Conversation,
    HealthResponse,
)
from agent.orchestrator import AgentOrchestrator
from memory.conversation import ConversationStorage
from memory.vector_store import VectorStore

settings = get_settings()

# Global instances
orchestrator: AgentOrchestrator = None
conversation_storage: ConversationStorage = None
vector_store: VectorStore = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize and cleanup resources."""
    global orchestrator, conversation_storage, vector_store

    # Ensure data directory exists
    os.makedirs(os.path.dirname(settings.sqlite_db_path), exist_ok=True)
    os.makedirs(settings.chroma_db_path, exist_ok=True)

    # Initialize components
    conversation_storage = ConversationStorage(settings.sqlite_db_path)
    vector_store = VectorStore(settings.chroma_db_path)
    orchestrator = AgentOrchestrator(
        anthropic_api_key=settings.anthropic_api_key,
        apify_api_token=settings.apify_api_token,
        conversation_storage=conversation_storage,
        vector_store=vector_store,
    )

    yield

    # Cleanup
    if conversation_storage:
        conversation_storage.close()


app = FastAPI(
    title="Learning Agent API",
    description="AI learning agent that searches multiple sources to provide accurate, sourced answers",
    version="1.0.0",
    lifespan=lifespan,
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.frontend_url, "http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health", response_model=HealthResponse)
async def health_check():
    """Health check endpoint."""
    return HealthResponse(status="healthy")


@app.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    """Send a message and get a response with sources."""
    try:
        response = await orchestrator.process_message(
            message=request.message,
            conversation_id=request.conversation_id,
        )
        return response
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/chat/stream")
async def chat_stream(request: ChatRequest):
    """Send a message and get a streaming response."""

    async def event_generator():
        try:
            async for chunk in orchestrator.process_message_stream(
                message=request.message,
                conversation_id=request.conversation_id,
            ):
                yield {
                    "event": "message",
                    "data": json.dumps(chunk.model_dump()),
                }
        except Exception as e:
            yield {
                "event": "error",
                "data": json.dumps({"error": str(e)}),
            }

    return EventSourceResponse(event_generator())


@app.get("/conversations", response_model=list[ConversationSummary])
async def list_conversations():
    """List all conversations."""
    return conversation_storage.list_conversations()


@app.get("/conversations/{conversation_id}", response_model=Conversation)
async def get_conversation(conversation_id: str):
    """Get a specific conversation by ID."""
    conversation = conversation_storage.get_conversation(conversation_id)
    if not conversation:
        raise HTTPException(status_code=404, detail="Conversation not found")
    return conversation


@app.delete("/conversations/{conversation_id}")
async def delete_conversation(conversation_id: str):
    """Delete a conversation."""
    success = conversation_storage.delete_conversation(conversation_id)
    if not success:
        raise HTTPException(status_code=404, detail="Conversation not found")
    return {"status": "deleted"}


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8000)
