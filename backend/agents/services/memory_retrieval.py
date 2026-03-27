import json
import math
import re
from collections import Counter
from typing import Any, Dict, List

from django.conf import settings

from agents.models import AgentMemory

TOKEN_RE = re.compile(r"[a-z0-9_]{2,}", re.IGNORECASE)


def _textify_payload(payload: Any) -> str:
    if payload is None:
        return ''
    if isinstance(payload, str):
        return payload
    if isinstance(payload, (int, float, bool)):
        return str(payload)
    try:
        return json.dumps(payload, ensure_ascii=False)
    except Exception:
        return str(payload)


def _tokenize(text: str) -> List[str]:
    return [t.lower() for t in TOKEN_RE.findall(text or '')]


def _hash_vector(tokens: List[str], dimensions: int) -> List[float]:
    if dimensions <= 0:
        dimensions = 128
    vec = [0.0] * dimensions
    counts = Counter(tokens)
    for token, count in counts.items():
        slot = hash(token) % dimensions
        vec[slot] += float(count)
    norm = math.sqrt(sum(x * x for x in vec)) or 1.0
    return [x / norm for x in vec]


def _cosine_similarity(a: List[float], b: List[float]) -> float:
    if not a or not b:
        return 0.0
    n = min(len(a), len(b))
    return sum(a[i] * b[i] for i in range(n))


def _memory_text(memory: AgentMemory) -> str:
    return f"{memory.memory_type} {memory.key} {_textify_payload(memory.value_json)}"


def retrieve_ranked_memories(
    *,
    user_id,
    input_payload: Dict[str, Any],
    limit: int = 8,
    include_workspace_memory: bool = False,
    workspace_id=None,
    semantic_weight: float = 0.8,
    lexical_weight: float = 0.2,
) -> List[Dict[str, Any]]:
    limit = max(1, min(int(limit or 8), 50))
    dimensions = int(getattr(settings, 'AGENT_MEMORY_VECTOR_DIMENSIONS', 128))

    user_memories = AgentMemory.objects.filter(
        created_by_id=user_id,
        is_active=True,
        owner_type='user',
        owner_id=user_id,
    )
    workspace_memories = AgentMemory.objects.none()
    if include_workspace_memory and workspace_id:
        workspace_memories = AgentMemory.objects.filter(
            is_active=True,
            owner_type='workspace',
            owner_id=workspace_id,
        )

    candidate_memories = list((user_memories | workspace_memories).order_by('-updated_at')[:300])
    if not candidate_memories:
        return []

    query_text = ' '.join([
        _textify_payload(input_payload.get('prompt')),
        _textify_payload(input_payload.get('context')),
        _textify_payload(input_payload.get('query')),
        _textify_payload(input_payload.get('url')),
        _textify_payload(input_payload),
    ]).strip()

    query_tokens = _tokenize(query_text)
    if not query_tokens:
        ranked = candidate_memories[:limit]
        return [
            {
                'memory_type': m.memory_type,
                'key': m.key,
                'value_json': m.value_json,
                'score': 0.0,
            }
            for m in ranked
        ]

    query_vec = _hash_vector(query_tokens, dimensions)
    query_set = set(query_tokens)

    scored = []
    for memory in candidate_memories:
        text = _memory_text(memory)
        tokens = _tokenize(text)
        vec = _hash_vector(tokens, dimensions)
        cosine = _cosine_similarity(query_vec, vec)
        overlap = len(query_set.intersection(tokens)) / max(len(query_set), 1)
        sem = max(0.0, float(semantic_weight))
        lex = max(0.0, float(lexical_weight))
        denom = sem + lex
        if denom <= 0:
            sem, lex, denom = 0.8, 0.2, 1.0
        score = ((sem * cosine) + (lex * overlap)) / denom
        scored.append((score, memory))

    scored.sort(key=lambda row: row[0], reverse=True)
    top = scored[:limit]

    return [
        {
            'memory_type': memory.memory_type,
            'key': memory.key,
            'value_json': memory.value_json,
            'score': round(float(score), 6),
        }
        for score, memory in top
    ]
