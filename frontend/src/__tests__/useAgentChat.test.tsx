/**
 * Smoke tests for `useAgentChat`.
 *
 * Drives the hook through a complete streaming run by mocking `fetch` to
 * return scripted SSE frames, asserting that the message reducer applies
 * the events correctly.
 */

import { renderHook, act, waitFor } from '@testing-library/react';
import { useAgentChat } from '../hooks/useAgentChat';

function frame(type: string, data: any) {
  return `data: ${JSON.stringify({ type, data })}\n\n`;
}

function makeReadableStream(chunks: string[]): ReadableStream<Uint8Array> {
  const encoder = new TextEncoder();
  let i = 0;
  return new ReadableStream<Uint8Array>({
    pull(controller) {
      if (i >= chunks.length) {
        controller.close();
        return;
      }
      controller.enqueue(encoder.encode(chunks[i++]));
    },
  });
}

beforeEach(() => {
  // @ts-ignore - partial mock
  global.fetch = jest.fn();
  localStorage.clear();
});

afterEach(() => {
  // @ts-ignore - reset
  delete global.fetch;
});

test('streams tokens into messages and ends in idle state', async () => {
  const stream = makeReadableStream([
    frame('conversation', { id: 'cid-1', title: 'Test' }),
    frame('run_start', { run_id: 'r1', conversation_id: 'cid-1', user_message_id: 'um-1' }),
    frame('message_start', { step: 1 }),
    frame('token', { delta: 'Hel' }),
    frame('token', { delta: 'lo' }),
    frame('message_end', { message_id: 'am-1', has_tool_calls: false }),
    frame('done', { status: 'completed', run_id: 'r1', final_output: 'Hello' }),
  ]);
  (global.fetch as jest.Mock).mockResolvedValueOnce({ ok: true, body: stream });

  const { result } = renderHook(() => useAgentChat());

  act(() => {
    result.current.sendMessage('Hi');
  });

  // user message immediately appears
  expect(result.current.messages.length).toBe(1);
  expect(result.current.messages[0].role).toBe('user');

  await waitFor(() => expect(result.current.status).toBe('idle'), { timeout: 2000 });
  expect(result.current.conversationId).toBe('cid-1');
  expect(result.current.lastRunId).toBe('r1');
  // user + assistant
  expect(result.current.messages.length).toBe(2);
  expect(result.current.messages[1].role).toBe('assistant');
  expect(result.current.messages[1].content).toBe('Hello');
});

test('records a tool round-trip then a final assistant turn', async () => {
  const stream = makeReadableStream([
    frame('conversation', { id: 'cid-2', title: 'Tool test' }),
    frame('run_start', { run_id: 'r2', conversation_id: 'cid-2', user_message_id: 'um-2' }),
    frame('message_start', { step: 1 }),
    frame('tool_call', { id: 'tc-1', name: 'paraphrase_text', arguments: { text: 'hi' } }),
    frame('message_end', { message_id: 'am-2', has_tool_calls: true }),
    frame('tool_result', { id: 'tc-1', name: 'paraphrase_text', result: 'hello', duration_ms: 120, error: false }),
    frame('message_start', { step: 2 }),
    frame('token', { delta: 'Done' }),
    frame('message_end', { message_id: 'am-3', has_tool_calls: false }),
    frame('done', { status: 'completed', run_id: 'r2' }),
  ]);
  (global.fetch as jest.Mock).mockResolvedValueOnce({ ok: true, body: stream });

  const { result } = renderHook(() => useAgentChat());

  act(() => {
    result.current.sendMessage('Use a tool');
  });

  await waitFor(() => expect(result.current.status).toBe('idle'), { timeout: 2000 });

  expect(result.current.messages.length).toBe(2);
  expect(result.current.messages[1].content).toBe('Done');
});

test('stream errors put the hook into error state', async () => {
  (global.fetch as jest.Mock).mockResolvedValueOnce({
    ok: false,
    status: 500,
    text: async () => 'boom',
  });

  const { result } = renderHook(() => useAgentChat());

  act(() => {
    result.current.sendMessage('anything');
  });

  await waitFor(() => expect(result.current.status).toBe('error'), { timeout: 2000 });
  expect(result.current.error).toMatch(/boom|HTTP 500/);
});

test('counts tokens and cost from tool-call steps that have no visible message', async () => {
  const stream = makeReadableStream([
    frame('conversation', { id: 'cid-u', title: 'Usage' }),
    frame('run_start', { run_id: 'ru', conversation_id: 'cid-u', user_message_id: 'um-u' }),
    frame('message_start', { step: 1 }),
    frame('tool_call', { id: 'tc-u', name: 'web_search', arguments: { query: 'x' } }),
    frame('message_end', {
      message_id: 'am-u1', has_tool_calls: true,
      prompt_tokens: 100, completion_tokens: 20, cost_usd: '0.0010',
    }),
    frame('tool_result', { id: 'tc-u', name: 'web_search', result: 'r', duration_ms: 5, error: false }),
    frame('message_start', { step: 2 }),
    frame('token', { delta: 'Answer' }),
    frame('message_end', {
      message_id: 'am-u2', has_tool_calls: false,
      prompt_tokens: 150, completion_tokens: 30, cost_usd: '0.0020',
    }),
    frame('done', { status: 'completed', run_id: 'ru', final_output: 'Answer' }),
  ]);
  (global.fetch as jest.Mock).mockResolvedValueOnce({ ok: true, body: stream });

  const { result } = renderHook(() => useAgentChat());
  act(() => {
    result.current.sendMessage('Hi');
  });
  await waitFor(() => expect(result.current.status).toBe('idle'), { timeout: 2000 });

  // The tool-call step has no message, so its usage is kept in liveUsage...
  expect(result.current.liveUsage.prompt).toBe(100);
  expect(result.current.liveUsage.completion).toBe(20);
  expect(result.current.liveUsage.cost).toBeCloseTo(0.001);
  // ...and the text step carries its usage on the assistant message.
  const answer = result.current.messages[result.current.messages.length - 1];
  expect(answer.prompt_tokens).toBe(150);
  expect(answer.completion_tokens).toBe(30);
  expect(answer.cost_usd).toBe('0.0020');
});

test('labels a skipped repeat tool call in the agent flow', async () => {
  const stream = makeReadableStream([
    frame('conversation', { id: 'cid-s', title: 'Skip' }),
    frame('run_start', { run_id: 'rs', conversation_id: 'cid-s', user_message_id: 'um-s' }),
    frame('message_start', { step: 1 }),
    frame('stage', { stage: 'tool', tool: 'web_search', label: 'Calling web_search' }),
    frame('tool_call', { id: 'tc-s', name: 'web_search', arguments: { query: 'x' } }),
    frame('tool_result', {
      id: 'tc-s', name: 'web_search', result: { skipped: true, note: 'repeat' }, duration_ms: 0, error: false,
    }),
  ]);
  (global.fetch as jest.Mock).mockResolvedValueOnce({ ok: true, body: stream });

  const { result } = renderHook(() => useAgentChat());
  act(() => {
    result.current.sendMessage('Hi');
  });
  await waitFor(() =>
    expect(result.current.flowSteps.some((s) => s.label === 'Skipped (repeat)')).toBe(true)
  );
  const step = result.current.flowSteps.find((s) => s.label === 'Skipped (repeat)')!;
  expect(step.status).toBe('complete');
  expect(step.durationMs).toBeUndefined();
});
