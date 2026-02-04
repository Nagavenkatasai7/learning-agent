"""YouTube scraper using Apify."""

from typing import List
from apify_client import ApifyClient
import asyncio

from models import Source, SourceType
from scrapers.base import BaseScraper


class YouTubeScraper(BaseScraper):
    """Scraper for YouTube videos using Apify."""

    # Actor ID for YouTube Scraper
    DEFAULT_ACTOR_ID = "h7sDV53CddomktSi5"

    def __init__(self, apify_token: str, actor_id: str = None):
        self.client = ApifyClient(apify_token)
        self.actor_id = actor_id or self.DEFAULT_ACTOR_ID

    @property
    def source_type(self) -> SourceType:
        return SourceType.YOUTUBE

    async def search(self, query: str, max_results: int = 5) -> List[Source]:
        """Search YouTube for videos matching the query."""
        try:
            # Run the actor synchronously in a thread pool
            loop = asyncio.get_event_loop()
            results = await loop.run_in_executor(
                None, self._run_actor, query, max_results
            )
            return results
        except Exception as e:
            print(f"YouTube scraper error: {e}")
            return []

    def _run_actor(self, query: str, max_results: int) -> List[Source]:
        """Run the Apify actor."""
        # Input format matching the provided configuration
        run_input = {
            "searchQueries": [query],
            "maxResults": max_results,
            "maxResultsShorts": 0,
            "maxResultStreams": 0,
            "startUrls": [],
            "subtitlesLanguage": "en",
            "subtitlesFormat": "srt"
        }

        try:
            print(f"[YouTube] Searching for: {query}")
            run = self.client.actor(self.actor_id).call(run_input=run_input)
            items = list(
                self.client.dataset(run["defaultDatasetId"]).iterate_items()
            )
            print(f"[YouTube] Found {len(items)} results")

            sources = []
            for item in items[:max_results]:
                # Extract transcript/description for snippet
                snippet = ""

                # Try to get subtitles/transcript first
                if item.get("subtitles"):
                    # Handle subtitles - could be string or list
                    subtitles = item.get("subtitles")
                    if isinstance(subtitles, str):
                        snippet = subtitles[:500]
                    elif isinstance(subtitles, list):
                        subtitle_text = " ".join(
                            [s.get("text", "") if isinstance(s, dict) else str(s)
                             for s in subtitles[:20]]
                        )
                        snippet = subtitle_text[:500]

                # Fallback to description
                if not snippet:
                    snippet = item.get("description", "") or item.get("text", "")

                # Build the URL
                video_url = item.get("url", "")
                if not video_url and item.get("id"):
                    video_url = f"https://www.youtube.com/watch?v={item.get('id')}"

                source = self._create_source(
                    title=item.get("title", "YouTube Video"),
                    url=video_url,
                    snippet=snippet,
                    relevance_score=0.7,
                    channel=item.get("channelName", "") or item.get("channel", ""),
                    views=item.get("viewCount", 0) or item.get("views", 0),
                    duration=item.get("duration", ""),
                    published=item.get("date", "") or item.get("uploadDate", ""),
                )
                sources.append(source)

            return sources
        except Exception as e:
            print(f"[YouTube] Apify actor error: {e}")
            return []
