/**
 * MemoryPage — "What Montlify remembers" (#23).
 *
 * Lists every saved fact, grouped by category, with edit, delete, add, an
 * on/off switch, export/import as JSON and "delete all". Facts saved by an
 * agent link back to the chat they came from.
 */

import React, { useRef, useState } from 'react';
import { Helmet } from 'react-helmet-async';
import { Link } from 'react-router-dom';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { toast } from 'react-hot-toast';
import {
  ArrowDownTrayIcon,
  ArrowUpTrayIcon,
  LightBulbIcon,
  PencilSquareIcon,
  TrashIcon,
} from '@heroicons/react/24/outline';
import AgentsSubNav from '../components/agents/AgentsSubNav';
import { memoryService } from '../services/personal';
import { MemoryCategory, MemoryExport, MemoryFact } from '../types/personal';

const CATEGORY_LABELS: Record<MemoryCategory, string> = {
  preference: 'Preferences',
  about_me: 'About me',
  work: 'Work and projects',
  other: 'Other',
};
const CATEGORY_ORDER: MemoryCategory[] = ['preference', 'about_me', 'work', 'other'];

const errorText = (e: any, fallback: string) => e?.response?.data?.detail || fallback;

const FactRow: React.FC<{ fact: MemoryFact; onChanged: () => void }> = ({ fact, onChanged }) => {
  const [editing, setEditing] = useState(false);
  const [text, setText] = useState(fact.text);
  const [category, setCategory] = useState<MemoryCategory>(fact.category);

  const save = useMutation({
    mutationFn: () => memoryService.update(fact.id, { text, category }),
    onSuccess: () => {
      setEditing(false);
      onChanged();
    },
    onError: (e) => toast.error(errorText(e, 'Could not save')),
  });
  const remove = useMutation({
    mutationFn: () => memoryService.remove(fact.id),
    onSuccess: onChanged,
    onError: (e) => toast.error(errorText(e, 'Could not delete')),
  });

  if (editing) {
    return (
      <li className="py-3 flex flex-col gap-2 sm:flex-row sm:items-center">
        <input
          aria-label="Memory text"
          value={text}
          maxLength={300}
          onChange={(e) => setText(e.target.value)}
          className="flex-1 rounded-lg border border-gray-300 dark:border-gray-600 bg-white dark:bg-gray-900 px-3 py-1.5 text-sm"
        />
        <select
          aria-label="Category"
          value={category}
          onChange={(e) => setCategory(e.target.value as MemoryCategory)}
          className="rounded-lg border border-gray-300 dark:border-gray-600 bg-white dark:bg-gray-900 px-2 py-1.5 text-sm"
        >
          {CATEGORY_ORDER.map((c) => (
            <option key={c} value={c}>
              {CATEGORY_LABELS[c]}
            </option>
          ))}
        </select>
        <div className="flex gap-2">
          <button className="btn btn-primary text-sm" disabled={save.isPending} onClick={() => save.mutate()}>
            Save
          </button>
          <button className="btn btn-secondary text-sm" onClick={() => setEditing(false)}>
            Cancel
          </button>
        </div>
      </li>
    );
  }

  return (
    <li className="py-3 flex items-start gap-3 group">
      <div className="flex-1 min-w-0">
        <p className="text-sm text-gray-900 dark:text-gray-100 break-words">{fact.text}</p>
        <p className="mt-0.5 text-xs text-gray-500 dark:text-gray-400">
          {fact.source === 'agent' ? (
            fact.conversation_id ? (
              <Link to={`/chat?c=${fact.conversation_id}`} className="hover:underline">
                Saved by an agent in a chat
              </Link>
            ) : (
              'Saved by an agent'
            )
          ) : fact.source === 'import' ? (
            'Imported'
          ) : (
            'Added by you'
          )}
          {fact.updated_at && ` · ${new Date(fact.updated_at).toLocaleDateString()}`}
        </p>
      </div>
      <button
        aria-label={`Edit "${fact.text}"`}
        onClick={() => setEditing(true)}
        className="p-1.5 rounded text-gray-400 hover:text-gray-700 dark:hover:text-gray-200"
      >
        <PencilSquareIcon className="h-4 w-4" />
      </button>
      <button
        aria-label={`Delete "${fact.text}"`}
        onClick={() => remove.mutate()}
        disabled={remove.isPending}
        className="p-1.5 rounded text-gray-400 hover:text-red-600"
      >
        <TrashIcon className="h-4 w-4" />
      </button>
    </li>
  );
};

const MemoryPage: React.FC = () => {
  const queryClient = useQueryClient();
  const fileInput = useRef<HTMLInputElement>(null);
  const [newText, setNewText] = useState('');
  const [newCategory, setNewCategory] = useState<MemoryCategory>('preference');

  const listQ = useQuery({ queryKey: ['memory'], queryFn: memoryService.list });
  const refresh = () => queryClient.invalidateQueries({ queryKey: ['memory'] });

  const add = useMutation({
    mutationFn: () => memoryService.add(newText, newCategory),
    onSuccess: (res) => {
      setNewText('');
      if (res.action === 'unchanged') toast('Already saved');
      refresh();
    },
    onError: (e) => toast.error(errorText(e, 'Could not save')),
  });
  const toggle = useMutation({
    mutationFn: (enabled: boolean) => memoryService.setEnabled(enabled),
    onSuccess: refresh,
  });
  const clear = useMutation({
    mutationFn: memoryService.clear,
    onSuccess: (res) => {
      toast.success(`Deleted ${res.deleted} memories`);
      refresh();
    },
  });

  const exportAll = async () => {
    try {
      const data = await memoryService.exportAll();
      const blob = new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' });
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = 'montlify-memory.json';
      a.click();
      URL.revokeObjectURL(url);
    } catch (e) {
      toast.error(errorText(e, 'Could not export'));
    }
  };

  const importFile = async (file: File) => {
    try {
      const parsed = JSON.parse(await file.text()) as MemoryExport | string[];
      const res = await memoryService.importFacts(parsed);
      toast.success(`Imported ${res.created} memories${res.skipped ? `, skipped ${res.skipped}` : ''}`);
      refresh();
    } catch (e) {
      toast.error(errorText(e, 'That file is not a Montlify memory export'));
    }
  };

  const data = listQ.data;
  const facts = data?.results || [];
  const full = data?.limit != null && data.count >= data.limit;

  return (
    <div className="mx-auto max-w-4xl px-4 sm:px-6 lg:px-8 py-8">
      <Helmet>
        <title>Memory · Montlify</title>
      </Helmet>
      <AgentsSubNav />

      <div className="flex flex-col gap-4 sm:flex-row sm:items-start sm:justify-between mb-6">
        <div>
          <h1 className="text-2xl font-bold text-gray-900 dark:text-white flex items-center gap-2">
            <LightBulbIcon className="h-7 w-7 text-primary-600" />
            What Montlify remembers
          </h1>
          <p className="mt-1 text-sm text-gray-600 dark:text-gray-400 max-w-xl">
            Agents use these facts to personalise answers. They are only saved when you add them
            here or an agent saves one in a chat (you'll see it happen). Incognito chats never use
            or add memories.
          </p>
        </div>
        <label className="inline-flex items-center gap-2 text-sm font-medium text-gray-700 dark:text-gray-200">
          <input
            type="checkbox"
            className="h-4 w-4 rounded"
            checked={data?.enabled ?? true}
            disabled={!data || toggle.isPending}
            onChange={(e) => toggle.mutate(e.target.checked)}
          />
          Memory on
        </label>
      </div>

      {data && !data.enabled && (
        <div className="mb-4 rounded-lg bg-amber-50 dark:bg-amber-900/20 border border-amber-200 dark:border-amber-800 px-4 py-3 text-sm text-amber-800 dark:text-amber-200">
          Memory is off. Agents won't see or save memories until you turn it back on. Your saved
          memories are kept.
        </div>
      )}

      <form
        className="mb-6 flex flex-col gap-2 sm:flex-row"
        onSubmit={(e) => {
          e.preventDefault();
          if (newText.trim()) add.mutate();
        }}
      >
        <input
          aria-label="New memory"
          value={newText}
          maxLength={300}
          onChange={(e) => setNewText(e.target.value)}
          placeholder="e.g. I prefer short answers with bullet points"
          className="flex-1 rounded-lg border border-gray-300 dark:border-gray-600 bg-white dark:bg-gray-900 px-3 py-2 text-sm"
        />
        <select
          aria-label="New memory category"
          value={newCategory}
          onChange={(e) => setNewCategory(e.target.value as MemoryCategory)}
          className="rounded-lg border border-gray-300 dark:border-gray-600 bg-white dark:bg-gray-900 px-2 py-2 text-sm"
        >
          {CATEGORY_ORDER.map((c) => (
            <option key={c} value={c}>
              {CATEGORY_LABELS[c]}
            </option>
          ))}
        </select>
        <button type="submit" className="btn btn-primary" disabled={!newText.trim() || add.isPending || full}>
          Add
        </button>
      </form>

      {listQ.isLoading ? (
        <p className="text-sm text-gray-500">Loading…</p>
      ) : listQ.isError ? (
        <p className="text-sm text-red-600">Could not load your memories.</p>
      ) : facts.length === 0 ? (
        <p className="text-sm text-gray-500 dark:text-gray-400">
          Nothing saved yet. Tell an agent “remember that…” or add a fact above.
        </p>
      ) : (
        <div className="space-y-6">
          {CATEGORY_ORDER.map((cat) => {
            const items = facts.filter((f) => f.category === cat);
            if (!items.length) return null;
            return (
              <section key={cat}>
                <h2 className="text-xs font-semibold uppercase tracking-wide text-gray-500 dark:text-gray-400">
                  {CATEGORY_LABELS[cat]}
                </h2>
                <ul className="divide-y divide-gray-100 dark:divide-gray-800">
                  {items.map((f) => (
                    <FactRow key={f.id} fact={f} onChanged={refresh} />
                  ))}
                </ul>
              </section>
            );
          })}
        </div>
      )}

      <div className="mt-8 pt-4 border-t border-gray-200 dark:border-gray-800 flex flex-wrap items-center gap-3 text-sm">
        {data && (
          <span className="text-gray-500 dark:text-gray-400 mr-auto">
            {data.count}
            {data.limit != null ? ` / ${data.limit}` : ''} memories
          </span>
        )}
        <button onClick={exportAll} className="btn btn-secondary inline-flex items-center gap-1.5">
          <ArrowDownTrayIcon className="h-4 w-4" /> Export
        </button>
        <button onClick={() => fileInput.current?.click()} className="btn btn-secondary inline-flex items-center gap-1.5">
          <ArrowUpTrayIcon className="h-4 w-4" /> Import
        </button>
        <input
          ref={fileInput}
          type="file"
          accept="application/json,.json"
          className="hidden"
          onChange={(e) => {
            const file = e.target.files?.[0];
            if (file) importFile(file);
            e.target.value = '';
          }}
        />
        <button
          disabled={!facts.length || clear.isPending}
          onClick={() => {
            if (window.confirm('Delete all memories? This cannot be undone.')) clear.mutate();
          }}
          className="btn inline-flex items-center gap-1.5 text-red-600 border border-red-200 dark:border-red-800 hover:bg-red-50 dark:hover:bg-red-900/20"
        >
          <TrashIcon className="h-4 w-4" /> Delete all
        </button>
      </div>
    </div>
  );
};

export default MemoryPage;
