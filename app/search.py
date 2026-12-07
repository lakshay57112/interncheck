"""Web search: DuckDuckGo (ddgs, free, no key) first, Tavily as the backup. Results are cached for a day."""
from __future__ import annotations

import asyncio
import logging
import time
from dataclasses import dataclass, field
from typing import Optional

from .config import get_settings
from .storage import cache_get, cache_key, cache_set

log = logging.getLogger("interncheck.search")

# DuckDuckGo often blocks cloud servers. After a failure we skip it for a while instead of
# making every check wait for the same timeout.
DDGS_COOLDOWN_SECONDS = 600
_ddgs_down_until = 0.0

REVIEW_SITES = ["reddit.com", "quora.com", "ambitionbox.com", "glassdoor.co.in", "glassdoor.com", "linkedin.com"]


def _ddgs_search(query: str, max_results: int) -> list[dict]:
    from ddgs import DDGS

    rows = DDGS(timeout=6).text(query, region="in-en", safesearch="moderate", max_results=max_results)
    return [{"title": r.get("title", ""), "url": r.get("href", ""), "snippet": r.get("body", ""), "engine": "ddgs"}
            for r in rows or []]


def _tavily_search(query: str, include_domains: Optional[list[str]], max_results: int) -> list[dict]:
    from tavily import TavilyClient

    resp = TavilyClient(api_key=get_settings().tavily_api_key).search(
        query, max_results=max_results, include_domains=include_domains or None, search_depth="basic"
    )
    return [{"title": r.get("title", ""), "url": r.get("url", ""), "snippet": r.get("content", ""), "engine": "tavily"}
            for r in resp.get("results", [])]


@dataclass
class SearchResponse:
    ok: bool  # False when every engine failed, so "no results" really means "unknown"
    results: list[dict] = field(default_factory=list)


async def web_search(query: str, include_domains: Optional[list[str]] = None, max_results: int = 8) -> SearchResponse:
    """Search the web. Each result is {title, url, snippet, engine}."""
    settings = get_settings()
    if settings.offline:
        return SearchResponse(ok=False)
    key = cache_key("search", query, include_domains, max_results)
    cached = await cache_get(key)
    if cached is not None:
        return SearchResponse(ok=True, results=cached)

    results: list[dict] = []
    ok = False
    ddg_query = query
    if include_domains:
        ddg_query += " (" + " OR ".join(f"site:{d}" for d in include_domains) + ")"
    global _ddgs_down_until
    if time.time() >= _ddgs_down_until:
        try:
            results = await asyncio.wait_for(asyncio.to_thread(_ddgs_search, ddg_query, max_results), timeout=10)
            ok = True
        except Exception as exc:
            _ddgs_down_until = time.time() + DDGS_COOLDOWN_SECONDS
            log.warning("ddgs failed for %r (%s); skipping it for %ss", query, str(exc)[:120] or type(exc).__name__,
                        DDGS_COOLDOWN_SECONDS)
    if include_domains:
        results = [r for r in results if any(d in r["url"] for d in include_domains)]

    if not results and settings.tavily_api_key:
        try:
            results = await asyncio.wait_for(
                asyncio.to_thread(_tavily_search, query, include_domains, max_results), timeout=20
            )
            ok = True
        except Exception as exc:
            log.info("Tavily failed for %r: %s", query, str(exc)[:150])

    if ok:
        await cache_set(key, results, ttl=86400 if results else 3600)
    return SearchResponse(ok=ok, results=results)
