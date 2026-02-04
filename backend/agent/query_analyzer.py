"""Query analyzer to determine which sources to search."""

from typing import List
import anthropic

from models import SourceType, QueryAnalysis
from config import get_settings


class QueryAnalyzer:
    """Analyzes user queries to determine the best search strategy."""

    def __init__(self, anthropic_api_key: str):
        self.client = anthropic.Anthropic(api_key=anthropic_api_key)
        self.settings = get_settings()

    async def analyze(self, query: str) -> QueryAnalysis:
        """Analyze a query to determine search strategy."""

        system_prompt = """You are a query analyzer. Your job is to analyze user questions and determine:
1. The key search terms to use
2. Which sources would be most relevant to search
3. The nature of the query (technical, factual, opinion-based, etc.)

Available sources:
- youtube: Good for tutorials, explanations, how-to content
- reddit: Good for opinions, experiences, community discussions
- stackoverflow: Good for programming, technical questions, code issues
- google: Good for general web content, documentation
- wikipedia: Good for factual information, definitions, background

Respond in JSON format:
{
    "search_terms": ["term1", "term2"],
    "sources_to_search": ["source1", "source2"],
    "is_technical": true/false,
    "is_factual": true/false,
    "is_opinion_based": true/false,
    "needs_recent_info": true/false
}"""

        try:
            response = self.client.messages.create(
                model=self.settings.claude_model,
                max_tokens=500,
                system=system_prompt,
                messages=[{"role": "user", "content": f"Analyze this query: {query}"}],
            )

            # Parse the response
            content = response.content[0].text

            # Extract JSON from response
            import json
            import re

            # Try to find JSON in the response
            json_match = re.search(r"\{[^{}]*\}", content, re.DOTALL)
            if json_match:
                analysis_data = json.loads(json_match.group())
            else:
                # Fallback to default analysis
                analysis_data = self._default_analysis(query)

            # Map source names to SourceType
            source_mapping = {
                "youtube": SourceType.YOUTUBE,
                "reddit": SourceType.REDDIT,
                "stackoverflow": SourceType.STACKOVERFLOW,
                "google": SourceType.GOOGLE,
                "wikipedia": SourceType.WIKIPEDIA,
                "web": SourceType.WEB,
            }

            sources = []
            for source_name in analysis_data.get("sources_to_search", []):
                source_name_lower = source_name.lower()
                if source_name_lower in source_mapping:
                    sources.append(source_mapping[source_name_lower])

            # Ensure at least some sources
            if not sources:
                sources = [SourceType.GOOGLE, SourceType.WIKIPEDIA]

            return QueryAnalysis(
                query=query,
                search_terms=analysis_data.get("search_terms", [query]),
                sources_to_search=sources,
                is_technical=analysis_data.get("is_technical", False),
                is_factual=analysis_data.get("is_factual", False),
                is_opinion_based=analysis_data.get("is_opinion_based", False),
                needs_recent_info=analysis_data.get("needs_recent_info", False),
            )

        except Exception as e:
            print(f"Query analysis error: {e}")
            return self._create_default_analysis(query)

    def _default_analysis(self, query: str) -> dict:
        """Create default analysis data."""
        return {
            "search_terms": [query],
            "sources_to_search": ["google", "wikipedia"],
            "is_technical": False,
            "is_factual": True,
            "is_opinion_based": False,
            "needs_recent_info": False,
        }

    def _create_default_analysis(self, query: str) -> QueryAnalysis:
        """Create a default QueryAnalysis when analysis fails."""
        # Simple heuristics for source selection
        query_lower = query.lower()
        sources = []

        # Technical/programming queries
        if any(
            term in query_lower
            for term in [
                "code",
                "programming",
                "error",
                "bug",
                "function",
                "api",
                "python",
                "javascript",
                "react",
                "how to",
                "implement",
            ]
        ):
            sources.extend([SourceType.STACKOVERFLOW, SourceType.GOOGLE])

        # Tutorial/learning queries
        if any(
            term in query_lower
            for term in ["tutorial", "learn", "guide", "explain", "how does"]
        ):
            sources.append(SourceType.YOUTUBE)

        # Opinion/discussion queries
        if any(
            term in query_lower
            for term in [
                "best",
                "recommend",
                "opinion",
                "experience",
                "should i",
                "vs",
                "compared",
            ]
        ):
            sources.append(SourceType.REDDIT)

        # Factual queries
        if any(
            term in query_lower
            for term in ["what is", "define", "history", "who is", "when did"]
        ):
            sources.append(SourceType.WIKIPEDIA)

        # Default to Google and Wikipedia if no specific sources identified
        if not sources:
            sources = [SourceType.GOOGLE, SourceType.WIKIPEDIA]

        return QueryAnalysis(
            query=query,
            search_terms=[query],
            sources_to_search=list(set(sources))[:4],  # Limit to 4 sources
            is_technical="code" in query_lower or "programming" in query_lower,
            is_factual="what is" in query_lower or "define" in query_lower,
            is_opinion_based="best" in query_lower or "recommend" in query_lower,
            needs_recent_info="latest" in query_lower or "2024" in query_lower,
        )
