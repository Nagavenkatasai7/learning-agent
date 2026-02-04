"""Google Search scraper using Apify."""

from typing import List
from apify_client import ApifyClient
import asyncio

from models import Source, SourceType
from scrapers.base import BaseScraper


class GoogleSearchScraper(BaseScraper):
    """Scraper for Google Search results using Apify."""

    # Actor ID for Google Search Scraper
    DEFAULT_ACTOR_ID = "nFJndFXA5zjCTuudP"

    def __init__(self, apify_token: str, actor_id: str = None):
        self.client = ApifyClient(apify_token)
        self.actor_id = actor_id or self.DEFAULT_ACTOR_ID

    @property
    def source_type(self) -> SourceType:
        return SourceType.GOOGLE

    async def search(self, query: str, max_results: int = 5) -> List[Source]:
        """Search Google for pages matching the query."""
        try:
            loop = asyncio.get_event_loop()
            results = await loop.run_in_executor(
                None, self._run_actor, query, max_results
            )
            return results
        except Exception as e:
            print(f"Google Search scraper error: {e}")
            return []

    def _run_actor(self, query: str, max_results: int) -> List[Source]:
        """Run the Apify actor."""
        # Input format matching the provided configuration
        run_input = {
            "queries": query,
            "resultsPerPage": max_results,
            "maxPagesPerQuery": 1,
            "aiMode": "aiModeOff",
            "perplexitySearch": {
                "enablePerplexity": False,
                "returnImages": False,
                "returnRelatedQuestions": False
            },
            "chatGptSearch": {
                "enableChatGpt": False
            },
            "maximumLeadsEnrichmentRecords": 0,
            "focusOnPaidAds": False,
            "searchLanguage": "",
            "languageCode": "",
            "forceExactMatch": False,
            "wordsInTitle": [],
            "wordsInText": [],
            "wordsInUrl": [],
            "mobileResults": False,
            "includeUnfilteredResults": False,
            "saveHtml": False,
            "saveHtmlToKeyValueStore": False,
            "includeIcons": False
        }

        try:
            print(f"[Google] Searching for: {query}")
            run = self.client.actor(self.actor_id).call(run_input=run_input)
            items = list(
                self.client.dataset(run["defaultDatasetId"]).iterate_items()
            )
            print(f"[Google] Found {len(items)} result items")

            sources = []

            for item in items:
                # Google search results can have different structures
                # Check for organic results first
                organic_results = item.get("organicResults", [])

                if organic_results:
                    for result in organic_results[:max_results]:
                        url = result.get("url", "") or result.get("link", "")
                        title = result.get("title", "Web Page")
                        description = result.get("description", "") or result.get("snippet", "")

                        if url:
                            source = self._create_source(
                                title=title,
                                url=url,
                                snippet=description,
                                relevance_score=0.7,
                                position=result.get("position", 0),
                            )
                            sources.append(source)

                        if len(sources) >= max_results:
                            break
                else:
                    # Handle flat result structure
                    url = item.get("url", "") or item.get("link", "")
                    title = item.get("title", "Web Page")
                    description = item.get("description", "") or item.get("snippet", "")

                    if url:
                        source = self._create_source(
                            title=title,
                            url=url,
                            snippet=description,
                            relevance_score=0.7,
                            position=item.get("position", 0),
                        )
                        sources.append(source)

                if len(sources) >= max_results:
                    break

            return sources[:max_results]
        except Exception as e:
            print(f"[Google] Apify actor error: {e}")
            return []
