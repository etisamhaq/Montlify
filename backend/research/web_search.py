"""
Pluggable web search used by the agent tools and the research service.

Providers (tried in order, only those with an API key configured):

- **Tavily**  — ``TAVILY_API_KEY``  (built for LLM agents; returns a relevant
  content extract per result, so it needs no page scraping)
- **Brave**   — ``BRAVE_SEARCH_API_KEY``
- **Serper**  — ``SERPER_API_KEY`` (Google results)
- **Wikipedia** — always available, no key; used as the last resort so search
  still works on a fresh deployment, but it only covers encyclopedia articles.

``WEB_SEARCH_PROVIDER`` pins one provider (``tavily`` / ``brave`` / ``serper`` /
``wikipedia``); the default ``auto`` uses the first configured one. If the
chosen provider errors, the next configured one is tried, then Wikipedia.

Results are cached (Django cache) for ``WEB_SEARCH_CACHE_TTL`` seconds so
repeated queries don't burn paid search credits.
"""

from __future__ import annotations

import hashlib
import html
import logging
import re
from dataclasses import asdict, dataclass
from typing import Callable, Dict, List, Optional

import requests
from django.conf import settings

logger = logging.getLogger(__name__)

_TAG_RE = re.compile(r'<[^>]+>')
_USER_AGENT = 'MontlifyBot/1.0 (python-requests)'


class WebSearchError(Exception):
    """Raised when every search provider failed."""


@dataclass
class SearchResult:
    title: str
    url: str
    snippet: str
    provider: str

    def to_dict(self) -> Dict[str, str]:
        return asdict(self)


def _clean(text: Optional[str]) -> str:
    """Strip HTML tags/entities that Brave & Wikipedia put in snippets."""
    return html.unescape(_TAG_RE.sub('', text or '')).strip()


def _timeout() -> float:
    return float(getattr(settings, 'WEB_SEARCH_TIMEOUT', 10))


# ─── Providers ────────────────────────────────────────────────────────────


def _search_tavily(query: str, max_results: int) -> List[SearchResult]:
    resp = requests.post(
        'https://api.tavily.com/search',
        headers={'Authorization': f'Bearer {settings.TAVILY_API_KEY}'},
        json={
            'query': query,
            'max_results': max_results,
            'search_depth': 'basic',
            'include_answer': False,
        },
        timeout=_timeout(),
    )
    resp.raise_for_status()
    return [
        SearchResult(
            title=_clean(r.get('title')),
            url=r.get('url') or '',
            snippet=_clean(r.get('content')),
            provider='tavily',
        )
        for r in (resp.json().get('results') or [])
    ]


def _search_brave(query: str, max_results: int) -> List[SearchResult]:
    resp = requests.get(
        'https://api.search.brave.com/res/v1/web/search',
        headers={
            'X-Subscription-Token': settings.BRAVE_SEARCH_API_KEY,
            'Accept': 'application/json',
        },
        params={'q': query, 'count': max_results},
        timeout=_timeout(),
    )
    resp.raise_for_status()
    web = resp.json().get('web') or {}
    return [
        SearchResult(
            title=_clean(r.get('title')),
            url=r.get('url') or '',
            snippet=_clean(r.get('description')),
            provider='brave',
        )
        for r in (web.get('results') or [])
    ]


def _search_serper(query: str, max_results: int) -> List[SearchResult]:
    resp = requests.post(
        'https://google.serper.dev/search',
        headers={'X-API-KEY': settings.SERPER_API_KEY, 'Content-Type': 'application/json'},
        json={'q': query, 'num': max_results},
        timeout=_timeout(),
    )
    resp.raise_for_status()
    return [
        SearchResult(
            title=_clean(r.get('title')),
            url=r.get('link') or '',
            snippet=_clean(r.get('snippet')),
            provider='serper',
        )
        for r in (resp.json().get('organic') or [])
    ]


def _search_wikipedia(query: str, max_results: int) -> List[SearchResult]:
    resp = requests.get(
        'https://en.wikipedia.org/w/api.php',
        headers={'User-Agent': _USER_AGENT},
        params={
            'action': 'query', 'list': 'search', 'srsearch': query,
            'srlimit': max_results, 'format': 'json',
        },
        timeout=_timeout(),
    )
    resp.raise_for_status()
    hits = (resp.json().get('query') or {}).get('search') or []
    return [
        SearchResult(
            title=h.get('title') or '',
            url='https://en.wikipedia.org/wiki/' + (h.get('title') or '').replace(' ', '_'),
            snippet=_clean(h.get('snippet')),
            provider='wikipedia',
        )
        for h in hits
    ]


# name -> (settings attribute holding the key or None, search function)
_PROVIDERS: Dict[str, tuple[Optional[str], Callable[[str, int], List[SearchResult]]]] = {
    'tavily': ('TAVILY_API_KEY', _search_tavily),
    'brave': ('BRAVE_SEARCH_API_KEY', _search_brave),
    'serper': ('SERPER_API_KEY', _search_serper),
    'wikipedia': (None, _search_wikipedia),
}


def _is_configured(name: str) -> bool:
    key_attr = _PROVIDERS[name][0]
    return key_attr is None or bool(getattr(settings, key_attr, ''))


def provider_chain() -> List[str]:
    """Ordered list of providers to try for a search."""
    preferred = (getattr(settings, 'WEB_SEARCH_PROVIDER', 'auto') or 'auto').lower()
    order = ['tavily', 'brave', 'serper', 'wikipedia']
    if preferred in _PROVIDERS:
        order.remove(preferred)
        order.insert(0, preferred)
    chain = [p for p in order if _is_configured(p)]
    if 'wikipedia' not in chain:
        chain.append('wikipedia')
    return chain


def has_full_web_search() -> bool:
    """True when a real web search provider (not just Wikipedia) is configured."""
    return any(p != 'wikipedia' for p in provider_chain())


# ─── Public API ───────────────────────────────────────────────────────────


def _cache_key(query: str, max_results: int, chain: List[str]) -> str:
    raw = f'{query.strip().lower()}|{max_results}|{",".join(chain)}'
    return 'websearch:' + hashlib.sha256(raw.encode('utf-8')).hexdigest()


_warned_wikipedia_only = False


def _warn_if_wikipedia_only(chain: List[str]) -> None:
    """Log once per process when no real search provider is configured."""
    global _warned_wikipedia_only
    if _warned_wikipedia_only or chain != ['wikipedia']:
        return
    _warned_wikipedia_only = True
    logger.warning(
        'Web search is using Wikipedia only because no search API key is set. '
        'Agents will give much weaker answers. Set TAVILY_API_KEY (free tier at '
        'https://app.tavily.com) or BRAVE_SEARCH_API_KEY / SERPER_API_KEY.'
    )


def search(query: str, max_results: int = 5) -> List[SearchResult]:
    """Search the web and return up to ``max_results`` de-duplicated results.

    Raises :class:`WebSearchError` only if every provider (including the
    Wikipedia fallback) failed. An empty list means "searched, found nothing".
    """
    query = (query or '').strip()
    if not query:
        return []
    max_results = max(1, min(int(max_results or 5), 10))
    chain = provider_chain()
    _warn_if_wikipedia_only(chain)

    key = _cache_key(query, max_results, chain)
    try:
        from django.core.cache import cache
        cached = cache.get(key)
        if cached is not None:
            return [SearchResult(**r) for r in cached]
    except Exception:  # cache backend down — just search
        cache = None

    errors: List[str] = []
    for name in chain:
        try:
            raw = _PROVIDERS[name][1](query, max_results)
        except Exception as exc:  # noqa: BLE001 — try the next provider
            logger.warning('Web search provider %s failed: %s', name, exc)
            errors.append(f'{name}: {exc}')
            continue

        seen = set()
        results: List[SearchResult] = []
        for r in raw:
            if not r.url.startswith(('http://', 'https://')) or r.url in seen:
                continue
            seen.add(r.url)
            results.append(r)
            if len(results) >= max_results:
                break

        if cache is not None:
            try:
                cache.set(key, [r.to_dict() for r in results],
                          int(getattr(settings, 'WEB_SEARCH_CACHE_TTL', 3600)))
            except Exception:
                pass
        return results

    raise WebSearchError('All web search providers failed: ' + '; '.join(errors))
