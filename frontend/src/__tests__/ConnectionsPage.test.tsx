import React from 'react';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { HelmetProvider } from 'react-helmet-async';
import ConnectionsPage from '../pages/ConnectionsPage';
import { connectionsService } from '../services/personal';

jest.mock('../services/personal', () => ({
  connectionsService: { list: jest.fn(), startGoogle: jest.fn(), disconnectGoogle: jest.fn() },
}));
const mocked = connectionsService as jest.Mocked<typeof connectionsService>;
const services = [
  { key: 'gmail' as const, label: 'Gmail (search, read, create drafts)' },
  { key: 'calendar' as const, label: 'Google Calendar (read and add events)' },
  { key: 'drive' as const, label: 'Google Drive (search and read files)' },
];

function renderPage(url = '/agents/connections') {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <HelmetProvider>
      <QueryClientProvider client={qc}>
        <MemoryRouter initialEntries={[url]}>
          <ConnectionsPage />
        </MemoryRouter>
      </QueryClientProvider>
    </HelmetProvider>
  );
}

beforeEach(() => jest.resetAllMocks());

test('starts Google sign-in with the chosen services', async () => {
  mocked.list.mockResolvedValue({
    google: { configured: true, connected: false, email: null, services: [], status: null, last_error: null, connected_at: null, available_services: services },
  });
  mocked.startGoogle.mockReturnValue(new Promise(() => {}));
  renderPage();
  fireEvent.click(await screen.findByLabelText('Gmail (search, read, create drafts)'));
  fireEvent.click(screen.getByRole('button', { name: 'Connect Google' }));
  await waitFor(() => expect(mocked.startGoogle).toHaveBeenCalledWith(['calendar', 'gmail']));
});

test('shows a connection that needs reconnecting', async () => {
  mocked.list.mockResolvedValue({
    google: {
      configured: true, connected: true, email: 'a@gmail.com', services: ['calendar'], status: 'error',
      last_error: 'Google access was revoked.', connected_at: null, available_services: services,
    },
  });
  renderPage();
  expect(await screen.findByText('a@gmail.com')).toBeInTheDocument();
  expect(screen.getByText(/Google access was revoked/)).toBeInTheDocument();
  expect(screen.getByRole('button', { name: 'Reconnect' })).toBeInTheDocument();
});

test('explains when the server has no Google client', async () => {
  mocked.list.mockResolvedValue({
    google: { configured: false, connected: false, email: null, services: [], status: null, last_error: null, connected_at: null, available_services: services },
  });
  renderPage();
  expect(await screen.findByText(/aren't set up on this server/)).toBeInTheDocument();
});
