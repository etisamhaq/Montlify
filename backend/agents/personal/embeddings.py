"""Hosted text embeddings for My Files (#25), optional.

With a key for one of the providers below, chunks get a vector and search
combines meaning (cosine similarity) with keywords. Without one, search is
keyword-only (BM25), which still works well for names, terms and quotes.

``EMBEDDINGS_PROVIDER``: ``auto`` (default: first provider with a key),
``gemini``, ``openai``, ``jina`` or ``none``. Vectors are cut to
``EMBEDDINGS_DIMENSIONS`` (768) and stored unit-length, so cosine similarity
is a dot product.
"""

from __future__ import annotations

import array
import logging
import math
import os
from dataclasses import dataclass
from typing import List, Optional, Sequence

import httpx
from django.conf import settings

logger = logging.getLogger(__name__)

BATCH = 64
TIMEOUT = 30.0


class EmbeddingError(RuntimeError):
    pass


@dataclass(frozen=True)
class Provider:
    name: str
    model: str
    key_env: str

    @property
    def key(self) -> str:
        return getattr(settings, self.key_env, '') or os.getenv(self.key_env, '')

    @property
    def model_id(self) -> str:
        return f'{self.name}:{self.model}:{dimensions()}'


PROVIDERS = {
    'gemini': Provider('gemini', 'gemini-embedding-001', 'GEMINI_API_KEY'),
    'openai': Provider('openai', 'text-embedding-3-small', 'OPENAI_API_KEY'),
    'jina': Provider('jina', 'jina-embeddings-v3', 'JINA_API_KEY'),
}


def dimensions() -> int:
    return int(getattr(settings, 'EMBEDDINGS_DIMENSIONS', 768))


def active_provider() -> Optional[Provider]:
    choice = (getattr(settings, 'EMBEDDINGS_PROVIDER', 'auto') or 'auto').lower()
    if choice == 'none':
        return None
    if choice in PROVIDERS:
        provider = PROVIDERS[choice]
        return provider if provider.key else None
    for provider in PROVIDERS.values():
        if provider.key:
            return provider
    return None


def _normalize(vec: Sequence[float]) -> List[float]:
    vec = list(vec)[:dimensions()]
    norm = math.sqrt(sum(v * v for v in vec)) or 1.0
    return [v / norm for v in vec]


def to_bytes(vec: Sequence[float]) -> bytes:
    return array.array('f', vec).tobytes()


def from_bytes(raw) -> List[float]:
    out = array.array('f')
    out.frombytes(bytes(raw))
    return out.tolist()


def _post(url: str, *, json: dict, headers: dict) -> dict:
    try:
        res = httpx.post(url, json=json, headers=headers, timeout=TIMEOUT)
    except httpx.HTTPError as exc:
        raise EmbeddingError(f'embedding request failed: {exc.__class__.__name__}') from exc
    if res.status_code >= 400:
        raise EmbeddingError(f'embedding provider answered HTTP {res.status_code}: {res.text[:200]}')
    return res.json()


def _embed_batch(provider: Provider, texts: List[str], *, query: bool) -> List[List[float]]:
    dims = dimensions()
    if provider.name == 'gemini':
        task = 'RETRIEVAL_QUERY' if query else 'RETRIEVAL_DOCUMENT'
        data = _post(
            f'https://generativelanguage.googleapis.com/v1beta/models/{provider.model}:batchEmbedContents',
            headers={'x-goog-api-key': provider.key},
            json={'requests': [
                {'model': f'models/{provider.model}', 'content': {'parts': [{'text': t}]},
                 'taskType': task, 'outputDimensionality': dims}
                for t in texts
            ]},
        )
        return [e['values'] for e in data['embeddings']]
    if provider.name == 'openai':
        data = _post(
            'https://api.openai.com/v1/embeddings',
            headers={'Authorization': f'Bearer {provider.key}'},
            json={'model': provider.model, 'input': texts, 'dimensions': dims},
        )
        return [d['embedding'] for d in sorted(data['data'], key=lambda d: d['index'])]
    if provider.name == 'jina':
        data = _post(
            'https://api.jina.ai/v1/embeddings',
            headers={'Authorization': f'Bearer {provider.key}'},
            json={'model': provider.model, 'input': texts, 'dimensions': dims,
                  'task': 'retrieval.query' if query else 'retrieval.passage'},
        )
        return [d['embedding'] for d in sorted(data['data'], key=lambda d: d['index'])]
    raise EmbeddingError(f'unknown provider {provider.name}')


def embed(texts: List[str], *, query: bool = False, provider: Optional[Provider] = None) -> List[List[float]]:
    """Unit-length vectors for ``texts``. Raises ``EmbeddingError``."""
    provider = provider or active_provider()
    if provider is None:
        raise EmbeddingError('no embedding provider configured')
    out: List[List[float]] = []
    for start in range(0, len(texts), BATCH):
        batch = [t[:8000] for t in texts[start:start + BATCH]]
        vectors = _embed_batch(provider, batch, query=query)
        if len(vectors) != len(batch):
            raise EmbeddingError('embedding provider returned the wrong number of vectors')
        out.extend(_normalize(v) for v in vectors)
    return out
