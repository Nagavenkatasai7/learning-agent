"""General web scraper using Apify."""

from typing import List
from apify_client import ApifyClient
import asyncio

from models import Source, SourceType
from scrapers.base import BaseScraper


class WebScraper(BaseScraper):
    """General web scraper for extracting content from URLs using Apify."""

    # Actor ID for Web Scraper
    DEFAULT_ACTOR_ID = "moJRLRc85AitArpNN"

    def __init__(self, apify_token: str, actor_id: str = None):
        self.client = ApifyClient(apify_token)
        self.actor_id = actor_id or self.DEFAULT_ACTOR_ID

    @property
    def source_type(self) -> SourceType:
        return SourceType.WEB

    async def search(self, query: str, max_results: int = 5) -> List[Source]:
        """
        Note: This scraper is meant to extract content from specific URLs.
        For search, use GoogleSearchScraper first, then use this to extract content.
        """
        # This scraper is better suited for URL extraction, not search
        return []

    async def extract_content(self, urls: List[str]) -> List[Source]:
        """Extract content from specific URLs."""
        try:
            loop = asyncio.get_event_loop()
            results = await loop.run_in_executor(None, self._run_actor, urls)
            return results
        except Exception as e:
            print(f"Web scraper error: {e}")
            return []

    def _run_actor(self, urls: List[str]) -> List[Source]:
        """Run the Apify actor to extract content from URLs."""
        # Page function that properly uses context.jQuery
        page_function = """
async function pageFunction(context) {
    const { request, log, jQuery } = context;
    const $ = jQuery;

    // Get page title
    const pageTitle = $('title').first().text() || $('h1').first().text() || 'Untitled';
    const h1 = $('h1').first().text();
    const first_h2 = $('h2').first().text();

    // Get main content - try common content selectors
    let content = '';
    const selectors = [
        'article', 'main', '.content', '.post-content',
        '.article-body', '#content', '.entry-content',
        '.markdown-body', '.prose', '.post-body', '#mw-content-text'
    ];

    for (const selector of selectors) {
        const element = $(selector);
        if (element.length) {
            content = element.text();
            break;
        }
    }

    // Fallback to body text
    if (!content) {
        content = $('body').text();
    }

    // Clean up whitespace
    content = content.replace(/\\s+/g, ' ').trim();

    // Get description meta tag
    const description = $('meta[name="description"]').attr('content') ||
                        $('meta[property="og:description"]').attr('content') || '';

    log.info('URL: ' + request.url + ', TITLE: ' + pageTitle);

    return {
        url: request.url,
        pageTitle: pageTitle.trim(),
        h1: h1 ? h1.trim() : '',
        first_h2: first_h2 ? first_h2.trim() : '',
        description: description.trim(),
        content: content.substring(0, 5000)
    };
}
"""

        # Input format matching the provided configuration
        run_input = {
            "runMode": "PRODUCTION",
            "startUrls": [{"url": url} for url in urls],
            "keepUrlFragments": False,
            "respectRobotsTxtFile": True,
            "linkSelector": "",  # Don't follow links
            "globs": [],
            "pseudoUrls": [],
            "excludes": [
                {"glob": "/**/*.{png,jpg,jpeg,pdf,gif,svg,ico}"}
            ],
            "pageFunction": page_function,
            "injectJQuery": True,
            "proxyConfiguration": {
                "useApifyProxy": True
            },
            "proxyRotation": "RECOMMENDED",
            "initialCookies": [],
            "useChrome": False,
            "headless": True,
            "ignoreSslErrors": False,
            "ignoreCorsAndCsp": False,
            "downloadMedia": False,
            "downloadCss": True,
            "maxRequestRetries": 3,
            "maxPagesPerCrawl": len(urls),
            "maxResultsPerCrawl": len(urls),
            "maxCrawlingDepth": 0,
            "maxConcurrency": 10,
            "pageLoadTimeoutSecs": 60,
            "pageFunctionTimeoutSecs": 60,
            "waitUntil": ["networkidle2"],
            "preNavigationHooks": """[
                async (crawlingContext, gotoOptions) => {},
            ]""",
            "postNavigationHooks": """[
                async (crawlingContext) => {},
            ]""",
            "breakpointLocation": "NONE",
            "closeCookieModals": True,
            "maxScrollHeightPixels": 5000,
            "debugLog": False,
            "browserLog": False,
            "customData": {}
        }

        try:
            print(f"[Web] Extracting content from {len(urls)} URLs")
            run = self.client.actor(self.actor_id).call(run_input=run_input)
            items = list(
                self.client.dataset(run["defaultDatasetId"]).iterate_items()
            )
            print(f"[Web] Extracted {len(items)} results")

            sources = []
            for item in items:
                # Build snippet from description and content
                description = item.get("description", "")
                content = item.get("content", "")
                h1 = item.get("h1", "")

                snippet = description if description else content[:500]

                # Add h1 context if available
                if h1 and h1 not in snippet:
                    snippet = f"{h1}. {snippet}"

                source = self._create_source(
                    title=item.get("pageTitle", "Web Page"),
                    url=item.get("url", ""),
                    snippet=snippet,
                    relevance_score=0.5,
                )
                sources.append(source)

            return sources
        except Exception as e:
            print(f"[Web] Apify actor error: {e}")
            return []
