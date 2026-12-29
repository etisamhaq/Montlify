/**
 * Smoke tests for `useAgentChat`.
 *
 * Drives the hook through a complete streaming run by mocking `fetch` to
 * return scripted SSE frames, asserting that the message reducer applies
 * the events correctly.
 */

import { render, renderHook, act, screen, waitFor } from '@testing-library/react';
import MessageSources from '../components/agents/MessageSources';
import { useAgentChat } from '../hooks/useAgentChat';
import { agentsService } from '../services/agents';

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

test('attaches safe, distinct search sources to the final answer of just that turn', async () => {
  const first = { title: 'First', url: 'https://example.org/one' };
  const second = { title: 'Second', url: 'https://example.org/two' };
  const stream = makeReadableStream([
    frame('tool_result', {
      name: 'web_search',
      result: {
        results: [{ ...first, snippet: 'omit' }, null, { url: 'bad url' }, { url: 'data:text/html,x' }],
      },
    }),
    frame('token', { delta: 'Checking…' }),
    frame('message_end', { message_id: 'progress', has_tool_calls: true }),
    frame('tool_result', {
      name: 'research_topic',
      result: { sources: [first, { ...second, id: 2 }] },
    }),
    frame('token', { delta: 'Answer' }),
    frame('message_end', { message_id: 'answer', has_tool_calls: false }),
    frame('done', { status: 'completed' }),
  ]);
  const followUp = makeReadableStream([
    frame('tool_result', { name: 'web_search', error: true, result: { results: [first] } }),
    frame('tool_result', { name: 'other_tool', result: { sources: [second] } }),
    frame('token', { delta: 'No search' }),
    frame('message_end', { message_id: 'next', has_tool_calls: false }),
    frame('done', { status: 'completed' }),
  ]);
  (global.fetch as jest.Mock)
    .mockResolvedValueOnce({ ok: true, body: stream })
    .mockResolvedValueOnce({ ok: true, body: followUp });

  const { result } = renderHook(() => useAgentChat());
  act(() => result.current.sendMessage('Look it up'));
  await waitFor(() => expect(result.current.status).toBe('idle'));
  expect(result.current.messages[1]).not.toHaveProperty('sources');
  expect(result.current.messages[2]).toMatchObject({ content: 'Answer', sources: [first, second] });
  const { rerender } = render(<MessageSources sources={result.current.messages[2].sources} />);
  expect(screen.getByRole('list', { name: 'Sources' }).tagName).toBe('OL');
  const links = screen.getAllByRole('link');
  expect(links.map((link) => link.getAttribute('href'))).toEqual([first.url, second.url]);
  expect(links[0]).toHaveTextContent('example.org');
  expect(links[0]).toHaveAttribute('target', '_blank');
  expect(links[0]).toHaveAttribute('rel', 'noopener noreferrer nofollow');

  act(() => result.current.sendMessage('Thanks'));
  await waitFor(() => expect(result.current.status).toBe('idle'));
  expect(result.current.messages[4]).not.toHaveProperty('sources');
  rerender(<MessageSources sources={result.current.messages[4].sources} />);
  expect(screen.queryByText('Sources')).toBeNull();
});

test('restores sources from saved tool messages, skipping incomplete JSON', async () => {
  const source = { title: 'Report', url: 'https://example.org/report' };
  const content = JSON.stringify({ untrusted_content: true, result: { sources: [source] } });
  const created_at = '2026-01-01T00:00:00Z';
  const load = jest.spyOn(agentsService, 'getConversation').mockResolvedValue({
    id: 'saved',
    title: 'Saved',
    is_archived: false,
    created_at,
    updated_at: created_at,
    last_message_at: created_at,
    messages: [
      { id: '1', role: 'tool', tool_name: 'web_search', content: '{"results":', created_at },
      { id: '2', role: 'tool', tool_name: 'research_topic', content, created_at },
      { id: '3', role: 'assistant', content: 'Answer', created_at },
    ],
  });
  const approvals = jest.spyOn(agentsService, 'listApprovals').mockResolvedValue({ results: [] });
  try {
    const { result } = renderHook(() => useAgentChat({ conversationId: 'saved' }));
    await waitFor(() => expect(result.current.messages[2]?.sources).toEqual([source]));
  } finally {
    approvals.mockRestore();
    load.mockRestore();
  }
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

const approval = {
  action_id: 'a1',
  run_id: 'r9',
  conversation_id: 'cid-9',
  tool: 'send_email',
  tool_description: 'Send an email',
  side_effect: 'send',
  arguments: { to: 'landlord@example.com', body: 'Heater is broken' },
  edited_arguments: null,
  reason: 'tool',
  reason_text: 'This action reaches outside Montlify.',
  status: 'pending',
  created_at: null,
  expires_at: null,
  decided_at: null,
};

test('pauses for approval, then approves and resumes the run', async () => {
  const { agentsService } = require('../services/agents');
  const decide = jest.spyOn(agentsService, 'decideApproval').mockResolvedValue({ ...approval, status: 'approved' });

  (global.fetch as jest.Mock)
    .mockResolvedValueOnce({
      ok: true,
      body: makeReadableStream([
        frame('conversation', { id: 'cid-9', title: 'Email' }),
        frame('run_start', { run_id: 'r9', conversation_id: 'cid-9', user_message_id: 'um-9' }),
        frame('tool_call', { id: 'c1', name: 'send_email', arguments: approval.arguments }),
        frame('approval_required', approval),
        frame('done', { status: 'awaiting_approval', run_id: 'r9', action_id: 'a1' }),
      ]),
    })
    .mockResolvedValueOnce({
      ok: true,
      body: makeReadableStream([
        frame('run_start', { run_id: 'r9', conversation_id: 'cid-9', resumed: true }),
        frame('tool_result', { id: 'c1', name: 'send_email', result: { sent: true }, duration_ms: 5, error: false }),
        frame('message_start', { step: 2 }),
        frame('token', { delta: 'Sent.' }),
        frame('message_end', { message_id: 'am-9', has_tool_calls: false }),
        frame('done', { status: 'completed', run_id: 'r9', final_output: 'Sent.' }),
      ]),
    });

  const { result } = renderHook(() => useAgentChat());
  act(() => {
    result.current.sendMessage('email my landlord');
  });

  await waitFor(() => expect(result.current.status).toBe('awaiting_approval'), { timeout: 2000 });
  expect(result.current.pendingApproval?.tool).toBe('send_email');

  await act(async () => {
    await result.current.respondToApproval('approve');
  });

  expect(decide).toHaveBeenCalledWith('a1', 'approve', undefined);
  const resumeUrl = (global.fetch as jest.Mock).mock.calls[1][0];
  expect(resumeUrl).toContain('/agents/chat/runs/r9/resume/');
  await waitFor(() => expect(result.current.status).toBe('idle'), { timeout: 2000 });
  expect(result.current.pendingApproval).toBeNull();
  expect(result.current.messages[result.current.messages.length - 1].content).toBe('Sent.');
  decide.mockRestore();
});

test('a budget stop ends the turn with the server message', async () => {
  (global.fetch as jest.Mock).mockResolvedValueOnce({
    ok: true,
    body: makeReadableStream([
      frame('run_start', { run_id: 'r10', conversation_id: 'c10', user_message_id: 'u10' }),
      frame('error', { message: "You've used this month's AI budget for your plan.", code: 'budget_exceeded' }),
      frame('done', { status: 'budget_exceeded', run_id: 'r10' }),
    ]),
  });
  const { result } = renderHook(() => useAgentChat());
  act(() => {
    result.current.sendMessage('hi');
  });
  await waitFor(() => expect(result.current.status).toBe('error'), { timeout: 2000 });
  expect(result.current.error).toContain("this month's AI budget");
});

test('incognito is sent with the first message only', async () => {
  const done = (id: string) =>
    makeReadableStream([
      frame('conversation', { id: 'cid-inc', title: 'x' }),
      frame('run_start', { run_id: id, conversation_id: 'cid-inc', user_message_id: 'u' }),
      frame('done', { status: 'completed', run_id: id, final_output: 'ok' }),
    ]);
  (global.fetch as jest.Mock)
    .mockResolvedValueOnce({ ok: true, body: done('r1') })
    .mockResolvedValueOnce({ ok: true, body: done('r2') });

  const { result } = renderHook(() => useAgentChat());
  act(() => result.current.setIncognito(true));
  act(() => {
    result.current.sendMessage('first');
  });
  await waitFor(() => expect(result.current.status).toBe('idle'), { timeout: 2000 });
  const firstBody = JSON.parse((global.fetch as jest.Mock).mock.calls[0][1].body);
  expect(firstBody.incognito).toBe(true);

  // Once the chat exists it can't switch, and later messages don't resend it.
  act(() => result.current.setIncognito(false));
  expect(result.current.incognito).toBe(true);
  act(() => {
    result.current.sendMessage('second');
  });
  await waitFor(() => expect((global.fetch as jest.Mock).mock.calls.length).toBe(2));
  const secondBody = JSON.parse((global.fetch as jest.Mock).mock.calls[1][1].body);
  expect(secondBody.incognito).toBeUndefined();
  expect(secondBody.conversation_id).toBe('cid-inc');
});
