import React from 'react';
import { render, screen, fireEvent } from '@testing-library/react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import RunTrace from '../components/agents/RunTrace';
import { agentsService } from '../services/agents';

jest.mock('../services/agents', () => ({
  agentsService: { conversationRuns: jest.fn(), getRun: jest.fn() },
}));
const mocked = agentsService as jest.Mocked<typeof agentsService>;

test('shows model calls, tool calls, taint and approvals', async () => {
  const run: any = {
    id: 'r1', conversation: 'c1', status: 'awaiting_approval', user_input: 'Summarise this page', final_output: '',
    total_steps: 3, total_prompt_tokens: 900, total_completion_tokens: 100, total_cost_usd: '0.00042',
    provider: 'groq', model: 'gpt-oss-120b', started_at: '2026-12-27T10:00:00Z', finished_at: null,
    tainted: true, taint_sources: ['web_search'], resume_count: 0,
    steps: [
      { id: 's1', index: 0, kind: 'llm', payload: { provider: 'groq', model: 'gpt-oss-120b', prompt_tokens: 500, completion_tokens: 40, cost_usd: '0.0002', tool_names: ['web_search'] }, duration_ms: 1200, created_at: '' },
      { id: 's2', index: 1, kind: 'tool_call', tool_name: 'web_search', payload: { arguments: { query: 'montlify' }, result: { results: [] }, executed: true }, duration_ms: 800, created_at: '' },
    ],
    approvals: [{ id: 'a1', tool: 'save_memory', status: 'pending', reason: 'untrusted_content', step_key: 'tool:2:c', edited: false, created_at: null, decided_at: null }],
  };
  mocked.conversationRuns.mockResolvedValue([run]);
  mocked.getRun.mockResolvedValue(run);
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  render(
    <QueryClientProvider client={qc}>
      <RunTrace conversationId="c1" onClose={() => {}} />
    </QueryClientProvider>
  );

  expect(await screen.findByText('Model call')).toBeInTheDocument();
  expect(screen.getByText('Asked for: web_search')).toBeInTheDocument();
  expect(screen.getByText(/Read outside content \(web_search\)/)).toBeInTheDocument();
  expect(screen.getByText(/save_memory/)).toBeInTheDocument();
  fireEvent.click(screen.getByRole('button', { name: /Tool web_search/ }));
  expect(screen.getByText(/"query": "montlify"/)).toBeInTheDocument();
});
