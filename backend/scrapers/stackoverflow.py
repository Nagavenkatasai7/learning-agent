"""Stack Overflow scraper using the free Stack Exchange API."""

from typing import List
import httpx
import asyncio
from urllib.parse import quote

from models import Source, SourceType
from scrapers.base import BaseScraper


class StackOverflowScraper(BaseScraper):
    """Scraper for Stack Overflow using the free Stack Exchange API."""

    BASE_URL = "https://api.stackexchange.com/2.3"

    def __init__(self):
        pass  # No API key needed for basic usage

    @property
    def source_type(self) -> SourceType:
        return SourceType.STACKOVERFLOW

    async def search(self, query: str, max_results: int = 5) -> List[Source]:
        """Search Stack Overflow for questions matching the query."""
        try:
            async with httpx.AsyncClient() as client:
                # Search for questions
                params = {
                    "order": "desc",
                    "sort": "relevance",
                    "intitle": query,
                    "site": "stackoverflow",
                    "filter": "withbody",
                    "pagesize": max_results,
                }

                response = await client.get(
                    f"{self.BASE_URL}/search/advanced",
                    params=params,
                    timeout=30.0,
                )
                response.raise_for_status()
                data = response.json()

                sources = []
                for item in data.get("items", [])[:max_results]:
                    # Get the accepted answer or top answer if available
                    answer_snippet = ""
                    if item.get("accepted_answer_id"):
                        answer_snippet = await self._get_answer(
                            client, item["accepted_answer_id"]
                        )
                    elif item.get("answer_count", 0) > 0:
                        # Get top answer for this question
                        answers = await self._get_top_answers(
                            client, item["question_id"], 1
                        )
                        if answers:
                            answer_snippet = answers[0]

                    # Build snippet from question body and answer
                    question_body = self._strip_html(item.get("body", ""))
                    snippet = question_body[:300]
                    if answer_snippet:
                        snippet += f"\n\nTop Answer: {answer_snippet[:200]}"

                    source = self._create_source(
                        title=item.get("title", "Stack Overflow Question"),
                        url=item.get("link", ""),
                        snippet=snippet,
                        relevance_score=min(0.9, item.get("score", 0) / 100 + 0.5),
                        score=item.get("score", 0),
                        answer_count=item.get("answer_count", 0),
                        is_answered=item.get("is_answered", False),
                        tags=item.get("tags", []),
                    )
                    sources.append(source)

                return sources

        except Exception as e:
            print(f"Stack Overflow scraper error: {e}")
            return []

    async def _get_answer(self, client: httpx.AsyncClient, answer_id: int) -> str:
        """Get a specific answer by ID."""
        try:
            params = {
                "site": "stackoverflow",
                "filter": "withbody",
            }
            response = await client.get(
                f"{self.BASE_URL}/answers/{answer_id}",
                params=params,
                timeout=10.0,
            )
            response.raise_for_status()
            data = response.json()

            items = data.get("items", [])
            if items:
                return self._strip_html(items[0].get("body", ""))
            return ""
        except Exception:
            return ""

    async def _get_top_answers(
        self, client: httpx.AsyncClient, question_id: int, limit: int = 1
    ) -> List[str]:
        """Get top answers for a question."""
        try:
            params = {
                "order": "desc",
                "sort": "votes",
                "site": "stackoverflow",
                "filter": "withbody",
                "pagesize": limit,
            }
            response = await client.get(
                f"{self.BASE_URL}/questions/{question_id}/answers",
                params=params,
                timeout=10.0,
            )
            response.raise_for_status()
            data = response.json()

            return [
                self._strip_html(item.get("body", ""))
                for item in data.get("items", [])[:limit]
            ]
        except Exception:
            return []

    def _strip_html(self, html: str) -> str:
        """Remove HTML tags from text."""
        import re

        # Remove HTML tags
        clean = re.sub(r"<[^>]+>", " ", html)
        # Decode HTML entities
        clean = clean.replace("&lt;", "<").replace("&gt;", ">")
        clean = clean.replace("&amp;", "&").replace("&quot;", '"')
        clean = clean.replace("&#39;", "'").replace("&nbsp;", " ")
        # Clean up whitespace
        clean = re.sub(r"\s+", " ", clean).strip()
        return clean
