"""
Extensible tool registry for the agent workflow engine.

Register tools with @register_tool, then dispatch via execute_tool(action, payload).
"""
import logging
from typing import Any, Callable, Dict, Optional

logger = logging.getLogger(__name__)

_TOOL_REGISTRY: Dict[str, Dict[str, Any]] = {}


def register_tool(
    action: str,
    description: str = '',
    input_schema: Optional[Dict] = None,
    output_schema: Optional[Dict] = None,
):
    """Decorator to register a tool handler function."""
    def decorator(func: Callable[[Dict[str, Any]], Dict[str, Any]]):
        _TOOL_REGISTRY[action] = {
            'handler': func,
            'description': description,
            'input_schema': input_schema or {},
            'output_schema': output_schema or {},
        }
        return func
    return decorator


def execute_tool(action: str, payload: Dict[str, Any]) -> Dict[str, Any]:
    """Look up and execute a registered tool by action name."""
    entry = _TOOL_REGISTRY.get(action)
    if entry is None:
        raise ValueError(f'Unsupported tool action: {action}. Available: {list(_TOOL_REGISTRY.keys())}')
    return entry['handler'](payload)


def list_tools() -> list:
    """Return metadata for all registered tools (for builder UI)."""
    return [
        {
            'action': action,
            'description': entry['description'],
            'input_schema': entry['input_schema'],
            'output_schema': entry['output_schema'],
        }
        for action, entry in _TOOL_REGISTRY.items()
    ]


# ── Built-in tools ────────────────────────────────────────────

@register_tool(
    action='content_repurposer_process',
    description='Process a YouTube video or audio file and extract transcript + insights.',
    input_schema={'url': 'string'},
    output_schema={'transcript': 'string', 'insights': 'object'},
)
def _tool_content_repurposer_process(payload: Dict[str, Any]) -> Dict[str, Any]:
    from tools.content_repurposer_service import ContentRepurposerService
    service = ContentRepurposerService()
    result = service.process(youtube_url=payload.get('url', ''), audio_file=None)
    if not result.get('success'):
        raise ValueError(result.get('error', 'Content processing failed'))
    return result


@register_tool(
    action='content_repurposer_generate',
    description='Generate multi-platform content from a transcript.',
    input_schema={'transcript': 'string', 'platforms': 'array'},
    output_schema={'posts': 'object'},
)
def _tool_content_repurposer_generate(payload: Dict[str, Any]) -> Dict[str, Any]:
    from tools.content_repurposer_service import ContentRepurposerService
    service = ContentRepurposerService()
    result = service.generate(
        transcript=payload.get('transcript', ''),
        insights=payload.get('insights', {}),
        source_title=payload.get('source_title', ''),
        platforms=payload.get('platforms', ['linkedin', 'twitter', 'newsletter']),
    )
    if not result.get('success'):
        raise ValueError(result.get('error', 'Content generation failed'))
    return result


@register_tool(
    action='draft_followup_email',
    description='Draft a professional follow-up email using AI.',
    input_schema={'recipient': 'string', 'context': 'string'},
    output_schema={'email_draft': 'string'},
)
def _tool_draft_followup_email(payload: Dict[str, Any]) -> Dict[str, Any]:
    from tools.ai_service import AIService
    ai = AIService()
    text = ai.generate_email(
        email_type='follow-up',
        recipient=payload.get('recipient', 'Customer'),
        subject_context=payload.get('context', ''),
        tone='professional',
    )
    return {'email_draft': text}


@register_tool(
    action='http_request',
    description='Make an HTTP request to an external URL.',
    input_schema={'url': 'string', 'method': 'string', 'headers': 'object', 'body': 'object'},
    output_schema={'status_code': 'integer', 'body': 'object'},
)
def _tool_http_request(payload: Dict[str, Any]) -> Dict[str, Any]:
    import requests
    method = payload.get('method', 'GET').upper()
    url = payload.get('url', '')
    if not url:
        raise ValueError('url is required for http_request tool')
    headers = payload.get('headers', {})
    body = payload.get('body')
    timeout = int(payload.get('timeout', 30))

    resp = requests.request(method, url, headers=headers, json=body, timeout=timeout)
    try:
        resp_body = resp.json()
    except Exception:
        resp_body = resp.text[:2000]
    return {'status_code': resp.status_code, 'body': resp_body}


@register_tool(
    action='ai_summarize',
    description='Summarize text using AI.',
    input_schema={'text': 'string', 'max_length': 'integer'},
    output_schema={'summary': 'string'},
)
def _tool_ai_summarize(payload: Dict[str, Any]) -> Dict[str, Any]:
    from tools.ai_service import AIService
    ai = AIService()
    text = payload.get('text', '')
    max_tokens = int(payload.get('max_length', 500))
    result = ai._generate_completion(
        messages=[
            {"role": "system", "content": "Summarize the following text concisely."},
            {"role": "user", "content": text},
        ],
        max_tokens=max_tokens,
        use_cache=False,
    )
    return {'summary': result}
