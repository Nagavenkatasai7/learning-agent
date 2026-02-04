"""Response builder that synthesizes answers from sources using Claude."""

from typing import List, AsyncIterator
import anthropic

from models import Source, StreamChunk
from config import get_settings


class ResponseBuilder:
    """Builds responses from sources using Claude with strict RAG."""

    def __init__(self, anthropic_api_key: str):
        self.client = anthropic.Anthropic(api_key=anthropic_api_key)
        self.settings = get_settings()

    def _build_system_prompt(self) -> str:
        """Build the system prompt for response generation."""
        return """You are a knowledgeable AI assistant that ONLY answers based on the provided sources.

CRITICAL RULES:
1. ONLY use information from the provided sources to answer questions
2. ALWAYS cite your sources using [Source: title] format when making claims
3. If the sources don't contain enough information to answer the question, say "I couldn't find reliable information about this in my sources"
4. NEVER make up information or use knowledge outside the provided sources
5. If sources have conflicting information, present both views and note the disagreement
6. Be concise but thorough - cover the key points from the sources

RESPONSE FORMAT:
- Start with a direct answer to the question
- Support claims with citations from sources
- End with a brief summary if the topic is complex
- Use bullet points for lists of items

Remember: It's better to say "I don't have enough information" than to make something up."""

    def _format_sources_for_prompt(self, sources: List[Source]) -> str:
        """Format sources for inclusion in the prompt."""
        if not sources:
            return "No sources available."

        formatted = []
        for i, source in enumerate(sources, 1):
            source_text = f"""
Source {i}: {source.title}
Type: {source.type.value}
URL: {source.url}
Content: {source.snippet}
"""
            if source.metadata:
                if source.metadata.get("score"):
                    source_text += f"Score/Votes: {source.metadata['score']}\n"
                if source.metadata.get("tags"):
                    source_text += f"Tags: {', '.join(source.metadata['tags'])}\n"

            formatted.append(source_text)

        return "\n---\n".join(formatted)

    async def build_response(
        self,
        query: str,
        sources: List[Source],
        conversation_history: List[dict],
    ) -> str:
        """Build a response from sources."""
        sources_text = self._format_sources_for_prompt(sources)

        user_message = f"""Based on the following sources, answer this question: {query}

SOURCES:
{sources_text}

Remember to cite sources using [Source: title] format and only use information from these sources."""

        # Build messages with conversation history
        messages = conversation_history.copy() if conversation_history else []
        messages.append({"role": "user", "content": user_message})

        try:
            response = self.client.messages.create(
                model=self.settings.claude_model,
                max_tokens=self.settings.max_tokens,
                system=self._build_system_prompt(),
                messages=messages,
            )

            return response.content[0].text

        except Exception as e:
            print(f"Response builder error: {e}")
            return f"I encountered an error while generating a response. Please try again. Error: {str(e)}"

    async def build_response_stream(
        self,
        query: str,
        sources: List[Source],
        conversation_history: List[dict],
    ) -> AsyncIterator[StreamChunk]:
        """Build a streaming response from sources."""
        sources_text = self._format_sources_for_prompt(sources)

        user_message = f"""Based on the following sources, answer this question: {query}

SOURCES:
{sources_text}

Remember to cite sources using [Source: title] format and only use information from these sources."""

        # Build messages with conversation history
        messages = conversation_history.copy() if conversation_history else []
        messages.append({"role": "user", "content": user_message})

        try:
            # First, yield the sources
            for source in sources:
                yield StreamChunk(type="source", source=source)

            # Then stream the response
            with self.client.messages.stream(
                model=self.settings.claude_model,
                max_tokens=self.settings.max_tokens,
                system=self._build_system_prompt(),
                messages=messages,
            ) as stream:
                for text in stream.text_stream:
                    yield StreamChunk(type="text", content=text)

            # Signal completion
            yield StreamChunk(type="done")

        except Exception as e:
            print(f"Response builder stream error: {e}")
            yield StreamChunk(type="error", error=str(e))

    def build_no_sources_response(self, query: str) -> str:
        """Build a response when no sources are available."""
        return f"""I wasn't able to find relevant sources to answer your question about "{query}".

This could be because:
- The topic is very niche or specialized
- The search terms didn't match available content
- There might be network issues reaching the sources

Would you like me to try a different search approach, or can you rephrase your question?"""
