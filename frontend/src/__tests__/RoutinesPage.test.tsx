import React from 'react';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { HelmetProvider } from 'react-helmet-async';
import RoutinesPage from '../pages/RoutinesPage';
import { routinesService } from '../services/personal';

jest.mock('../services/personal', () => ({
  routinesService: { list: jest.fn(), create: jest.fn(), update: jest.fn(), remove: jest.fn(), runNow: jest.fn() },
}));
jest.mock('../services/agents', () => ({
  agentsService: { listAgents: jest.fn().mockResolvedValue([]) },
}));

const mocked = routinesService as jest.Mocked<typeof routinesService>;

function renderPage() {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <HelmetProvider>
      <QueryClientProvider client={qc}>
        <MemoryRouter>
          <RoutinesPage />
        </MemoryRouter>
      </QueryClientProvider>
    </HelmetProvider>
  );
}

beforeEach(() => {
  mocked.list.mockReset();
  mocked.create.mockReset();
  mocked.runNow.mockReset();
});

test('creates a routine from a template', async () => {
  mocked.list.mockResolvedValue({ count: 0, limit: 2, results: [] });
  mocked.create.mockResolvedValue({} as any);
  renderPage();

  fireEvent.click(await screen.findByRole('button', { name: /Daily brief/ }));
  fireEvent.click(screen.getByRole('button', { name: 'Save routine' }));
  await waitFor(() => expect(mocked.create).toHaveBeenCalled());
  const input = mocked.create.mock.calls[0][0];
  expect(input).toMatchObject({ name: 'Daily brief', frequency: 'daily', time_of_day: '07:30', delivery: 'email', weekday: null });
  expect(input.timezone).toBeTruthy();
});

test('shows schedule and last result, and runs now', async () => {
  mocked.list.mockResolvedValue({
    count: 1,
    limit: 2,
    results: [
      {
        id: 'r1', name: 'Weekly digest', prompt: 'x', agent_id: null, agent_name: null, frequency: 'weekly', weekday: 2,
        time_of_day: '09:00', timezone: 'Asia/Karachi', delivery: 'email', enabled: true,
        next_run_at: '2026-12-30T04:00:00Z', last_run_at: '2026-12-23T04:05:00Z', last_status: 'completed',
        last_error: null, last_conversation_id: 'c9', consecutive_failures: 0, created_at: null,
      },
    ],
  });
  mocked.runNow.mockResolvedValue({ status: 'completed', emailed: true, routine: {} as any });
  renderPage();

  expect(await screen.findByText(/Every Wednesday at 09:00 \(Asia\/Karachi\)/)).toBeInTheDocument();
  expect(screen.getByText(/Last run: Delivered/)).toBeInTheDocument();
  expect(screen.getByRole('link', { name: 'open chat' })).toHaveAttribute('href', '/chat?c=c9');
  fireEvent.click(screen.getByRole('button', { name: 'Run Weekly digest now' }));
  await waitFor(() => expect(mocked.runNow).toHaveBeenCalledWith('r1'));
});
