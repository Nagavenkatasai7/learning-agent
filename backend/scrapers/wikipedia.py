"""Wikipedia scraper using the Wikipedia API."""

from typing import List
import httpx

from models import Source, SourceType
from scrapers.base import BaseScraper


class WikipediaScraper(BaseScraper):
    """Scraper for Wikipedia using the free Wikipedia API."""

    BASE_URL = "https://en.wikipedia.org/w/api.php"

    # Wikipedia requires a proper User-Agent header
    HEADERS = {
        "User-Agent": "LearningAgent/1.0 (https://github.com/learning-agent; learning-agent@example.com)"
    }

    def __init__(self):
        pass  # No API key needed

    @property
    def source_type(self) -> SourceType:
        return SourceType.WIKIPEDIA

    async def search(self, query: str, max_results: int = 5) -> List[Source]:
        """Search Wikipedia for articles matching the query."""
        try:
            print(f"[Wikipedia] Searching for: {query}")
            async with httpx.AsyncClient(headers=self.HEADERS) as client:
                # First, search for relevant pages
                search_params = {
                    "action": "query",
                    "list": "search",
                    "srsearch": query,
                    "srlimit": max_results,
                    "format": "json",
                }

                response = await client.get(
                    self.BASE_URL, params=search_params, timeout=30.0
                )
                response.raise_for_status()
                data = response.json()

                search_results = data.get("query", {}).get("search", [])
                print(f"[Wikipedia] Found {len(search_results)} results")

                # Get extracts for each result
                sources = []
                for result in search_results:
                    title = result.get("title", "")
                    page_id = result.get("pageid")

                    # Get page extract
                    extract = await self._get_extract(client, page_id)

                    # Clean up the snippet (remove HTML tags from search result)
                    snippet = extract or self._strip_html(result.get("snippet", ""))

                    source = self._create_source(
                        title=title,
                        url=f"https://en.wikipedia.org/wiki/{title.replace(' ', '_')}",
                        snippet=snippet,
                        relevance_score=0.8,  # Wikipedia is generally reliable
                        page_id=page_id,
                        word_count=result.get("wordcount", 0),
                    )
                    sources.append(source)

                return sources

        except Exception as e:
            print(f"[Wikipedia] scraper error: {e}")
            return []

    async def _get_extract(
        self, client: httpx.AsyncClient, page_id: int
    ) -> str:
        """Get the extract (summary) for a Wikipedia page."""
        try:
            params = {
                "action": "query",
                "pageids": page_id,
                "prop": "extracts",
                "exintro": True,
                "explaintext": True,
                "exsectionformat": "plain",
                "format": "json",
            }

            response = await client.get(
                self.BASE_URL, params=params, timeout=10.0
            )
            response.raise_for_status()
            data = response.json()

            pages = data.get("query", {}).get("pages", {})
            page_data = pages.get(str(page_id), {})
            return page_data.get("extract", "")[:1000]

        except Exception:
            return ""

    def _strip_html(self, html: str) -> str:
        """Remove HTML tags from text."""
        import re
        clean = re.sub(r"<[^>]+>", " ", html)
        clean = re.sub(r"\s+", " ", clean).strip()
        return clean

    async def get_full_article(self, title: str) -> str:
        """Get the full content of a Wikipedia article."""
        try:
            async with httpx.AsyncClient(headers=self.HEADERS) as client:
                params = {
                    "action": "query",
                    "titles": title,
                    "prop": "extracts",
                    "explaintext": True,
                    "format": "json",
                }

                response = await client.get(
                    self.BASE_URL, params=params, timeout=30.0
                )
                response.raise_for_status()
                data = response.json()

                pages = data.get("query", {}).get("pages", {})
                for page_id, page_data in pages.items():
                    if page_id != "-1":
                        return page_data.get("extract", "")

                return ""

        except Exception as e:
            print(f"[Wikipedia] full article error: {e}")
            return ""
