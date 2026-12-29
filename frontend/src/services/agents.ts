/**
 * Agents (chat-runtime) service — typed API client + SSE streaming helpers.
 *
 * The chat-runtime backend lives at `/api/agents/chat/` and exposes:
 *
 * - GET    /api/agents/chat/conversations/                 — list conversations
 * - POST   /api/agents/chat/conversations/                 — create conversation (rare; usually auto-created)
 * - GET    /api/agents/chat/conversations/{id}/            — detail with messages
 * - PATCH  /api/agents/chat/conversations/{id}/            — rename / archive
 * - DELETE /api/agents/chat/conversations/{id}/            — delete
 * - GET    /api/agents/chat/conversations/{id}/runs/       — runs for a convo
 * - GET    /api/agents/chat/runs/                          — all runs
 * - GET    /api/agents/chat/tools/                         — function-calling catalogue
 * - GET    /api/agents/chat/workflows/                     — list workflows
 * - POST   /api/agents/chat/workflows/{slug}/run/          — run workflow (SSE)
 * - GET    /api/agents/chat/workflow-runs/                 — workflow run history
 * - POST   /api/agents/chat/ratings/                       — feedback
 * - POST   /api/agents/chat/stream/                        — chat stream (SSE)
 */

import { apiClient } from './api';

import { API_URL, session } from './session';

// SSE streams can optionally bypass the same-site proxy and call the API host
// directly (they authenticate with the in-memory access token, not cookies).
const STREAM_API_URL = process.env.REACT_APP_STREAM_API_URL || API_URL;

/* ─── Domain types ─────────────────────────────────────────────────────── */

export type AgentRole = 'system' | 'user' | 'assistant' | 'tool';

export interface AgentSource {
  title: string;
  url: string;
}

export interface AgentMessage {
  id: string;
  role: AgentRole;
  content: string;
  /** Derived in the client from search tool results for this answer. */
  sources?: AgentSource[];
  tool_call_id?: string | null;
  tool_name?: string | null;
  tool_calls?: any[];
  prompt_tokens?: number;
  completion_tokens?: number;
  cost_usd?: string;
  provider?: string;
  model?: string;
  is_error?: boolean;
  created_at: string;
}

/** A user-defined (or public starter) chat agent: persona + toolset. */
export interface Agent {
  id: string;
  name: string;
  description: string;
  system_prompt: string;
  allowed_tools: string[];
  suggested_prompts: string[];
  temperature: number;
  icon: string;
  is_public: boolean;
  is_owner: boolean;
  created_at: string;
  updated_at: string;
}

export interface AgentWriteInput {
  name: string;
  description?: string;
  system_prompt?: string;
  allowed_tools?: string[];
  suggested_prompts?: string[];
  temperature?: number;
  icon?: string;
}

export interface AgentUsage {
  daily_run_limit: number;
  daily_run_used: number;
  daily_run_remaining: number;
  agents_used: number;
  agents_limit: number;
  is_pro: boolean;
  /** Monthly AI budget in USD (agents + tools); null means unlimited. */
  monthly_budget_usd: string | null;
  monthly_spend_usd: string;
  monthly_budget_remaining_usd: string | null;
  budget_exceeded: boolean;
}

export interface AgentConversation {
  id: string;
  title: string;
  is_archived: boolean;
  agent?: string | null;
  agent_name?: string | null;
  agent_icon?: string | null;
  /** Incognito chats neither use nor add to memory. */
  incognito?: boolean;
  created_at: string;
  updated_at: string;
  last_message_at: string;
  message_count?: number;
}

export interface AgentConversationDetail extends AgentConversation {
  messages: AgentMessage[];
}

export interface AgentRunStep {
  id: string;
  index: number;
  kind: 'llm' | 'tool_call' | 'tool_result' | 'workflow_step';
  tool_name?: string | null;
  payload: any;
  duration_ms?: number;
  is_error?: boolean;
  created_at: string;
}

export interface RunApproval {
  id: string;
  tool: string;
  status: 'pending' | 'approved' | 'denied' | 'expired';
  reason: string;
  step_key: string;
  edited: boolean;
  created_at: string | null;
  decided_at: string | null;
}

export interface AgentRun {
  id: string;
  conversation: string;
  status:
    | 'running'
    | 'completed'
    | 'failed'
    | 'moderation_blocked'
    | 'no_answer'
    | 'cancelled'
    | 'budget_exceeded'
    | 'awaiting_approval';
  user_input: string;
  final_output: string;
  total_steps: number;
  total_prompt_tokens: number;
  total_completion_tokens: number;
  total_cost_usd: string;
  provider: string;
  model: string;
  started_at: string;
  finished_at?: string | null;
  error_message?: string;
  /** The run read outside content (web pages, saved pages). */
  tainted?: boolean;
  /** The run read the user's private data (My Files, ...). */
  read_private?: boolean;
  taint_sources?: string[];
  resume_count?: number;
  steps?: AgentRunStep[];
  approvals?: RunApproval[];
}

export interface AgentTool {
  name: string;
  description: string;
  category: string;
  is_premium: boolean;
  parameters: any;
  available: boolean;
}

export interface ToolCatalogue {
  tools: AgentTool[];
  total: number;
}

export interface AgentWorkflow {
  id: string;
  slug: string;
  name: string;
  description: string;
  category: string;
  is_premium: boolean;
  is_builtin: boolean;
  is_active: boolean;
  inputs_schema: any;
  steps: any[];
  output_template?: string;
  created_at: string;
  updated_at: string;
}

export interface WorkflowRun {
  id: string;
  workflow: string;
  workflow_slug?: string;
  status: 'running' | 'completed' | 'failed';
  inputs: Record<string, any>;
  outputs: Record<string, any>;
  final_output: string;
  total_cost_usd: string;
  started_at: string;
  finished_at?: string | null;
  error_message?: string;
}

/** A tool call waiting for the user's approval (see backend services/approvals.py). */
export interface PendingApproval {
  action_id: string;
  run_id: string;
  conversation_id: string;
  tool: string;
  tool_description: string;
  side_effect: 'none' | 'write' | 'send';
  arguments: Record<string, any>;
  edited_arguments: Record<string, any> | null;
  reason: 'tool' | 'untrusted_content' | string;
  reason_text: string;
  status: 'pending' | 'approved' | 'denied' | 'expired';
  created_at: string | null;
  expires_at: string | null;
  decided_at: string | null;
}

/* ─── SSE event shapes (server → client) ───────────────────────────────── */

export type AgentStreamEventType =
  | 'conversation'
  | 'run_start'
  | 'stage'
  | 'message_start'
  | 'token'
  | 'message_end'
  | 'tool_call'
  | 'tool_result'
  | 'done'
  | 'error'
  // A risky tool call is waiting for the user's OK (the run pauses).
  | 'approval_required'
  // Spend caps that apply to this run.
  | 'budget'
  // Workflow events
  | 'workflow_start'
  | 'workflow_step_start'
  | 'workflow_step_end'
  | 'workflow_end';

export interface AgentStreamEvent<T = any> {
  type: AgentStreamEventType;
  data: T;
}

/* ─── REST calls ──────────────────────────────────────────────────────── */

const CHAT_BASE = '/agents/chat';

export const agentsService = {
  /* Agents (persona + toolset) */
  listAgents: () =>
    apiClient.get<{ results: Agent[]; count: number } | Agent[]>(`${CHAT_BASE}/agents/`),

  getAgent: (id: string) => apiClient.get<Agent>(`${CHAT_BASE}/agents/${id}/`),

  createAgent: (input: AgentWriteInput) =>
    apiClient.post<Agent>(`${CHAT_BASE}/agents/`, input),

  updateAgent: (id: string, input: Partial<AgentWriteInput>) =>
    apiClient.patch<Agent>(`${CHAT_BASE}/agents/${id}/`, input),

  deleteAgent: (id: string) => apiClient.delete<void>(`${CHAT_BASE}/agents/${id}/`),
  /** The agent as a shareable `.agent.yaml` file (text). */
  exportAgent: (id: string) =>
    apiClient.get<string>(`${CHAT_BASE}/agents/${id}/export/`, { responseType: 'text', transformResponse: (d) => d }),
  /** Create a private agent from an exported YAML file. */
  importAgent: (yaml: string) =>
    apiClient.post<Agent & { warnings: string[] }>(`${CHAT_BASE}/agents/import/`, { yaml }),

  /* Per-user usage / limits */
  getUsage: () => apiClient.get<AgentUsage>(`${CHAT_BASE}/usage/`),

  /* Conversations */
  listConversations: (archived = false) =>
    apiClient.get<{ results: AgentConversation[]; count: number } | AgentConversation[]>(
      `${CHAT_BASE}/conversations/?archived=${archived ? 'true' : 'false'}`
    ),

  getConversation: (id: string) =>
    apiClient.get<AgentConversationDetail>(`${CHAT_BASE}/conversations/${id}/`),

  createConversation: (title: string, agentId?: string) =>
    apiClient.post<AgentConversation>(`${CHAT_BASE}/conversations/`, {
      title,
      ...(agentId ? { agent_id: agentId } : {}),
    }),

  renameConversation: (id: string, title: string) =>
    apiClient.patch<AgentConversation>(`${CHAT_BASE}/conversations/${id}/`, { title }),

  archiveConversation: (id: string, archived: boolean = true) =>
    apiClient.patch<AgentConversation>(`${CHAT_BASE}/conversations/${id}/`, { is_archived: archived }),

  deleteConversation: (id: string) =>
    apiClient.delete<void>(`${CHAT_BASE}/conversations/${id}/`),

  conversationRuns: (id: string) =>
    apiClient.get<AgentRun[]>(`${CHAT_BASE}/conversations/${id}/runs/`),

  /* Runs */
  listRuns: () =>
    apiClient.get<{ results: AgentRun[]; count: number } | AgentRun[]>(`${CHAT_BASE}/runs/`),

  getRun: (id: string) => apiClient.get<AgentRun>(`${CHAT_BASE}/runs/${id}/`),

  /* Tools catalogue */
  listTools: () => apiClient.get<ToolCatalogue>(`${CHAT_BASE}/tools/`),

  /* Workflows */
  listWorkflows: () =>
    apiClient.get<{ results: AgentWorkflow[]; count: number } | AgentWorkflow[]>(
      `${CHAT_BASE}/workflows/`
    ),

  getWorkflow: (slug: string) =>
    apiClient.get<AgentWorkflow>(`${CHAT_BASE}/workflows/${slug}/`),

  listWorkflowRuns: () =>
    apiClient.get<{ results: WorkflowRun[]; count: number } | WorkflowRun[]>(
      `${CHAT_BASE}/workflow-runs/`
    ),

  getWorkflowRun: (id: string) =>
    apiClient.get<WorkflowRun>(`${CHAT_BASE}/workflow-runs/${id}/`),

  /* Ratings */
  rateMessage: (params: {
    message?: string;
    workflow_run?: string;
    rating: number;
    comment?: string;
  }) => apiClient.post(`${CHAT_BASE}/ratings/`, params),

  /* Approvals */
  listApprovals: (params: { conversation?: string; status?: string } = {}) => {
    const query = new URLSearchParams();
    if (params.conversation) query.set('conversation', params.conversation);
    if (params.status) query.set('status', params.status);
    const qs = query.toString();
    return apiClient.get<{ results: PendingApproval[] }>(
      `${CHAT_BASE}/approvals/${qs ? `?${qs}` : ''}`
    );
  },

  decideApproval: (
    actionId: string,
    decision: 'approve' | 'deny',
    args?: Record<string, any>
  ) =>
    apiClient.post<PendingApproval>(`${CHAT_BASE}/approvals/${actionId}/`, {
      decision,
      ...(args ? { arguments: args } : {}),
    }),

  /* Streaming endpoints (SSE) — return a controllable subscription. */
  streamChat,
  streamWorkflow,
  streamResume,
};

/* ─── Streaming helpers ────────────────────────────────────────────────── */

export interface StreamChatParams {
  message: string;
  conversation_id?: string;
  agent_id?: string;
  title?: string;
  /** New chats only: don't use or add to memory. */
  incognito?: boolean;
}

export interface StreamWorkflowParams {
  slug: string;
  inputs: Record<string, any>;
}

export interface StreamSubscription {
  /** Cancels the stream and aborts the underlying fetch. */
  cancel: () => void;
  /** Resolves when the stream finishes (success or error). */
  done: Promise<void>;
}

export interface StreamHandlers {
  onEvent?: (event: AgentStreamEvent) => void;
  onError?: (error: Error) => void;
  onComplete?: () => void;
}

/**
 * POST to `/api/agents/stream/` and read a `text/event-stream` response.
 *
 * Browsers' built-in `EventSource` cannot send POST bodies, so we use
 * `fetch` + a custom SSE parser. Standard SSE framing is:
 *
 *     event: <name>\n
 *     data: <payload-line-1>\n
 *     data: <payload-line-2>\n
 *     <blank line>\n
 *
 * We accept either a named `event:` or the default unnamed event, with the
 * JSON envelope `{type, data}` inside `data:`.
 */
export function streamChat(
  params: StreamChatParams,
  handlers: StreamHandlers = {}
): StreamSubscription {
  return _stream(`${STREAM_API_URL}/agents/chat/stream/`, params, handlers);
}

/** Continue a run that paused for approval, once the action is decided. */
export function streamResume(runId: string, handlers: StreamHandlers = {}): StreamSubscription {
  return _stream(`${STREAM_API_URL}/agents/chat/runs/${runId}/resume/`, {}, handlers);
}

export function streamWorkflow(
  { slug, inputs }: StreamWorkflowParams,
  handlers: StreamHandlers = {}
): StreamSubscription {
  return _stream(`${STREAM_API_URL}/agents/chat/workflows/${slug}/run/`, { inputs }, handlers);
}

function _stream(
  url: string,
  body: any,
  handlers: StreamHandlers
): StreamSubscription {
  const controller = new AbortController();

  const doFetch = (token: string | null) =>
    fetch(url, {
      method: 'POST',
      signal: controller.signal,
      headers: {
        'Content-Type': 'application/json',
        Accept: 'text/event-stream',
        ...(token ? { Authorization: `Bearer ${token}` } : {}),
      },
      body: JSON.stringify(body),
    });

  const done = (async () => {
    let response: Response;
    try {
      // EventSource can't POST, so this is raw fetch outside the axios
      // interceptors: get a token (refreshing via the cookie if needed) and
      // retry once on 401.
      response = await doFetch(await session.ensureAccess());
      if (response.status === 401) {
        const fresh = await session.refresh();
        if (fresh) {
          response = await doFetch(fresh);
        }
      }
    } catch (err: any) {
      if (controller.signal.aborted) {
        handlers.onComplete?.();
        return;
      }
      handlers.onError?.(err instanceof Error ? err : new Error(String(err)));
      return;
    }

    if (!response.ok || !response.body) {
      let detail = `HTTP ${response.status}`;
      try {
        const txt = await response.text();
        if (txt) detail = txt;
      } catch {
        /* ignore */
      }
      handlers.onError?.(new Error(detail));
      return;
    }

    const reader = response.body.getReader();
    const decoder = new TextDecoder('utf-8');
    let buffer = '';

    const emit = (rawDataLines: string[], eventName: string | null) => {
      if (!rawDataLines.length) return;
      const text = rawDataLines.join('\n').trim();
      if (!text) return;

      let data: any;
      try {
        data = JSON.parse(text);
      } catch {
        data = { delta: text };
      }

      // Primary framing: the backend puts the event type in the SSE `event:`
      // line and a data-only JSON payload in `data:` (see streaming.format_sse).
      if (eventName) {
        handlers.onEvent?.({ type: eventName as AgentStreamEventType, data } as AgentStreamEvent);
        return;
      }
      // Fallbacks: some events may embed {type, data} in the payload itself…
      if (data && typeof data === 'object' && 'type' in data) {
        handlers.onEvent?.(data as AgentStreamEvent);
        return;
      }
      // …otherwise treat an unnamed frame as a content token.
      handlers.onEvent?.({ type: 'token', data } as AgentStreamEvent);
    };

    try {
      while (true) {
        const { done: streamDone, value } = await reader.read();
        if (streamDone) break;
        buffer += decoder.decode(value, { stream: true });

        let blankIdx: number;
        while ((blankIdx = buffer.indexOf('\n\n')) !== -1) {
          const frame = buffer.slice(0, blankIdx);
          buffer = buffer.slice(blankIdx + 2);
          if (!frame.trim()) continue;
          const lines = frame.split('\n');
          let evtName: string | null = null;
          const dataLines: string[] = [];
          for (const line of lines) {
            if (!line || line.startsWith(':')) continue; // comment / heartbeat
            if (line.startsWith('event:')) {
              evtName = line.slice(6).trim();
            } else if (line.startsWith('data:')) {
              dataLines.push(line.slice(5).replace(/^ /, ''));
            }
          }
          emit(dataLines, evtName);
        }
      }
      // Flush any trailing frame.
      if (buffer.trim()) {
        const lines = buffer.split('\n');
        let evtName: string | null = null;
        const dataLines: string[] = [];
        for (const line of lines) {
          if (!line || line.startsWith(':')) continue;
          if (line.startsWith('event:')) {
            evtName = line.slice(6).trim();
          } else if (line.startsWith('data:')) {
            dataLines.push(line.slice(5).replace(/^ /, ''));
          }
        }
        emit(dataLines, evtName);
      }
      handlers.onComplete?.();
    } catch (err: any) {
      if (controller.signal.aborted) {
        handlers.onComplete?.();
        return;
      }
      handlers.onError?.(err instanceof Error ? err : new Error(String(err)));
    }
  })();

  return {
    cancel: () => controller.abort(),
    done,
  };
}
