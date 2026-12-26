/**
 * RoutinesPage — scheduled agent runs delivered by email (#27).
 *
 * Create a routine from a template or from scratch, pick when it runs (in
 * the user's own time zone) and which agent runs it, test it with "Run now",
 * and see the last result.
 */

import React, { useMemo, useState } from 'react';
import { Helmet } from 'react-helmet-async';
import { Link } from 'react-router-dom';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { toast } from 'react-hot-toast';
import { ClockIcon, PencilSquareIcon, PlayIcon, PlusIcon, TrashIcon } from '@heroicons/react/24/outline';
import AgentsSubNav from '../components/agents/AgentsSubNav';
import { agentsService, Agent } from '../services/agents';
import { routinesService } from '../services/personal';
import { Routine, RoutineFrequency, RoutineInput } from '../types/personal';

const WEEKDAYS = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday'];

const browserZone = () => {
  try {
    return Intl.DateTimeFormat().resolvedOptions().timeZone || 'UTC';
  } catch {
    return 'UTC';
  }
};

export const ROUTINE_TEMPLATES: { name: string; prompt: string; frequency: RoutineFrequency; time: string }[] = [
  {
    name: 'Daily brief',
    prompt:
      'Give me a short morning brief: the 3 most important news stories from the last 24 hours about technology and my country, each in two sentences with a source link, then one useful tip for the day.',
    frequency: 'daily',
    time: '07:30',
  },
  {
    name: 'Weekly learning digest',
    prompt:
      'Find 3 good new articles or tutorials from the past week about AI tools for writers. For each, give the title, link and a two-line summary of why it is worth reading.',
    frequency: 'weekly',
    time: '09:00',
  },
  {
    name: 'Weekday job alert',
    prompt:
      'Search for new remote junior Python developer job postings from the last day. List up to 5 with company, title, link and one line on fit. Say so if there are none.',
    frequency: 'weekdays',
    time: '08:00',
  },
];

function describeSchedule(r: Routine) {
  const when =
    r.frequency === 'daily'
      ? 'Every day'
      : r.frequency === 'weekdays'
      ? 'Weekdays'
      : `Every ${WEEKDAYS[r.weekday ?? 0]}`;
  return `${when} at ${r.time_of_day} (${r.timezone})`;
}

const STATUS_TEXT: Record<string, { label: string; cls: string }> = {
  completed: { label: 'Delivered', cls: 'text-green-700 dark:text-green-400' },
  awaiting_approval: { label: 'Waiting for your approval', cls: 'text-amber-700 dark:text-amber-400' },
  skipped: { label: 'Skipped', cls: 'text-gray-600 dark:text-gray-400' },
};

interface FormState {
  name: string;
  prompt: string;
  agent_id: string;
  frequency: RoutineFrequency;
  weekday: number;
  time_of_day: string;
  timezone: string;
  delivery: 'email' | 'app';
}

const emptyForm = (): FormState => ({
  name: '',
  prompt: '',
  agent_id: '',
  frequency: 'daily',
  weekday: 0,
  time_of_day: '08:00',
  timezone: browserZone(),
  delivery: 'email',
});

const RoutineForm: React.FC<{
  initial: FormState;
  agents: Agent[];
  saving: boolean;
  onSave: (input: RoutineInput) => void;
  onCancel: () => void;
}> = ({ initial, agents, saving, onSave, onCancel }) => {
  const [form, setForm] = useState<FormState>(initial);
  const set = <K extends keyof FormState>(key: K, value: FormState[K]) => setForm((f) => ({ ...f, [key]: value }));
  const field =
    'w-full rounded-lg border border-gray-300 dark:border-gray-600 bg-white dark:bg-gray-900 px-3 py-2 text-sm';

  return (
    <form
      className="rounded-xl border border-gray-200 dark:border-gray-800 bg-white dark:bg-gray-900 p-4 space-y-3 mb-6"
      onSubmit={(e) => {
        e.preventDefault();
        onSave({
          name: form.name,
          prompt: form.prompt,
          agent_id: form.agent_id || null,
          frequency: form.frequency,
          weekday: form.frequency === 'weekly' ? form.weekday : null,
          time_of_day: form.time_of_day,
          timezone: form.timezone,
          delivery: form.delivery,
        });
      }}
    >
      <div className="grid gap-3 sm:grid-cols-2">
        <label className="text-sm">
          <span className="block mb-1 font-medium text-gray-700 dark:text-gray-200">Name</span>
          <input className={field} value={form.name} maxLength={120} onChange={(e) => set('name', e.target.value)} />
        </label>
        <label className="text-sm">
          <span className="block mb-1 font-medium text-gray-700 dark:text-gray-200">Agent</span>
          <select className={field} value={form.agent_id} onChange={(e) => set('agent_id', e.target.value)}>
            <option value="">Montlify Agent (all tools)</option>
            {agents.map((a) => (
              <option key={a.id} value={a.id}>
                {a.icon} {a.name}
              </option>
            ))}
          </select>
        </label>
      </div>
      <label className="text-sm block">
        <span className="block mb-1 font-medium text-gray-700 dark:text-gray-200">What should the agent do?</span>
        <textarea
          className={field}
          rows={4}
          maxLength={2000}
          value={form.prompt}
          onChange={(e) => set('prompt', e.target.value)}
          placeholder="e.g. Find this week's top 3 articles about…"
        />
      </label>
      <div className="grid gap-3 sm:grid-cols-4">
        <label className="text-sm">
          <span className="block mb-1 font-medium text-gray-700 dark:text-gray-200">Repeat</span>
          <select className={field} value={form.frequency} onChange={(e) => set('frequency', e.target.value as RoutineFrequency)}>
            <option value="daily">Every day</option>
            <option value="weekdays">Weekdays</option>
            <option value="weekly">Once a week</option>
          </select>
        </label>
        {form.frequency === 'weekly' && (
          <label className="text-sm">
            <span className="block mb-1 font-medium text-gray-700 dark:text-gray-200">Day</span>
            <select className={field} value={form.weekday} onChange={(e) => set('weekday', Number(e.target.value))}>
              {WEEKDAYS.map((d, i) => (
                <option key={d} value={i}>
                  {d}
                </option>
              ))}
            </select>
          </label>
        )}
        <label className="text-sm">
          <span className="block mb-1 font-medium text-gray-700 dark:text-gray-200">Time</span>
          <input className={field} type="time" value={form.time_of_day} onChange={(e) => set('time_of_day', e.target.value)} />
        </label>
        <label className="text-sm">
          <span className="block mb-1 font-medium text-gray-700 dark:text-gray-200">Time zone</span>
          <input className={field} value={form.timezone} onChange={(e) => set('timezone', e.target.value)} />
        </label>
      </div>
      <fieldset className="text-sm flex flex-wrap gap-4">
        <legend className="sr-only">Delivery</legend>
        <label className="inline-flex items-center gap-1.5">
          <input type="radio" checked={form.delivery === 'email'} onChange={() => set('delivery', 'email')} /> Email me the
          result
        </label>
        <label className="inline-flex items-center gap-1.5">
          <input type="radio" checked={form.delivery === 'app'} onChange={() => set('delivery', 'app')} /> Only save it in
          my chats
        </label>
      </fieldset>
      <div className="flex gap-2">
        <button type="submit" className="btn btn-primary" disabled={saving || !form.name.trim() || !form.prompt.trim()}>
          {saving ? 'Saving…' : 'Save routine'}
        </button>
        <button type="button" className="btn btn-secondary" onClick={onCancel}>
          Cancel
        </button>
      </div>
    </form>
  );
};

const RoutinesPage: React.FC = () => {
  const queryClient = useQueryClient();
  const [editing, setEditing] = useState<{ id: string | null; form: FormState } | null>(null);

  const listQ = useQuery({ queryKey: ['routines'], queryFn: routinesService.list });
  const agentsQ = useQuery({
    queryKey: ['agents'],
    queryFn: async () => {
      const r = await agentsService.listAgents();
      return (Array.isArray(r) ? r : (r as any).results || []) as Agent[];
    },
    staleTime: 30_000,
  });
  const refresh = () => queryClient.invalidateQueries({ queryKey: ['routines'] });
  const err = (e: any, fallback: string) => toast.error(e?.response?.data?.detail || fallback);

  const save = useMutation({
    mutationFn: ({ id, input }: { id: string | null; input: RoutineInput }) =>
      id ? routinesService.update(id, input) : routinesService.create(input),
    onSuccess: () => {
      setEditing(null);
      refresh();
      toast.success('Routine saved');
    },
    onError: (e) => err(e, 'Could not save the routine'),
  });
  const toggle = useMutation({
    mutationFn: (r: Routine) => routinesService.update(r.id, { enabled: !r.enabled }),
    onSuccess: refresh,
    onError: (e) => err(e, 'Could not update'),
  });
  const remove = useMutation({
    mutationFn: (id: string) => routinesService.remove(id),
    onSuccess: refresh,
  });
  const runNow = useMutation({
    mutationFn: (id: string) => routinesService.runNow(id),
    onSuccess: (res) => {
      refresh();
      if (res.status === 'completed') toast.success(res.emailed ? 'Done. Check your email.' : 'Done. Saved in your chats.');
      else if (res.status === 'awaiting_approval') toast('It needs your approval. Open the chat to continue.');
      else toast.error(res.reason || res.routine.last_error || 'The run did not finish');
    },
    onError: (e) => err(e, 'Run failed'),
  });

  const data = listQ.data;
  const items = data?.results || [];
  const full = data?.limit != null && data.count >= data.limit;
  const agents = useMemo(() => agentsQ.data || [], [agentsQ.data]);

  const startNew = (template?: (typeof ROUTINE_TEMPLATES)[number]) =>
    setEditing({
      id: null,
      form: template
        ? { ...emptyForm(), name: template.name, prompt: template.prompt, frequency: template.frequency, time_of_day: template.time }
        : emptyForm(),
    });

  return (
    <div className="mx-auto max-w-5xl px-4 sm:px-6 lg:px-8 py-8">
      <Helmet>
        <title>Routines · Montlify</title>
      </Helmet>
      <AgentsSubNav />

      <div className="flex flex-col gap-4 sm:flex-row sm:items-start sm:justify-between mb-6">
        <div>
          <h1 className="text-2xl font-bold text-gray-900 dark:text-white flex items-center gap-2">
            <ClockIcon className="h-7 w-7 text-primary-600" />
            Routines
          </h1>
          <p className="mt-1 text-sm text-gray-600 dark:text-gray-400 max-w-xl">
            An agent runs your instructions on a schedule and emails you the result. Runs use your
            normal monthly budget, and anything risky still waits for your approval. Times can be up
            to about 15 minutes late.
          </p>
        </div>
        <button className="btn btn-primary inline-flex items-center gap-1.5" disabled={full} onClick={() => startNew()}>
          <PlusIcon className="h-4 w-4" /> New routine
        </button>
      </div>

      {editing && (
        <RoutineForm
          key={editing.id || 'new'}
          initial={editing.form}
          agents={agents}
          saving={save.isPending}
          onCancel={() => setEditing(null)}
          onSave={(input) => save.mutate({ id: editing.id, input })}
        />
      )}

      {!editing && items.length === 0 && !listQ.isLoading && (
        <div className="grid gap-3 sm:grid-cols-3 mb-6">
          {ROUTINE_TEMPLATES.map((t) => (
            <button
              key={t.name}
              onClick={() => startNew(t)}
              className="text-left rounded-xl border border-gray-200 dark:border-gray-800 bg-white dark:bg-gray-900 p-4 hover:border-primary-400"
            >
              <p className="font-medium text-gray-900 dark:text-white">{t.name}</p>
              <p className="mt-1 text-xs text-gray-500 dark:text-gray-400 line-clamp-3">{t.prompt}</p>
            </button>
          ))}
        </div>
      )}

      {listQ.isLoading ? (
        <p className="text-sm text-gray-500">Loading…</p>
      ) : listQ.isError ? (
        <p className="text-sm text-red-600">Could not load your routines.</p>
      ) : (
        <ul className="space-y-3">
          {items.map((r) => {
            const status = r.last_status ? STATUS_TEXT[r.last_status] || { label: 'Failed', cls: 'text-red-600' } : null;
            return (
              <li key={r.id} className="rounded-xl border border-gray-200 dark:border-gray-800 bg-white dark:bg-gray-900 p-4">
                <div className="flex items-start gap-3">
                  <div className="min-w-0 flex-1">
                    <p className="font-medium text-gray-900 dark:text-white">
                      {r.name}
                      {r.agent_name && <span className="ml-2 text-xs text-gray-500">· {r.agent_name}</span>}
                    </p>
                    <p className="text-xs text-gray-500 dark:text-gray-400">
                      {describeSchedule(r)} · {r.delivery === 'email' ? 'email' : 'chat only'}
                      {r.enabled && r.next_run_at && ` · next ${new Date(r.next_run_at).toLocaleString()}`}
                    </p>
                    {status && (
                      <p className={`mt-1 text-xs ${status.cls}`}>
                        Last run: {status.label}
                        {r.last_run_at && ` · ${new Date(r.last_run_at).toLocaleString()}`}
                        {r.last_conversation_id && (
                          <>
                            {' · '}
                            <Link to={`/chat?c=${r.last_conversation_id}`} className="underline">
                              open chat
                            </Link>
                          </>
                        )}
                      </p>
                    )}
                    {r.last_error && r.last_status !== 'completed' && (
                      <p className="mt-1 text-xs text-red-600 dark:text-red-400">{r.last_error}</p>
                    )}
                  </div>
                  <label className="inline-flex items-center gap-1.5 text-xs text-gray-600 dark:text-gray-300">
                    <input type="checkbox" checked={r.enabled} onChange={() => toggle.mutate(r)} aria-label={`Enable ${r.name}`} />
                    On
                  </label>
                  <button
                    aria-label={`Run ${r.name} now`}
                    title="Run now"
                    disabled={runNow.isPending}
                    onClick={() => runNow.mutate(r.id)}
                    className="p-1.5 text-gray-400 hover:text-primary-600"
                  >
                    <PlayIcon className={`h-4 w-4 ${runNow.isPending && runNow.variables === r.id ? 'animate-pulse' : ''}`} />
                  </button>
                  <button
                    aria-label={`Edit ${r.name}`}
                    onClick={() =>
                      setEditing({
                        id: r.id,
                        form: {
                          name: r.name,
                          prompt: r.prompt,
                          agent_id: r.agent_id || '',
                          frequency: r.frequency,
                          weekday: r.weekday ?? 0,
                          time_of_day: r.time_of_day,
                          timezone: r.timezone,
                          delivery: r.delivery,
                        },
                      })
                    }
                    className="p-1.5 text-gray-400 hover:text-gray-700 dark:hover:text-gray-200"
                  >
                    <PencilSquareIcon className="h-4 w-4" />
                  </button>
                  <button
                    aria-label={`Delete ${r.name}`}
                    onClick={() => {
                      if (window.confirm(`Delete “${r.name}”?`)) remove.mutate(r.id);
                    }}
                    className="p-1.5 text-gray-400 hover:text-red-600"
                  >
                    <TrashIcon className="h-4 w-4" />
                  </button>
                </div>
              </li>
            );
          })}
        </ul>
      )}

      {data && (
        <p className="mt-4 text-xs text-gray-500 dark:text-gray-400">
          {data.count}
          {data.limit != null ? ` / ${data.limit}` : ''} routines on your plan
        </p>
      )}
    </div>
  );
};

export default RoutinesPage;
