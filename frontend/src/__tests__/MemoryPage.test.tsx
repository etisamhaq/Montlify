import React from 'react';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { HelmetProvider } from 'react-helmet-async';
import MemoryPage from '../pages/MemoryPage';
import { memoryService } from '../services/personal';

jest.mock('../services/personal', () => ({
  memoryService: {
    list: jest.fn(),
    add: jest.fn(),
    update: jest.fn(),
    remove: jest.fn(),
    setEnabled: jest.fn(),
    clear: jest.fn(),
    exportAll: jest.fn(),
    importFacts: jest.fn(),
  },
}));

const mocked = memoryService as jest.Mocked<typeof memoryService>;

function renderPage() {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <HelmetProvider>
      <QueryClientProvider client={qc}>
        <MemoryRouter>
          <MemoryPage />
        </MemoryRouter>
      </QueryClientProvider>
    </HelmetProvider>
  );
}

beforeEach(() => jest.resetAllMocks());

test('lists memories by category and deletes one', async () => {
  mocked.list.mockResolvedValue({
    enabled: true,
    count: 2,
    limit: 50,
    results: [
      { id: '1', short_id: '1', text: 'Prefers short answers', category: 'preference', source: 'agent', conversation_id: 'c1', created_at: null, updated_at: null },
      { id: '2', short_id: '2', text: 'Studies nursing', category: 'about_me', source: 'user', conversation_id: null, created_at: null, updated_at: null },
    ],
  });
  mocked.remove.mockResolvedValue(undefined);
  renderPage();

  expect(await screen.findByText('Prefers short answers')).toBeInTheDocument();
  expect(screen.getByRole('heading', { name: 'Preferences' })).toBeInTheDocument();
  expect(screen.getByRole('heading', { name: 'About me' })).toBeInTheDocument();
  expect(screen.getByRole('link', { name: 'Saved by an agent in a chat' })).toHaveAttribute('href', '/chat?c=c1');
  expect(screen.getByText('2 / 50 memories')).toBeInTheDocument();

  fireEvent.click(screen.getByRole('button', { name: 'Delete "Studies nursing"' }));
  await waitFor(() => expect(mocked.remove).toHaveBeenCalledWith('2'));
});

test('adds a memory and shows the off notice', async () => {
  mocked.list.mockResolvedValue({ enabled: false, count: 0, limit: 50, results: [] });
  mocked.add.mockResolvedValue({} as any);
  renderPage();

  expect(await screen.findByText(/Memory is off/)).toBeInTheDocument();
  fireEvent.change(screen.getByLabelText('New memory'), { target: { value: 'Lives in Lahore' } });
  fireEvent.click(screen.getByRole('button', { name: 'Add' }));
  await waitFor(() => expect(mocked.add).toHaveBeenCalledWith('Lives in Lahore', 'preference'));
});
