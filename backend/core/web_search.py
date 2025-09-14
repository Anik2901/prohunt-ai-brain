import asyncio
from typing import List, Dict, Optional
from datetime import datetime, timedelta
import httpx
from duckduckgo_search import DDGS
import hashlib
import json
from bs4 import BeautifulSoup
import trafilatura

class WebSearchEngine:
    """Handles web searches with caching and source tracking"""

    def __init__(self, cache_duration_hours: int = 24):
        self.ddgs = DDGS()
        self.cache = {}  # Simple in-memory cache, use Redis in production
        self.cache_duration = timedelta(hours=cache_duration_hours)

    async def search(self, query: str, max_results: int = 5) -> List[Dict]:
        """
        Search the web and return results with metadata
        """
        # Check cache first
        cache_key = hashlib.md5(query.encode()).hexdigest()
        if cache_key in self.cache:
            cached = self.cache[cache_key]
            if datetime.now() - cached["timestamp"] < self.cache_duration:
                return cached["results"]

        results = []

        try:
            # Use DuckDuckGo for privacy-friendly search
            search_results = self.ddgs.text(query, max_results=max_results)

            for result in search_results:
                processed = await self._process_result(result)
                if processed:
                    results.append(processed)

        except Exception as e:
            print(f"Search error: {e}")

        # Cache results
        self.cache[cache_key] = {
            "timestamp": datetime.now(),
            "results": results
        }

        return results

    async def _process_result(self, result: Dict) -> Optional[Dict]:
        """Process and extract content from search result"""
        try:
            url = result.get("link", "")
            title = result.get("title", "")
            snippet = result.get("snippet", "")

            # Try to fetch full content
            content = await self._fetch_content(url)

            return {
                "url": url,
                "title": title,
                "snippet": snippet,
                "content": content or snippet,  # Fallback to snippet
                "source": "web",
                "fetched_at": datetime.now().isoformat(),
                "domain": self._extract_domain(url)
            }

        except Exception as e:
            print(f"Error processing result: {e}")
            return None

    async def _fetch_content(self, url: str, timeout: int = 5) -> Optional[str]:
        """Fetch and extract main content from URL"""
        try:
            async with httpx.AsyncClient(timeout=timeout) as client:
                response = await client.get(url)

                if response.status_code == 200:
                    # Use trafilatura for content extraction
                    extracted = trafilatura.extract(response.text)

                    if extracted:
                        # Limit content length
                        return extracted[:2000]

                    # Fallback to BeautifulSoup
                    soup = BeautifulSoup(response.text, 'html.parser')

                    # Remove script and style elements
                    for script in soup(["script", "style"]):
                        script.decompose()

                    text = soup.get_text()
                    lines = (line.strip() for line in text.splitlines())
                    chunks = (phrase.strip() for line in lines for phrase in line.split("  "))
                    text = ' '.join(chunk for chunk in chunks if chunk)

                    return text[:2000]

        except Exception as e:
            print(f"Error fetching content from {url}: {e}")

        return None

    def _extract_domain(self, url: str) -> str:
        """Extract domain from URL"""
        from urllib.parse import urlparse
        return urlparse(url).netloc

    async def search_competitor_info(self, competitor_name: str) -> List[Dict]:
        """Specialized search for competitor information"""
        queries = [
            f"{competitor_name} features pricing",
            f"{competitor_name} reviews users",
            f"{competitor_name} funding valuation"
        ]

        all_results = []
        for query in queries:
            results = await self.search(query, max_results=2)
            all_results.extend(results)

        return all_results