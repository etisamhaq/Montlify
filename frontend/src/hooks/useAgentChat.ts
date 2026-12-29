/**
 * `useAgentChat` — React hook that drives the streaming agent chat UX.
 *
 * Responsibilities:
 *
 *   1. Maintain in-memory message list + assistant streaming buffer.
 *   2. Open / close SSE subscriptions (`agentsService.streamChat`).
 *   3. Persist the active conversation id so the user can resume.
 *   4. Surface granular streaming state for the UI: `connecting`, `streaming`,
 *      `thinking` (between tool round-trips), `idle`, `error`.
 *   5. Expose helpers to load an existing conversation / start a new one.
 */

import { useCallback, useEffect, useReducer, useRef } from 'react';
import {
  agentsService,
  AgentMessage,
  AgentSource,
  AgentStreamEvent,
  PendingApproval,
  StreamSubscription,
} from '../services/agents';

export type ChatStatus =
  | 'idle'
  | 'connecting'
  | 'streaming'
  | 'thinking'
  // The run paused until the user approves or declines a tool call.
  | 'awaiting_approval'
  | 'error';

export interface ToolInvocation {
  id: string;
  name: string;
  arguments: Record<string, any>;
  result?: any;
  duration_ms?: number;
  error?: boolean;
  startedAt: number;
}

/** One node in the visual "agent flow" timeline. */
export interface FlowStep {
  id: string;
  stage: 'start' | 'analyzing' | 'tool' | 'responding' | string;
  label: string;
  tool?: string;
  status: 'active' | 'complete' | 'error';
  durationMs?: number;
}

interface ChatState {
  conversationId: string | null;
  conversationTitle: string;
  /** Incognito chats neither use nor add to memory. Chosen before the first message. */
  incognito: boolean;
  messages: AgentMessage[];
  /** The token-streamed buffer for the *currently-arriving* assistant turn. */
  streamingText: string;
  /** Search results awaiting the final answer, across tool rounds and approvals. */
  pendingSources: AgentSource[];
  /** Tools called during the current turn (cleared on next turn). */
  toolInvocations: ToolInvocation[];
  /** Visual-flow timeline for the current turn. */
  flowSteps: FlowStep[];
  /** Tools this agent can access (announced at run start). */
  availableTools: string[];
  status: ChatStatus;
  error: string | null;
  lastRunId: string | null;
  /**
   * Tokens and cost of streamed steps that have no visible message (tool-call
   * turns). Steps with text carry their usage on the message itself.
   */
  liveUsage: { prompt: number; completion: number; cost: number };
  /** A tool call the current run is waiting on the user to approve. */
  pendingApproval: PendingApproval | null;
}

type Action =
  | { type: 'reset'; conversationId?: string | null; title?: string }
  | { type: 'load'; messages: AgentMessage[]; conversationId: string; title: string; incognito?: boolean }
  | { type: 'set_incognito'; incognito: boolean }
  | { type: 'user_send'; tempMessage: AgentMessage }
  | { type: 'event'; event: AgentStreamEvent }
  | { type: 'stream_error'; message: string }
  | { type: 'stream_done' }
  | { type: 'set_title'; title: string }
  | { type: 'restore_approval'; approval: PendingApproval }
  | { type: 'approval_decided' };

const initialState: ChatState = {
  conversationId: null,
  conversationTitle: 'New chat',
  incognito: false,
  messages: [],
  streamingText: '',
  pendingSources: [],
  toolInvocations: [],
  flowSteps: [],
  availableTools: [],
  status: 'idle',
  error: null,
  lastRunId: null,
  liveUsage: { prompt: 0, completion: 0, cost: 0 },
  pendingApproval: null,
};

/**
 * Turn a raw stream/HTTP error (network failure, or a non-OK response body like
 * `{"detail": "..."}`) into a friendly, user-facing message.
 */
function humanizeStreamError(raw: string): string {
  let text = (raw || '').trim();

  // Non-OK responses arrive as their JSON/text body — pull out `detail`.
  try {
    const parsed = JSON.parse(text);
    if (parsed && typeof parsed === 'object') {
      // Our own spend-limit message is already user-facing.
      if (parsed.code === 'budget_exceeded' && parsed.detail) return parsed.detail;
      text = parsed.detail || parsed.message || parsed.error || text;
    }
  } catch {
    /* not JSON — use as-is */
  }

  const low = text.toLowerCase();
  if (
    low.includes('429') ||
    low.includes('rate limit') ||
    low.includes('too many requests') ||
    low.includes('tokens per day') ||
    low.includes('quota')
  ) {
    // A daily-limit message from our own API is already friendly — keep it.
    if (low.includes('daily agent limit')) return text;
    return 'The AI is temporarily rate-limited. Please try again in a little while.';
  }
  if (low.includes('401') || low.includes('unauthorized') || low.includes('authentication')) {
    return 'Your session expired. Please refresh the page and sign in again.';
  }
  if (low.includes('failed to fetch') || low.includes('networkerror') || low.includes('network')) {
    return 'Network error — please check your connection and try again.';
  }
  if (!text || text.startsWith('HTTP ')) {
    return 'Something went wrong. Please try again.';
  }
  return text;
}

function addSearchSources(current: AgentSource[], name: string | null | undefined, raw: unknown) {
  if (name !== 'web_search' && name !== 'research_topic') return current;
  // History stores JSON, with external content wrapped by model_view_of_result.
  if (typeof raw === 'string') {
    try {
      raw = JSON.parse(raw);
    } catch {
      return current;
    }
  }
  if (!raw || typeof raw !== 'object') return current;
  const data = raw as Record<string, unknown>;
  const payload = (data.untrusted_content ? data.result : data) as Record<string, unknown> | null;
  const rows = name === 'web_search' ? payload?.results : payload?.sources;
  if (!Array.isArray(rows)) return current;

  const sources = [...current];
  for (const row of rows) {
    if (typeof row?.url !== 'string') continue;
    try {
      const url = new URL(row.url);
      if (url.protocol !== 'http:' && url.protocol !== 'https:') continue;
      if (url.username || url.password) continue;
      if (sources.some((source) => source.url === url.href)) continue;
      const title = typeof row.title === 'string' ? row.title.trim() : '';
      sources.push({ url: url.href, title: title || 'Untitled page' });
    } catch {
      // Skip malformed URLs without dropping other search results.
    }
  }
  return sources;
}

function restoreSearchSources(history: AgentMessage[]) {
  let pendingSources: AgentSource[] = [];
  const messages = history.map((message) => {
    if (message.role === 'user') pendingSources = [];
    if (message.role === 'tool' && !message.is_error) {
      pendingSources = addSearchSources(pendingSources, message.tool_name, message.content);
    }
    if (message.role === 'assistant' && !message.tool_calls?.length && pendingSources.length) {
      const sources = pendingSources;
      pendingSources = [];
      return { ...message, sources };
    }
    return message;
  });
  return { messages, pendingSources };
}

function reducer(state: ChatState, action: Action): ChatState {
  switch (action.type) {
    case 'reset':
      return {
        ...initialState,
        conversationId: action.conversationId ?? null,
        conversationTitle: action.title ?? 'New chat',
      };
    case 'load':
      return {
        ...initialState,
        conversationId: action.conversationId,
        conversationTitle: action.title,
        ...restoreSearchSources(action.messages),
        incognito: !!action.incognito,
      };
    case 'set_incognito':
      // Only a chat that hasn't started can switch.
      return state.conversationId ? state : { ...state, incognito: action.incognito };
    case 'user_send':
      return {
        ...state,
        messages: [...state.messages, action.tempMessage],
        streamingText: '',
        pendingSources: [],
        toolInvocations: [],
        flowSteps: [],
        availableTools: [],
        status: 'connecting',
        error: null,
        // Sending a new message declines whatever was waiting (server-side).
        pendingApproval: null,
      };
    case 'restore_approval':
      return { ...state, pendingApproval: action.approval, status: 'awaiting_approval' };
    case 'approval_decided':
      // The resumed run streams into the same turn.
      return { ...state, pendingApproval: null, status: 'connecting', error: null };
    case 'set_title':
      return { ...state, conversationTitle: action.title };
    case 'stream_error':
      return { ...state, status: 'error', error: humanizeStreamError(action.message) };
    case 'stream_done':
      return {
        ...state,
        // Don't clobber an error that the stream already surfaced (the SSE
        // `error`/`done:failed` events fire just before onComplete).
        status:
          state.status === 'error' || state.status === 'awaiting_approval' ? state.status : 'idle',
        streamingText: '',
        toolInvocations: state.status === 'awaiting_approval' ? state.toolInvocations : [],
      };
    case 'event':
      return applyEvent(state, action.event);
    default:
      return state;
  }
}

function applyEvent(state: ChatState, event: AgentStreamEvent): ChatState {
  switch (event.type) {
    case 'conversation': {
      const data = event.data as { id: string; title: string };
      return {
        ...state,
        conversationId: data.id,
        conversationTitle: data.title || state.conversationTitle,
      };
    }
    case 'run_start': {
      const data = event.data as { run_id: string };
      return { ...state, lastRunId: data.run_id, status: 'streaming' };
    }
    case 'stage': {
      const data = event.data as {
        stage: string;
        label: string;
        tool?: string;
        available_tools?: string[];
      };
      const steps = state.flowSteps.map((s) =>
        s.status === 'active' ? { ...s, status: 'complete' as const } : s
      );
      steps.push({
        id: `${data.stage}-${steps.length}`,
        stage: data.stage,
        label: data.label,
        tool: data.tool,
        status: 'active',
      });
      return {
        ...state,
        flowSteps: steps,
        availableTools:
          data.stage === 'start' && data.available_tools
            ? data.available_tools
            : state.availableTools,
      };
    }
    case 'message_start':
      return { ...state, status: 'streaming' };
    case 'token': {
      const data = event.data as { delta: string };
      return { ...state, streamingText: state.streamingText + (data.delta || '') };
    }
    case 'message_end': {
      // Flush the streaming buffer into a real assistant message
      // (only if we actually got text — pure tool-call turns yield no tokens).
      const data = event.data as {
        message_id: string;
        has_tool_calls: boolean;
        prompt_tokens?: number;
        completion_tokens?: number;
        cost_usd?: string;
      };
      const prompt = data.prompt_tokens || 0;
      const completion = data.completion_tokens || 0;
      const cost = parseFloat(data.cost_usd || '0') || 0;
      if (state.streamingText) {
        return {
          ...state,
          messages: [
            ...state.messages,
            {
              id: data.message_id || `tmp-${Date.now()}`,
              role: 'assistant' as const,
              content: state.streamingText,
              ...(!data.has_tool_calls && state.pendingSources.length
                ? { sources: state.pendingSources }
                : {}),
              created_at: new Date().toISOString(),
              prompt_tokens: prompt,
              completion_tokens: completion,
              cost_usd: data.cost_usd,
            },
          ],
          streamingText: '',
          pendingSources: data.has_tool_calls ? state.pendingSources : [],
          status: data.has_tool_calls ? 'thinking' : state.status,
        };
      }
      // No text (a tool-call turn): keep its usage so the totals stay right.
      return {
        ...state,
        liveUsage: {
          prompt: state.liveUsage.prompt + prompt,
          completion: state.liveUsage.completion + completion,
          cost: state.liveUsage.cost + cost,
        },
        status: data.has_tool_calls ? 'thinking' : state.status,
      };
    }
    case 'tool_call': {
      const data = event.data as { id: string; name: string; arguments: any };
      return {
        ...state,
        status: 'thinking',
        toolInvocations: [
          ...state.toolInvocations,
          {
            id: data.id,
            name: data.name,
            arguments: data.arguments || {},
            startedAt: Date.now(),
          },
        ],
      };
    }
    case 'tool_result': {
      const data = event.data as {
        id: string;
        name: string;
        result: any;
        duration_ms: number;
        error: boolean;
      };
      return {
        ...state,
        pendingSources: data.error
          ? state.pendingSources
          : addSearchSources(state.pendingSources, data.name, data.result),
        toolInvocations: state.toolInvocations.map((t) =>
          t.id === data.id
            ? { ...t, result: data.result, duration_ms: data.duration_ms, error: data.error }
            : t
        ),
        flowSteps: state.flowSteps.map((s) => {
          if (!(s.stage === 'tool' && s.tool === data.name && s.status === 'active')) return s;
          // The runner skips near-duplicate calls; say so instead of "0.0s".
          if (data.result && typeof data.result === 'object' && data.result.skipped) {
            return { ...s, status: 'complete' as const, label: 'Skipped (repeat)', durationMs: undefined };
          }
          return {
            ...s,
            status: data.error ? ('error' as const) : ('complete' as const),
            durationMs: data.duration_ms,
          };
        }),
      };
    }
    case 'approval_required': {
      const data = event.data as PendingApproval;
      return { ...state, pendingApproval: data };
    }
    case 'done': {
      const data = event.data as { status: string; final_output?: string };
      if (data.status === 'awaiting_approval') {
        return { ...state, status: 'awaiting_approval', streamingText: '' };
      }
      // These end without an answer; the preceding `error` event explains why.
      const endedWithError = ['failed', 'budget_exceeded'].includes(data.status);
      return {
        ...state,
        status: endedWithError ? 'error' : 'idle',
        streamingText: '',
        flowSteps: state.flowSteps.map((s) =>
          s.status === 'active' ? { ...s, status: 'complete' as const } : s
        ),
      };
    }
    case 'error': {
      const data = event.data as { message: string };
      return { ...state, status: 'error', error: data.message };
    }
    default:
      return state;
  }
}

export interface UseAgentChatOptions {
  /** Optionally hydrate the chat with an existing conversation. */
  conversationId?: string;
  /** Bind new conversations to this agent (persona + toolset). */
  agentId?: string;
  /** Called when the conversation id is first known (for URL sync, etc). */
  onConversationCreated?: (id: string) => void;
}

export function useAgentChat(options: UseAgentChatOptions = {}) {
  const { conversationId: initialConversationId, agentId, onConversationCreated } = options;
  const [state, dispatch] = useReducer(reducer, initialState);
  const subscriptionRef = useRef<StreamSubscription | null>(null);
  const conversationCreatedRef = useRef<string | null>(null);

  // Hydrate when conversationId prop changes.
  useEffect(() => {
    let cancelled = false;
    if (!initialConversationId) {
      dispatch({ type: 'reset', conversationId: null });
      return;
    }
    (async () => {
      try {
        const data = await agentsService.getConversation(initialConversationId);
        if (cancelled) return;
        dispatch({
          type: 'load',
          conversationId: data.id,
          title: data.title || 'Chat',
          messages: data.messages || [],
          incognito: !!data.incognito,
        });
        // A run in this chat may still be waiting for approval.
        try {
          const pending = await agentsService.listApprovals({ conversation: data.id });
          if (!cancelled && pending.results.length > 0) {
            dispatch({ type: 'restore_approval', approval: pending.results[0] });
          }
        } catch {
          /* approvals are optional for showing the chat */
        }
      } catch (err: any) {
        if (cancelled) return;
        dispatch({
          type: 'stream_error',
          message: err?.response?.data?.detail || err?.message || 'Failed to load conversation',
        });
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [initialConversationId]);

  // Notify caller when a new conversation id appears.
  useEffect(() => {
    if (
      state.conversationId &&
      conversationCreatedRef.current !== state.conversationId
    ) {
      conversationCreatedRef.current = state.conversationId;
      if (state.conversationId !== initialConversationId) {
        onConversationCreated?.(state.conversationId);
      }
    }
  }, [state.conversationId, onConversationCreated, initialConversationId]);

  const cancel = useCallback(() => {
    subscriptionRef.current?.cancel();
    subscriptionRef.current = null;
    dispatch({ type: 'stream_done' });
  }, []);

  // Cancel any in-flight stream when unmounting.
  useEffect(() => {
    return () => {
      subscriptionRef.current?.cancel();
    };
  }, []);

  const sendMessage = useCallback(
    (text: string) => {
      const trimmed = text.trim();
      if (!trimmed || state.status === 'connecting' || state.status === 'streaming' || state.status === 'thinking') {
        return;
      }
      const tempUserMsg: AgentMessage = {
        id: `tmp-user-${Date.now()}`,
        role: 'user',
        content: trimmed,
        created_at: new Date().toISOString(),
      };
      dispatch({ type: 'user_send', tempMessage: tempUserMsg });

      subscriptionRef.current?.cancel();
      subscriptionRef.current = agentsService.streamChat(
        {
          message: trimmed,
          conversation_id: state.conversationId || undefined,
          // agent binds on the first message; afterwards the conversation
          // already carries its agent server-side.
          agent_id: !state.conversationId && agentId ? agentId : undefined,
          incognito: !state.conversationId && state.incognito ? true : undefined,
        },
        {
          onEvent: (event) => dispatch({ type: 'event', event }),
          onError: (err) =>
            dispatch({ type: 'stream_error', message: err.message || 'Stream error' }),
          onComplete: () => dispatch({ type: 'stream_done' }),
        }
      );
    },
    [state.conversationId, state.status, state.incognito, agentId]
  );

  const setIncognito = useCallback(
    (incognito: boolean) => dispatch({ type: 'set_incognito', incognito }),
    []
  );

  /**
   * Approve (optionally with edited arguments) or decline the pending tool
   * call, then continue the run; its events stream into the current turn.
   */
  const respondToApproval = useCallback(
    async (decision: 'approve' | 'deny', args?: Record<string, any>) => {
      const approval = state.pendingApproval;
      if (!approval) return;
      try {
        await agentsService.decideApproval(approval.action_id, decision, args);
      } catch (err: any) {
        dispatch({
          type: 'stream_error',
          message: err?.response?.data?.detail || err?.message || 'Could not save your decision',
        });
        return;
      }
      dispatch({ type: 'approval_decided' });
      subscriptionRef.current?.cancel();
      subscriptionRef.current = agentsService.streamResume(approval.run_id, {
        onEvent: (event) => dispatch({ type: 'event', event }),
        onError: (err) => dispatch({ type: 'stream_error', message: err.message || 'Stream error' }),
        onComplete: () => dispatch({ type: 'stream_done' }),
      });
    },
    [state.pendingApproval]
  );

  const startNewChat = useCallback(() => {
    subscriptionRef.current?.cancel();
    subscriptionRef.current = null;
    conversationCreatedRef.current = null;
    dispatch({ type: 'reset' });
  }, []);

  const renameConversation = useCallback(
    async (title: string) => {
      if (!state.conversationId) {
        dispatch({ type: 'set_title', title });
        return;
      }
      try {
        await agentsService.renameConversation(state.conversationId, title);
        dispatch({ type: 'set_title', title });
      } catch (err: any) {
        dispatch({
          type: 'stream_error',
          message: err?.response?.data?.detail || 'Could not rename conversation',
        });
      }
    },
    [state.conversationId]
  );

  return {
    ...state,
    isStreaming:
      state.status === 'streaming' ||
      state.status === 'thinking' ||
      state.status === 'connecting',
    sendMessage,
    cancel,
    respondToApproval,
    setIncognito,
    startNewChat,
    renameConversation,
  };
}
