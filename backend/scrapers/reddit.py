"""Reddit scraper using Apify."""

from typing import List
from apify_client import ApifyClient
import asyncio

from models import Source, SourceType
from scrapers.base import BaseScraper


class RedditScraper(BaseScraper):
    """Scraper for Reddit posts and comments using Apify."""

    # Actor ID for Reddit Scraper
    DEFAULT_ACTOR_ID = "oAuCIx3ItNrs2okjQ"

    def __init__(self, apify_token: str, actor_id: str = None):
        self.client = ApifyClient(apify_token)
        self.actor_id = actor_id or self.DEFAULT_ACTOR_ID

    @property
    def source_type(self) -> SourceType:
        return SourceType.REDDIT

    async def search(self, query: str, max_results: int = 5) -> List[Source]:
        """Search Reddit for posts matching the query."""
        try:
            loop = asyncio.get_event_loop()
            results = await loop.run_in_executor(
                None, self._run_actor, query, max_results
            )
            return results
        except Exception as e:
            print(f"Reddit scraper error: {e}")
            return []

    def _run_actor(self, query: str, max_results: int) -> List[Source]:
        """Run the Apify actor."""
        # Input format matching the provided configuration
        run_input = {
            "startUrls": [],
            "skipComments": False,
            "skipUserPosts": False,
            "skipCommunity": False,
            "ignoreStartUrls": False,
            "searchPosts": True,
            "searchComments": False,
            "searchCommunities": False,
            "searchUsers": False,
            "searches": [query],  # Search query
            "sort": "relevance",
            "includeNSFW": False,
            "maxItems": max_results,
            "maxPostCount": max_results,
            "maxComments": 10,
            "maxCommunitiesCount": 2,
            "maxUserCount": 2,
            "scrollTimeout": 40,
            "proxy": {
                "useApifyProxy": True,
                "apifyProxyGroups": ["RESIDENTIAL"]
            },
            "debugMode": False
        }

        try:
            print(f"[Reddit] Searching for: {query}")
            run = self.client.actor(self.actor_id).call(run_input=run_input)
            items = list(
                self.client.dataset(run["defaultDatasetId"]).iterate_items()
            )
            print(f"[Reddit] Found {len(items)} results")

            sources = []
            for item in items[:max_results]:
                # Build snippet from post body and top comments
                snippet = ""

                # Get post body/selftext
                body = item.get("body", "") or item.get("selftext", "") or item.get("text", "")
                title = item.get("title", "Reddit Post")

                if body:
                    snippet = body[:400]

                # Add top comments to snippet if available
                comments = item.get("comments", [])
                if comments and isinstance(comments, list):
                    top_comments = []
                    for c in comments[:3]:
                        if isinstance(c, dict):
                            comment_body = c.get("body", "") or c.get("text", "")
                            if comment_body:
                                top_comments.append(comment_body[:150])
                        elif isinstance(c, str):
                            top_comments.append(c[:150])

                    if top_comments:
                        comment_text = " | ".join(top_comments)
                        if snippet:
                            snippet = f"{snippet}\n\nTop comments: {comment_text}"
                        else:
                            snippet = f"Top comments: {comment_text}"

                # Build URL
                url = item.get("url", "") or item.get("permalink", "")
                if url and not url.startswith("http"):
                    url = f"https://www.reddit.com{url}"

                # Get subreddit
                subreddit = item.get("subreddit", "") or item.get("communityName", "")
                if subreddit and not subreddit.startswith("r/"):
                    subreddit = f"r/{subreddit}"

                source = self._create_source(
                    title=title,
                    url=url,
                    snippet=snippet or title,
                    relevance_score=0.6,
                    subreddit=subreddit,
                    score=item.get("score", 0) or item.get("upvotes", 0),
                    num_comments=item.get("numberOfComments", 0) or item.get("numComments", 0),
                    author=item.get("author", "") or item.get("username", ""),
                )
                sources.append(source)

            return sources
        except Exception as e:
            print(f"[Reddit] Apify actor error: {e}")
            return []
