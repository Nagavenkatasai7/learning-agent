"""Test script for individual scrapers."""

import asyncio
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

APIFY_TOKEN = os.getenv("APIFY_API_TOKEN")

async def test_youtube_scraper():
    """Test the YouTube scraper."""
    from scrapers.youtube import YouTubeScraper

    print("\n" + "="*50)
    print("TESTING YOUTUBE SCRAPER")
    print("="*50)

    scraper = YouTubeScraper(APIFY_TOKEN)
    results = await scraper.search("Python tutorial for beginners", max_results=3)

    print(f"\nFound {len(results)} results:")
    for i, source in enumerate(results, 1):
        print(f"\n--- Result {i} ---")
        print(f"Title: {source.title}")
        print(f"URL: {source.url}")
        print(f"Channel: {source.metadata.get('channel', 'N/A')}")
        print(f"Snippet: {source.snippet[:200]}...")

    return len(results) > 0


async def test_reddit_scraper():
    """Test the Reddit scraper."""
    from scrapers.reddit import RedditScraper

    print("\n" + "="*50)
    print("TESTING REDDIT SCRAPER")
    print("="*50)

    scraper = RedditScraper(APIFY_TOKEN)
    results = await scraper.search("best programming language 2024", max_results=3)

    print(f"\nFound {len(results)} results:")
    for i, source in enumerate(results, 1):
        print(f"\n--- Result {i} ---")
        print(f"Title: {source.title}")
        print(f"URL: {source.url}")
        print(f"Subreddit: {source.metadata.get('subreddit', 'N/A')}")
        print(f"Snippet: {source.snippet[:200]}...")

    return len(results) > 0


async def test_google_scraper():
    """Test the Google Search scraper."""
    from scrapers.google_search import GoogleSearchScraper

    print("\n" + "="*50)
    print("TESTING GOOGLE SEARCH SCRAPER")
    print("="*50)

    scraper = GoogleSearchScraper(APIFY_TOKEN)
    results = await scraper.search("what is machine learning", max_results=3)

    print(f"\nFound {len(results)} results:")
    for i, source in enumerate(results, 1):
        print(f"\n--- Result {i} ---")
        print(f"Title: {source.title}")
        print(f"URL: {source.url}")
        print(f"Snippet: {source.snippet[:200]}...")

    return len(results) > 0


async def test_web_scraper():
    """Test the Web scraper."""
    from scrapers.web_scraper import WebScraper

    print("\n" + "="*50)
    print("TESTING WEB SCRAPER")
    print("="*50)

    scraper = WebScraper(APIFY_TOKEN)
    results = await scraper.extract_content(["https://en.wikipedia.org/wiki/Python_(programming_language)"])

    print(f"\nFound {len(results)} results:")
    for i, source in enumerate(results, 1):
        print(f"\n--- Result {i} ---")
        print(f"Title: {source.title}")
        print(f"URL: {source.url}")
        print(f"Snippet: {source.snippet[:200]}...")

    return len(results) > 0


async def test_stackoverflow_scraper():
    """Test the Stack Overflow scraper (free API)."""
    from scrapers.stackoverflow import StackOverflowScraper

    print("\n" + "="*50)
    print("TESTING STACK OVERFLOW SCRAPER")
    print("="*50)

    scraper = StackOverflowScraper()
    results = await scraper.search("python list comprehension", max_results=3)

    print(f"\nFound {len(results)} results:")
    for i, source in enumerate(results, 1):
        print(f"\n--- Result {i} ---")
        print(f"Title: {source.title}")
        print(f"URL: {source.url}")
        print(f"Score: {source.metadata.get('score', 'N/A')}")
        print(f"Snippet: {source.snippet[:200]}...")

    return len(results) > 0


async def test_wikipedia_scraper():
    """Test the Wikipedia scraper (free API)."""
    from scrapers.wikipedia import WikipediaScraper

    print("\n" + "="*50)
    print("TESTING WIKIPEDIA SCRAPER")
    print("="*50)

    scraper = WikipediaScraper()
    results = await scraper.search("artificial intelligence", max_results=3)

    print(f"\nFound {len(results)} results:")
    for i, source in enumerate(results, 1):
        print(f"\n--- Result {i} ---")
        print(f"Title: {source.title}")
        print(f"URL: {source.url}")
        print(f"Snippet: {source.snippet[:200]}...")

    return len(results) > 0


async def test_single_scraper(scraper_name: str):
    """Test a single scraper by name."""
    tests = {
        "youtube": test_youtube_scraper,
        "reddit": test_reddit_scraper,
        "google": test_google_scraper,
        "web": test_web_scraper,
        "stackoverflow": test_stackoverflow_scraper,
        "wikipedia": test_wikipedia_scraper,
    }

    if scraper_name not in tests:
        print(f"Unknown scraper: {scraper_name}")
        print(f"Available: {', '.join(tests.keys())}")
        return False

    return await tests[scraper_name]()


async def test_all_scrapers():
    """Test all scrapers."""
    results = {
        "YouTube": await test_youtube_scraper(),
        "Reddit": await test_reddit_scraper(),
        "Google": await test_google_scraper(),
        "Web": await test_web_scraper(),
        "StackOverflow": await test_stackoverflow_scraper(),
        "Wikipedia": await test_wikipedia_scraper(),
    }

    print("\n" + "="*50)
    print("TEST RESULTS SUMMARY")
    print("="*50)
    for scraper, passed in results.items():
        status = "✓ PASSED" if passed else "✗ FAILED"
        print(f"{scraper}: {status}")

    return all(results.values())


if __name__ == "__main__":
    import sys

    if len(sys.argv) > 1:
        scraper_name = sys.argv[1].lower()
        asyncio.run(test_single_scraper(scraper_name))
    else:
        print("Usage: python test_scrapers.py [scraper_name]")
        print("Available scrapers: youtube, reddit, google, web, stackoverflow, wikipedia")
        print("Or run without arguments to test all scrapers")
        print("\nTesting YouTube scraper only...")
        asyncio.run(test_single_scraper("youtube"))
