import React from 'react';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { HelmetProvider } from 'react-helmet-async';
import MyFilesPage from '../pages/MyFilesPage';
import { filesService } from '../services/personal';

jest.mock('../services/personal', () => ({
  filesService: {
    list: jest.fn(),
    upload: jest.fn(),
    addUrl: jest.fn(),
    addText: jest.fn(),
    rename: jest.fn(),
    remove: jest.fn(),
    search: jest.fn(),
  },
  memoryService: {},
}));

const mocked = filesService as jest.Mocked<typeof filesService>;
const usage = { documents: 1, chunks: 3, max_documents: 10, max_chunks: 400, max_upload_mb: 10, semantic_search: false };
const file = {
  id: 'f1', title: 'NUR-301 syllabus', source_type: 'upload' as const, source_url: null, filename: 'syllabus.pdf',
  mime_type: 'application/pdf', size_bytes: 20480, page_count: 3, char_count: 900, chunk_count: 3,
  semantic: false, status: 'ready' as const, created_at: null,
};

function renderPage() {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <HelmetProvider>
      <QueryClientProvider client={qc}>
        <MemoryRouter>
          <MyFilesPage />
        </MemoryRouter>
      </QueryClientProvider>
    </HelmetProvider>
  );
}

beforeEach(() => jest.resetAllMocks());

test('lists files, uploads one and shows search results with page citations', async () => {
  mocked.list.mockResolvedValue({ usage, results: [file] });
  mocked.upload.mockResolvedValue({ ...file, id: 'f2', title: 'notes' });
  mocked.search.mockResolvedValue({
    query: 'midterm',
    results: [{ document_id: 'f1', title: 'NUR-301 syllabus', page: 2, cite_as: 'NUR-301 syllabus, p. 2', source_url: null, text: 'Midterm is 30 percent.', score: 0.03 }],
  });
  renderPage();

  expect(await screen.findByText('NUR-301 syllabus')).toBeInTheDocument();
  expect(screen.getByText(/1 \/ 10 files/)).toBeInTheDocument();

  const upload = new File(['hello'], 'notes.txt', { type: 'text/plain' });
  fireEvent.change(screen.getByTestId('file-input'), { target: { files: [upload] } });
  await waitFor(() => expect(mocked.upload).toHaveBeenCalledWith(upload));

  fireEvent.change(screen.getByLabelText('Search my files'), { target: { value: 'midterm' } });
  fireEvent.click(screen.getByRole('button', { name: /Search/ }));
  expect(await screen.findByText('NUR-301 syllabus, p. 2')).toBeInTheDocument();
});

test('empty state', async () => {
  mocked.list.mockResolvedValue({ usage: { ...usage, documents: 0, chunks: 0 }, results: [] });
  renderPage();
  expect(await screen.findByText(/No files yet/)).toBeInTheDocument();
});
