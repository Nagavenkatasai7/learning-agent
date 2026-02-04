"""Quick test of the full agent flow."""

import asyncio
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

async def test_agent():
    """Test the full agent workflow."""
    from config import get_settings
    from memory.conversation import ConversationStorage
    from memory.vector_store import VectorStore
    from agent.orchestrator import AgentOrchestrator

    settings = get_settings()

    # Ensure data directory exists
    os.makedirs(os.path.dirname(settings.sqlite_db_path), exist_ok=True)
    os.makedirs(settings.chroma_db_path, exist_ok=True)

    # Initialize components
    print("Initializing components...")
    conversation_storage = ConversationStorage(settings.sqlite_db_path)
    vector_store = VectorStore(settings.chroma_db_path)

    orchestrator = AgentOrchestrator(
        anthropic_api_key=settings.anthropic_api_key,
        apify_api_token=settings.apify_api_token,
        conversation_storage=conversation_storage,
        vector_store=vector_store,
    )

    # Test query
    test_query = "What is Python programming language?"

    print(f"\n{'='*60}")
    print(f"TESTING AGENT WITH QUERY: {test_query}")
    print('='*60)

    try:
        response = await orchestrator.process_message(test_query)

        print(f"\n--- RESPONSE ---")
        print(f"Conversation ID: {response.conversation_id}")
        print(f"Message ID: {response.message_id}")
        print(f"\n--- SOURCES ({len(response.sources)}) ---")
        for i, source in enumerate(response.sources, 1):
            print(f"\n{i}. [{source.type.value.upper()}] {source.title}")
            print(f"   URL: {source.url}")
            print(f"   Snippet: {source.snippet[:100]}...")

        print(f"\n--- ANSWER ---")
        print(response.response[:1000])
        if len(response.response) > 1000:
            print("... [truncated]")

        print(f"\n{'='*60}")
        print("TEST PASSED!")
        print('='*60)

    except Exception as e:
        print(f"\nTEST FAILED: {e}")
        import traceback
        traceback.print_exc()

    finally:
        conversation_storage.close()


if __name__ == "__main__":
    asyncio.run(test_agent())
