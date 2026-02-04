"""Base scraper interface."""

from abc import ABC, abstractmethod
from typing import List
from models import Source, SourceType


class BaseScraper(ABC):
    """Abstract base class for all scrapers."""

    @property
    @abstractmethod
    def source_type(self) -> SourceType:
        """Return the type of source this scraper handles."""
        pass

    @abstractmethod
    async def search(self, query: str, max_results: int = 5) -> List[Source]:
        """
        Search for content matching the query.

        Args:
            query: The search query
            max_results: Maximum number of results to return

        Returns:
            List of Source objects with search results
        """
        pass

    def _create_source(
        self,
        title: str,
        url: str,
        snippet: str,
        relevance_score: float = 0.5,
        **metadata,
    ) -> Source:
        """Helper to create a Source object."""
        return Source(
            type=self.source_type,
            title=title,
            url=url,
            snippet=snippet[:500] if snippet else "",  # Limit snippet length
            relevance_score=relevance_score,
            metadata=metadata,
        )
