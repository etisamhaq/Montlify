import React from 'react';
import { fireEvent, render, screen, waitFor, within } from '@testing-library/react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { MemoryRouter } from 'react-router-dom';
import UsageDashboardPage, { formatNumber, formatUsd } from '../pages/admin/UsageDashboardPage';
import { adminService, UsageReport } from '../services/admin';

jest.mock('../services/admin', () => ({
  adminService: { usage: jest.fn() },
}));

const mockedUsage = adminService.usage as jest.Mock;

const report = (overrides: Partial<UsageReport> = {}): UsageReport => ({
  days: 30,
  since: '2026-11-06T00:00:00Z',
  generated_at: '2026-12-06T00:00:00Z',
  summary: {
    total_users: 12,
    new_users: 3,
    active_users: 4,
    tool_runs: 40,
    tool_errors: 4,
    agent_runs: 10,
    agent_failures: 1,
    tokens: 123456,
    tool_cost_usd: 1.5,
    agent_cost_usd: 0.5,
    total_cost_usd: 2,
    estimated_cost_usd: 0.25,
    unmetered_tool_runs: 7,
  },
  daily: [
    { date: '2026-12-05', tool_runs: 3, agent_runs: 1, cost_usd: 0.4 },
    { date: '2026-12-06', tool_runs: 0, agent_runs: 0, cost_usd: 0 },
  ],
  tools: [
    { name: 'Essay Writer', slug: 'essay-writer', runs: 25, users: 3, errors: 4, tokens: 90000,
      cost_usd: 1.2, estimated: true, avg_seconds: 3.25 },
  ],
  agent_models: [
    { provider: 'groq', model: 'openai/gpt-oss-120b', runs: 10, failed: 1, prompt_tokens: 20000,
      completion_tokens: 5000, cost_usd: 0.5 },
  ],
  users: [
    { id: 'u1', email: 'alice@example.com', name: 'Alice A', plan: 'pro', tool_runs: 30, agent_runs: 2,
      tokens: 80000, cost_usd: 1.1, estimated: false, top_tool: 'Essay Writer',
      last_active: '2026-12-05T10:00:00Z' },
  ],
  ...overrides,
});

const renderPage = () => {
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={client}>
      <MemoryRouter><UsageDashboardPage /></MemoryRouter>
    </QueryClientProvider>,
  );
};

describe('formatters', () => {
  test('formatUsd', () => {
    expect(formatUsd(0)).toBe('$0.00');
    expect(formatUsd(0.0042)).toBe('$0.0042');
    expect(formatUsd(1234.5)).toBe('$1,234.50');
  });
  test('formatNumber', () => {
    expect(formatNumber(950)).toBe('950');
    expect(formatNumber(123456)).toBe('123.5k');
    expect(formatNumber(2_500_000)).toBe('2.5M');
  });
});

describe('UsageDashboardPage', () => {
  beforeEach(() => mockedUsage.mockReset());

  test('shows summary, tables and the estimate notice', async () => {
    mockedUsage.mockResolvedValue(report());
    renderPage();

    expect(await screen.findByText('$2.00')).toBeInTheDocument();
    expect(mockedUsage).toHaveBeenCalledWith(30);
    expect(screen.getByText('Tools $1.50 · Agents $0.50')).toBeInTheDocument();
    expect(screen.getByText('of 12 total · 3 new')).toBeInTheDocument();
    expect(screen.getByText('123.5k')).toBeInTheDocument();
    // tool error rate 4/40 and agent failure rate 1/10
    expect(within(screen.getByText('4 failed tool runs').parentElement!).getByText('10%')).toBeInTheDocument();
    expect(within(screen.getByText('1 failed agent runs').parentElement!).getByText('10%')).toBeInTheDocument();
    expect(screen.getByText(/7 tool runs happened before token metering/)).toBeInTheDocument();

    const userRow = screen.getByText('alice@example.com').closest('tr')!;
    expect(within(userRow).getByText('pro')).toBeInTheDocument();
    expect(within(userRow).getByText('$1.10')).toBeInTheDocument();

    const toolRow = screen.getByText('3.3s').closest('tr')!;
    expect(within(toolRow).getByText('4 (16%)')).toBeInTheDocument();
    expect(within(toolRow).getByTitle(/estimated from text length/)).toBeInTheDocument();

    expect(screen.getByText('openai/gpt-oss-120b')).toBeInTheDocument();
    expect(screen.getAllByTestId('usage-bar')).toHaveLength(2);
  });

  test('changing the period refetches', async () => {
    mockedUsage.mockResolvedValue(report());
    renderPage();
    await screen.findByText('$2.00');
    fireEvent.change(screen.getByLabelText('Period'), { target: { value: '90' } });
    await waitFor(() => expect(mockedUsage).toHaveBeenLastCalledWith(90));
  });

  test('chart toggles between cost and runs', async () => {
    mockedUsage.mockResolvedValue(report());
    renderPage();
    await screen.findByText('$2.00');
    expect(screen.getByRole('img', { name: 'Daily cost' })).toBeInTheDocument();
    expect(screen.getByTitle('2026-12-05: $0.40')).toBeInTheDocument();
    fireEvent.click(screen.getByRole('button', { name: 'Runs' }));
    expect(screen.getByRole('img', { name: 'Daily runs' })).toBeInTheDocument();
    expect(screen.getByTitle('2026-12-05: 3 tool runs, 1 agent runs')).toBeInTheDocument();
  });

  test('empty period shows empty states and no estimate notice', async () => {
    mockedUsage.mockResolvedValue(report({
      summary: { ...report().summary, tool_runs: 0, tool_errors: 0, agent_runs: 0, agent_failures: 0,
        total_cost_usd: 0, tool_cost_usd: 0, agent_cost_usd: 0, unmetered_tool_runs: 0, active_users: 0 },
      tools: [], users: [], agent_models: [],
    }));
    renderPage();
    expect(await screen.findAllByText('No usage in this period.')).toHaveLength(3);
    expect(screen.queryByText(/before token metering/)).not.toBeInTheDocument();
  });

  test('shows an error message when loading fails', async () => {
    mockedUsage.mockRejectedValue(new Error('403'));
    renderPage();
    expect(await screen.findByText(/Couldn't load usage data/)).toBeInTheDocument();
  });
});
