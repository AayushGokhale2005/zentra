"""Related-article search for lesson plans (no extra API keys)."""

from __future__ import annotations

from typing import Any
from urllib.parse import quote_plus

import httpx


def search_related_articles(query: str, *, limit: int = 5) -> list[dict[str, str]]:
    """Return related reading links for a learning topic.

    Uses DuckDuckGo Instant Answer + Wikipedia OpenSearch as fallbacks.
    """
    q = " ".join(query.split()).strip()
    if not q:
        return []

    results: list[dict[str, str]] = []
    seen: set[str] = set()

    def add(title: str, url: str, snippet: str = "", source: str = "") -> None:
        url = url.strip()
        if not url or url in seen or not url.startswith("http"):
            return
        seen.add(url)
        results.append(
            {
                "title": title.strip() or url,
                "url": url,
                "snippet": snippet.strip()[:280],
                "source": source,
            }
        )

    try:
        with httpx.Client(timeout=12.0, follow_redirects=True) as client:
            ddg = client.get(
                "https://api.duckduckgo.com/",
                params={"q": q, "format": "json", "no_html": "1", "skip_disambig": "1"},
            )
            if ddg.status_code == 200:
                data = ddg.json()
                if data.get("AbstractURL") and data.get("Heading"):
                    add(
                        str(data.get("Heading")),
                        str(data.get("AbstractURL")),
                        str(data.get("AbstractText") or ""),
                        "DuckDuckGo",
                    )
                for topic in data.get("RelatedTopics") or []:
                    if len(results) >= limit:
                        break
                    if isinstance(topic, dict) and topic.get("FirstURL"):
                        add(
                            str(topic.get("Text") or topic.get("FirstURL")),
                            str(topic.get("FirstURL")),
                            "",
                            "DuckDuckGo",
                        )
                    elif isinstance(topic, dict):
                        for nested in topic.get("Topics") or []:
                            if len(results) >= limit:
                                break
                            if isinstance(nested, dict) and nested.get("FirstURL"):
                                add(
                                    str(nested.get("Text") or nested.get("FirstURL")),
                                    str(nested.get("FirstURL")),
                                    "",
                                    "DuckDuckGo",
                                )

            if len(results) < limit:
                wiki = client.get(
                    "https://en.wikipedia.org/w/api.php",
                    params={
                        "action": "opensearch",
                        "search": q,
                        "limit": limit,
                        "namespace": 0,
                        "format": "json",
                    },
                    headers={"User-Agent": "Zentra/0.1 (interview prep)"},
                )
                if wiki.status_code == 200:
                    payload: list[Any] = wiki.json()
                    titles = payload[1] if len(payload) > 1 else []
                    snippets = payload[2] if len(payload) > 2 else []
                    urls = payload[3] if len(payload) > 3 else []
                    for i, url in enumerate(urls):
                        if len(results) >= limit:
                            break
                        add(
                            str(titles[i]) if i < len(titles) else str(url),
                            str(url),
                            str(snippets[i]) if i < len(snippets) else "",
                            "Wikipedia",
                        )
    except Exception:
        return results[:limit]

    if not results:
        # Last-resort deep links even if APIs fail.
        add(
            f"Search: {q}",
            f"https://duckduckgo.com/?q={quote_plus(q + ' interview prep')}",
            "Open a web search for more reading.",
            "DuckDuckGo",
        )
        add(
            f"Wikipedia: {q}",
            f"https://en.wikipedia.org/wiki/Special:Search?search={quote_plus(q)}",
            "Search Wikipedia for background reading.",
            "Wikipedia",
        )

    return results[:limit]
