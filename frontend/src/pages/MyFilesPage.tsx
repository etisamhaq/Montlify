/**
 * MyFilesPage — the user's document library for agents (#25).
 *
 * Upload files, save a web page or paste a note; agents can then search them
 * with `search_my_files` and cite pages. A "Try a search" box shows exactly
 * what an agent would get back.
 */

import React, { useRef, useState } from 'react';
import { Helmet } from 'react-helmet-async';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { toast } from 'react-hot-toast';
import {
  ArrowUpTrayIcon,
  DocumentTextIcon,
  FolderOpenIcon,
  GlobeAltIcon,
  MagnifyingGlassIcon,
  PencilIcon,
  TrashIcon,
} from '@heroicons/react/24/outline';
import AgentsSubNav from '../components/agents/AgentsSubNav';
import { filesService } from '../services/personal';
import { FileSearchHit, MyFile } from '../types/personal';

const ACCEPT = '.pdf,.docx,.txt,.md,.markdown,.csv,.json,.html,.htm';
const errorText = (e: any, fallback: string) => e?.response?.data?.detail || fallback;

function formatSize(bytes: number) {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${Math.round(bytes / 1024)} KB`;
  return `${(bytes / 1024 / 1024).toFixed(1)} MB`;
}

const FileIcon: React.FC<{ file: MyFile }> = ({ file }) =>
  file.source_type === 'url' ? (
    <GlobeAltIcon className="h-5 w-5 text-sky-600" />
  ) : (
    <DocumentTextIcon className="h-5 w-5 text-primary-600" />
  );

const MyFilesPage: React.FC = () => {
  const queryClient = useQueryClient();
  const fileInput = useRef<HTMLInputElement>(null);
  const [mode, setMode] = useState<'url' | 'text' | null>(null);
  const [url, setUrl] = useState('');
  const [noteTitle, setNoteTitle] = useState('');
  const [noteText, setNoteText] = useState('');
  const [query, setQuery] = useState('');
  const [hits, setHits] = useState<FileSearchHit[] | null>(null);

  const listQ = useQuery({ queryKey: ['my-files'], queryFn: filesService.list });
  const refresh = () => queryClient.invalidateQueries({ queryKey: ['my-files'] });
  const added = (f: MyFile) => {
    toast.success(`Added “${f.title}”`);
    refresh();
  };

  const upload = useMutation({
    mutationFn: (file: File) => filesService.upload(file),
    onSuccess: added,
    onError: (e) => toast.error(errorText(e, 'Upload failed')),
  });
  const addUrl = useMutation({
    mutationFn: () => filesService.addUrl(url.trim()),
    onSuccess: (f) => {
      setUrl('');
      setMode(null);
      added(f);
    },
    onError: (e) => toast.error(errorText(e, 'Could not save that page')),
  });
  const addText = useMutation({
    mutationFn: () => filesService.addText(noteTitle, noteText),
    onSuccess: (f) => {
      setNoteTitle('');
      setNoteText('');
      setMode(null);
      added(f);
    },
    onError: (e) => toast.error(errorText(e, 'Could not save the note')),
  });
  const remove = useMutation({
    mutationFn: (id: string) => filesService.remove(id),
    onSuccess: refresh,
    onError: (e) => toast.error(errorText(e, 'Could not delete')),
  });
  const rename = useMutation({
    mutationFn: ({ id, title }: { id: string; title: string }) => filesService.rename(id, title),
    onSuccess: refresh,
  });
  const search = useMutation({
    mutationFn: () => filesService.search(query.trim()),
    onSuccess: (res) => setHits(res.results),
    onError: (e) => toast.error(errorText(e, 'Search failed')),
  });

  const usage = listQ.data?.usage;
  const docs = listQ.data?.results || [];
  const busy = upload.isPending || addUrl.isPending || addText.isPending;

  return (
    <div className="mx-auto max-w-5xl px-4 sm:px-6 lg:px-8 py-8">
      <Helmet>
        <title>My Files · Montlify</title>
      </Helmet>
      <AgentsSubNav />

      <div className="flex flex-col gap-4 sm:flex-row sm:items-start sm:justify-between mb-6">
        <div>
          <h1 className="text-2xl font-bold text-gray-900 dark:text-white flex items-center gap-2">
            <FolderOpenIcon className="h-7 w-7 text-primary-600" />
            My Files
          </h1>
          <p className="mt-1 text-sm text-gray-600 dark:text-gray-400 max-w-xl">
            Add notes, PDFs and web pages. Any agent can then answer from them and cite the page,
            e.g. “What does my syllabus say about late submissions?”
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          <button
            className="btn btn-primary inline-flex items-center gap-1.5"
            disabled={busy}
            onClick={() => fileInput.current?.click()}
          >
            <ArrowUpTrayIcon className="h-4 w-4" /> {upload.isPending ? 'Reading…' : 'Upload'}
          </button>
          <button className="btn btn-secondary" disabled={busy} onClick={() => setMode(mode === 'url' ? null : 'url')}>
            Add web page
          </button>
          <button className="btn btn-secondary" disabled={busy} onClick={() => setMode(mode === 'text' ? null : 'text')}>
            Paste text
          </button>
          <input
            ref={fileInput}
            type="file"
            accept={ACCEPT}
            className="hidden"
            data-testid="file-input"
            onChange={(e) => {
              const file = e.target.files?.[0];
              if (file) upload.mutate(file);
              e.target.value = '';
            }}
          />
        </div>
      </div>

      {mode === 'url' && (
        <form
          className="mb-6 flex gap-2"
          onSubmit={(e) => {
            e.preventDefault();
            if (url.trim()) addUrl.mutate();
          }}
        >
          <input
            aria-label="Web page URL"
            type="url"
            value={url}
            onChange={(e) => setUrl(e.target.value)}
            placeholder="https://…"
            className="flex-1 rounded-lg border border-gray-300 dark:border-gray-600 bg-white dark:bg-gray-900 px-3 py-2 text-sm"
          />
          <button className="btn btn-primary" disabled={addUrl.isPending}>
            {addUrl.isPending ? 'Saving…' : 'Save page'}
          </button>
        </form>
      )}
      {mode === 'text' && (
        <form
          className="mb-6 space-y-2"
          onSubmit={(e) => {
            e.preventDefault();
            if (noteText.trim()) addText.mutate();
          }}
        >
          <input
            aria-label="Note title"
            value={noteTitle}
            onChange={(e) => setNoteTitle(e.target.value)}
            placeholder="Title"
            className="w-full rounded-lg border border-gray-300 dark:border-gray-600 bg-white dark:bg-gray-900 px-3 py-2 text-sm"
          />
          <textarea
            aria-label="Note text"
            value={noteText}
            onChange={(e) => setNoteText(e.target.value)}
            rows={6}
            placeholder="Paste text…"
            className="w-full rounded-lg border border-gray-300 dark:border-gray-600 bg-white dark:bg-gray-900 px-3 py-2 text-sm"
          />
          <button className="btn btn-primary" disabled={addText.isPending || !noteText.trim()}>
            Save note
          </button>
        </form>
      )}

      {usage && (
        <p className="mb-3 text-xs text-gray-500 dark:text-gray-400">
          {usage.documents}
          {usage.max_documents != null ? ` / ${usage.max_documents}` : ''} files ·{' '}
          {usage.chunks}
          {usage.max_chunks != null ? ` / ${usage.max_chunks}` : ''} passages · up to {usage.max_upload_mb} MB per
          file · {usage.semantic_search ? 'keyword + meaning search' : 'keyword search'}
        </p>
      )}

      {listQ.isLoading ? (
        <p className="text-sm text-gray-500">Loading…</p>
      ) : listQ.isError ? (
        <p className="text-sm text-red-600">Could not load your files.</p>
      ) : docs.length === 0 ? (
        <div className="rounded-xl border-2 border-dashed border-gray-300 dark:border-gray-700 p-10 text-center text-sm text-gray-500 dark:text-gray-400">
          No files yet. Upload a PDF, Word document, text or Markdown file, or save a web page.
        </div>
      ) : (
        <ul className="divide-y divide-gray-100 dark:divide-gray-800 rounded-xl border border-gray-200 dark:border-gray-800 bg-white dark:bg-gray-900">
          {docs.map((f) => (
            <li key={f.id} className="flex items-center gap-3 px-4 py-3">
              <FileIcon file={f} />
              <div className="min-w-0 flex-1">
                <p className="text-sm font-medium text-gray-900 dark:text-white truncate">{f.title}</p>
                <p className="text-xs text-gray-500 dark:text-gray-400 truncate">
                  {f.source_type === 'url' && f.source_url ? (
                    <a href={f.source_url} target="_blank" rel="noopener noreferrer nofollow" className="hover:underline">
                      {new URL(f.source_url).host}
                    </a>
                  ) : (
                    f.filename || 'Note'
                  )}
                  {f.page_count ? ` · ${f.page_count} pages` : ''} · {formatSize(f.size_bytes)}
                  {f.created_at ? ` · ${new Date(f.created_at).toLocaleDateString()}` : ''}
                </p>
              </div>
              <button
                aria-label={`Rename ${f.title}`}
                className="p-1.5 text-gray-400 hover:text-gray-700 dark:hover:text-gray-200"
                onClick={() => {
                  const title = window.prompt('Rename file', f.title);
                  if (title && title.trim() && title !== f.title) rename.mutate({ id: f.id, title });
                }}
              >
                <PencilIcon className="h-4 w-4" />
              </button>
              <button
                aria-label={`Delete ${f.title}`}
                className="p-1.5 text-gray-400 hover:text-red-600"
                onClick={() => {
                  if (window.confirm(`Delete “${f.title}”?`)) remove.mutate(f.id);
                }}
              >
                <TrashIcon className="h-4 w-4" />
              </button>
            </li>
          ))}
        </ul>
      )}

      {docs.length > 0 && (
        <section className="mt-8">
          <h2 className="text-sm font-semibold text-gray-900 dark:text-white mb-2">Try a search</h2>
          <form
            className="flex gap-2"
            onSubmit={(e) => {
              e.preventDefault();
              if (query.trim()) search.mutate();
            }}
          >
            <input
              aria-label="Search my files"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="What an agent would look up…"
              className="flex-1 rounded-lg border border-gray-300 dark:border-gray-600 bg-white dark:bg-gray-900 px-3 py-2 text-sm"
            />
            <button className="btn btn-secondary inline-flex items-center gap-1.5" disabled={search.isPending}>
              <MagnifyingGlassIcon className="h-4 w-4" /> Search
            </button>
          </form>
          {hits && (
            <ol className="mt-3 space-y-2">
              {hits.length === 0 && <li className="text-sm text-gray-500">No matching passages.</li>}
              {hits.map((h, i) => (
                <li key={`${h.document_id}-${i}`} className="rounded-lg bg-gray-50 dark:bg-gray-800/60 p-3">
                  <p className="text-xs font-semibold text-primary-700 dark:text-primary-300">{h.cite_as}</p>
                  <p className="mt-1 text-sm text-gray-700 dark:text-gray-300 line-clamp-4 whitespace-pre-line">
                    {h.text}
                  </p>
                </li>
              ))}
            </ol>
          )}
        </section>
      )}
    </div>
  );
};

export default MyFilesPage;
