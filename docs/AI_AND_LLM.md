# AI & LLM Layer

How Montlify talks to language models, search providers and its own tools.

## Two LLM layers

| | `AIService` (`tools/ai_service.py`) | `LLMRouter` (`agents/llm.py`) |
|---|---|---|
| Used by | Tool endpoints, agent tool handlers, research, workflows | The agent loop (planner) and history summaries |
| Providers | Groq only | Groq, then OpenRouter (free models), OpenAI, Anthropic, Ollama (fallback chain) |
| Model setting | `GROQ_MODEL` | `AGENTS_PLANNER_MODEL` (+ `OPENAI_MODEL`, ...) |
| Streaming | No | Yes (Groq native; others replay a full answer) |
| Tool calling | No | Yes (OpenAI-style `tools` / `tool_calls`) |
| Cost tracking | No | Yes (`estimate_cost_usd`) |
| Caching | Optional Redis cache (24 h) | No |

> **Production gotcha:** `GROQ_MODEL` and `AGENTS_PLANNER_MODEL` are read from
> the environment. Changing the default in code is not enough — update the
> Render environment variables too.

## Groq key pool

`tools/api_key_manager.py`:

- Loads `GROQ_API_KEY` and `GROQ_API_KEY_1` … `GROQ_API_KEY_10`.
- Round-robin selection; keys marked rate-limited are skipped until their
  window passes (tracked in Redis, in-memory fallback).
- A circuit breaker per key (5 failures → open for 60 s).
- `execute_with_retry(func)` retries up to 3 times across keys.

Add keys to raise the effective daily token limit of the free Groq tier.

## Provider fallback (agents)

```
AGENTS_DEFAULT_PROVIDER=groq
AGENTS_FALLBACK_PROVIDERS=openrouter,openai,anthropic,ollama
OPENROUTER_API_KEY=sk-or-...   # free models; see docs/CONFIGURATION.md
```

`LLMRouter` builds the chain `[default, *fallbacks]`, drops providers without
credentials, and tries them in order. When another provider follows Groq in
the chain, Groq fails fast on a rate limit (the SDK's own retry-and-wait is
turned off for that call) so the router switches within seconds.

OpenRouter is the recommended fallback: its default models are free and
support tool calling, and `OPENROUTER_FALLBACK_MODELS` is sent as OpenRouter's
`models` list, so OpenRouter moves on when a free model is busy. Free models
are shared and rate-limited per account, so treat it as a backup, not the
main provider. Known limitations:

- A stream that has already sent tokens can't switch provider mid-answer.
- The Anthropic adapter doesn't convert assistant `tool_calls` into
  `tool_use` blocks yet, so falling back to Anthropic after a tool step fails.
- Tool handlers use `AIService` (Groq), so a Groq outage still breaks tools.

## Agent tools

Defined in `agents/tool_bindings.py` with `@register_tool`. Current tools:

| Category | Tools |
|---|---|
| Writing | `paraphrase_text`, `check_grammar`, `improve_writing`, `summarize_text`, `translate_text`, `analyze_tone`, `generate_outline`, `generate_titles`, `generate_blog_post`*, `generate_youtube_script`*, `generate_cover_letter` |
| Education | `generate_essay`*, `generate_quiz`*, `generate_flashcards`, `generate_citation` |
| SEO | `generate_meta_description`, `extract_keywords`, `generate_ad_copy`* |
| Research | `web_search`, `research_topic`* |
| Utility | `find_tool` (deep-links to the right Montlify tool) |

\* premium (Pro or `bypass_plan_limits`). Run `registry.names()` for the
authoritative list.

### Adding an agent tool

```python
@register_tool(
    name='my_tool',
    description='When the model should use this tool, in one or two sentences.',
    parameters={'type': 'object',
                'properties': {'text': {'type': 'string'}},
                'required': ['text']},
    category='writing',
    is_premium=False,
    timeout_s=60,
)
def my_tool(text: str) -> str:
    return _ai().some_method(text=text)
```

It is picked up by the registry, the MCP server and the tool catalogue
automatically. Keep descriptions precise — they are how the model chooses.

## Prompt policy

The runner adds a fixed **tool-use policy** to every agent: answer directly
when possible, use the fewest tools (usually 0–1), don't chain tools to polish
another tool's output, stop as soon as the answer is ready. Combined with
`AGENTS_MAX_STEPS`, this bounds cost and latency.

## Conversation history

See [Concepts → Conversation history budget](CONCEPTS.md#conversation-history-budget).
Summary calls are recorded as an `AgentRunStep` with
`payload.purpose = "history_summary"` and count toward the run's tokens and cost.

| Setting | Default |
|---|---|
| `AGENTS_HISTORY_MAX_MESSAGES` | 20 |
| `AGENTS_HISTORY_SUMMARY_BATCH` | 10 |
| `AGENTS_HISTORY_MAX_CHARS` | 24000 |
| `AGENTS_HISTORY_TOOL_RESULT_CHARS` | 1500 |

## Web search

`research/web_search.py → search(query, max_results)` returns
`SearchResult(title, url, snippet, provider)`.

| Provider | Env var | Notes |
|---|---|---|
| Tavily | `TAVILY_API_KEY` | Built for agents; returns a relevant content extract |
| Brave | `BRAVE_SEARCH_API_KEY` | Independent web index |
| Serper | `SERPER_API_KEY` | Google results |
| Wikipedia | — | Always available last resort |

`WEB_SEARCH_PROVIDER=auto` picks the first configured; a failing provider falls
through to the next. Results are de-duplicated and cached
(`WEB_SEARCH_CACHE_TTL`, 1 h).

`research_topic` depth → (results, pages opened): quick (4, 0),
standard (6, 3), deep (8, 5). Pages are fetched in parallel with
`WebScrapingService.extract_text`, then the model writes a JSON brief citing
sources as `[n]`.

## Moderation

`agents/services/moderation.py`: regex block-list (+ OpenAI moderation when
`OPENAI_API_KEY` is set). Blocked runs are stored with status
`moderation_blocked`. Prompt-injection-looking input adds a guard system message.

## Costs and limits

- Each `AgentRun` stores prompt/completion tokens and estimated USD cost.
- The Groq free tier is roughly 100k tokens/day per key; agent turns use more
  than single tool calls (planner + tool + summary).
- Daily agent quotas and the `AGENTS_MAX_STEPS` budget are the main cost guards.

## Testing without real providers

`agents/tests/conftest.py` provides a scriptable `FakeRouter`; web search tests
mock `requests`. No test calls a real LLM or search API.
