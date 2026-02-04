"""Main agent orchestrator that coordinates all components."""

import asyncio
import uuid
from typing import List, Optional, AsyncIterator

from models import (
    Source,
    SourceType,
    ChatResponse,
    StreamChunk,
    Message,
    QueryAnalysis,
)
from config import get_settings
from memory.conversation import ConversationStorage
from memory.vector_store import VectorStore
from memory.context_manager import ContextManager
from agent.query_analyzer import QueryAnalyzer
from agent.response_builder import ResponseBuilder
from scrapers import (
    YouTubeScraper,
    RedditScraper,
    GoogleSearchScraper,
    StackOverflowScraper,
    WikipediaScraper,
)


class AgentOrchestrator:
    """Orchestrates the entire agent workflow."""

    def __init__(
        self,
        anthropic_api_key: str,
        apify_api_token: str,
        conversation_storage: ConversationStorage,
        vector_store: VectorStore,
    ):
        self.settings = get_settings()

        # Initialize components
        self.query_analyzer = QueryAnalyzer(anthropic_api_key)
        self.response_builder = ResponseBuilder(anthropic_api_key)
        self.context_manager = ContextManager(conversation_storage, vector_store)

        # Initialize scrapers
        self.scrapers = {
            SourceType.YOUTUBE: YouTubeScraper(
                apify_api_token, self.settings.apify_youtube_actor
            ),
            SourceType.REDDIT: RedditScraper(
                apify_api_token, self.settings.apify_reddit_actor
            ),
            SourceType.GOOGLE: GoogleSearchScraper(
                apify_api_token, self.settings.apify_google_actor
            ),
            SourceType.STACKOVERFLOW: StackOverflowScraper(),
            SourceType.WIKIPEDIA: WikipediaScraper(),
        }

        self.conversation_storage = conversation_storage
        self.vector_store = vector_store

    async def process_message(
        self,
        message: str,
        conversation_id: Optional[str] = None,
    ) -> ChatResponse:
        """Process a message and return a response with sources."""

        # Create or use existing conversation
        if not conversation_id:
            conversation_id = str(uuid.uuid4())

        # Get context from conversation history
        context = self.context_manager.get_context(conversation_id, message)

        # Build conversation history for the LLM
        conversation_history = self.context_manager.build_conversation_history(
            context["recent_messages"],
            context.get("relevant_past"),
        )

        # Store the user message
        user_message = Message(role="user", content=message)
        self.context_manager.store_message(conversation_id, user_message)

        # Update conversation title if this is the first message
        if not context["recent_messages"]:
            title = self.context_manager.generate_conversation_title(message)
            self.conversation_storage.update_conversation_title(conversation_id, title)

        # Analyze the query
        analysis = await self.query_analyzer.analyze(message)

        # Search sources in parallel
        sources = await self._search_sources(analysis)

        # Store sources for future reference
        self.context_manager.store_sources(sources)

        # Build response
        if sources:
            response_text = await self.response_builder.build_response(
                query=message,
                sources=sources,
                conversation_history=conversation_history,
            )
        else:
            response_text = self.response_builder.build_no_sources_response(message)

        # Store the assistant message
        assistant_message = Message(
            role="assistant",
            content=response_text,
            sources=sources,
        )
        self.context_manager.store_message(conversation_id, assistant_message)

        return ChatResponse(
            response=response_text,
            sources=sources,
            conversation_id=conversation_id,
            message_id=assistant_message.id,
        )

    async def process_message_stream(
        self,
        message: str,
        conversation_id: Optional[str] = None,
    ) -> AsyncIterator[StreamChunk]:
        """Process a message and stream the response."""

        # Create or use existing conversation
        if not conversation_id:
            conversation_id = str(uuid.uuid4())

        # Get context from conversation history
        context = self.context_manager.get_context(conversation_id, message)

        # Build conversation history for the LLM
        conversation_history = self.context_manager.build_conversation_history(
            context["recent_messages"],
            context.get("relevant_past"),
        )

        # Store the user message
        user_message = Message(role="user", content=message)
        self.context_manager.store_message(conversation_id, user_message)

        # Update conversation title if this is the first message
        if not context["recent_messages"]:
            title = self.context_manager.generate_conversation_title(message)
            self.conversation_storage.update_conversation_title(conversation_id, title)

        # Analyze the query
        analysis = await self.query_analyzer.analyze(message)

        # Search sources in parallel
        sources = await self._search_sources(analysis)

        # Store sources for future reference
        self.context_manager.store_sources(sources)

        # Stream response
        full_response = ""
        if sources:
            async for chunk in self.response_builder.build_response_stream(
                query=message,
                sources=sources,
                conversation_history=conversation_history,
            ):
                if chunk.type == "text" and chunk.content:
                    full_response += chunk.content
                yield chunk
        else:
            response_text = self.response_builder.build_no_sources_response(message)
            full_response = response_text
            yield StreamChunk(type="text", content=response_text)
            yield StreamChunk(type="done")

        # Store the assistant message
        assistant_message = Message(
            role="assistant",
            content=full_response,
            sources=sources,
        )
        self.context_manager.store_message(conversation_id, assistant_message)

    async def _search_sources(self, analysis: QueryAnalysis) -> List[Source]:
        """Search all relevant sources in parallel."""
        search_tasks = []

        for source_type in analysis.sources_to_search:
            if source_type in self.scrapers:
                scraper = self.scrapers[source_type]
                # Use the primary search term
                search_term = analysis.search_terms[0] if analysis.search_terms else analysis.query
                search_tasks.append(
                    self._search_with_timeout(
                        scraper, search_term, self.settings.max_sources_per_type
                    )
                )

        # Execute all searches in parallel
        results = await asyncio.gather(*search_tasks, return_exceptions=True)

        # Collect and deduplicate sources
        all_sources = []
        seen_urls = set()

        for result in results:
            if isinstance(result, Exception):
                print(f"Search error: {result}")
                continue

            for source in result:
                if source.url not in seen_urls:
                    seen_urls.add(source.url)
                    all_sources.append(source)

        # Sort by relevance and limit total
        all_sources.sort(key=lambda s: s.relevance_score, reverse=True)
        return all_sources[: self.settings.max_total_sources]

    async def _search_with_timeout(
        self, scraper, query: str, max_results: int, timeout: float = 60.0
    ) -> List[Source]:
        """Search with a timeout."""
        try:
            return await asyncio.wait_for(
                scraper.search(query, max_results),
                timeout=timeout,
            )
        except asyncio.TimeoutError:
            print(f"Search timeout for {scraper.source_type}")
            return []
        except Exception as e:
            print(f"Search error for {scraper.source_type}: {e}")
            return []
