/**
 * RunTrace — step-by-step view of what an agent run did.
 *
 * For each run in the conversation: every model call (provider, model,
 * tokens, cost, time, which tools it asked for) and every tool call
 * (arguments, result, time, errors), plus approvals, taint (outside content
 * read) and resumes. Lets users see why an answer came out the way it did.
 */

import React, { useEffect, useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { XMarkIcon } from '@heroicons/react/24/outline';
import { agentsService, AgentRun, AgentRunStep } from '../../services/agents';

const ms = (n?: number) => (n == null ? '' : n >= 1000 ? `${(n / 1000).toFixed(1)}s` : `${n}ms`);

const Json: React.FC<{ value: any }> = ({ value }) => (
  <pre className="mt-1 max-h-48 overflow-auto rounded bg-gray-50 dark:bg-gray-950 p-2 text-[11px] leading-snug whitespace-pre-wrap break-words">
    {typeof value === 'string' ? value : JSON.stringify(value, null, 2)}
  </pre>
);

const StepRow: React.FC<{ step: AgentRunStep }> = ({ step }) => {
  const [open, setOpen] = useState(false);
  const p = step.payload || {};
  if (step.kind === 'llm') {
    return (
      <li className="py-2">
        <div className="flex items-baseline gap-2 text-xs">
          <span className="font-semibold text-primary-700 dark:text-primary-300">Model call</span>
          <span className="text-gray-500 dark:text-gray-400 truncate">
            {[p.provider, p.model].filter(Boolean).join(' · ')}
          </span>
          <span className="ml-auto text-gray-500 dark:text-gray-400 whitespace-nowrap">
            {ms(step.duration_ms)} · {(p.prompt_tokens || 0) + (p.completion_tokens || 0)} tok · ${Number(p.cost_usd || 0).toFixed(5)}
          </span>
        </div>
        <p className="text-[11px] text-gray-600 dark:text-gray-400">
          {p.tool_names?.length ? `Asked for: ${p.tool_names.join(', ')}` : 'Wrote the answer'}
          {p.forced_final ? ' · budget cap: forced final answer' : ''}
        </p>
      </li>
    );
  }
  const flags = [
    p.invalid && 'invalid arguments',
    p.executed === false && !p.invalid && 'not run',
    step.is_error && 'error',
  ].filter(Boolean);
  return (
    <li className="py-2">
      <button className="w-full flex items-baseline gap-2 text-xs text-left" onClick={() => setOpen((v) => !v)} aria-expanded={open}>
        <span className="font-semibold text-gray-800 dark:text-gray-200">Tool</span>
        <code className="truncate">{step.tool_name}</code>
        {flags.length > 0 && <span className="text-red-600 dark:text-red-400">{flags.join(', ')}</span>}
        <span className="ml-auto text-gray-500 dark:text-gray-400">{ms(step.duration_ms)}</span>
      </button>
      {open && (
        <div className="text-[11px]">
          <span className="text-gray-500">Arguments</span>
          <Json value={p.arguments} />
          <span className="text-gray-500">Result</span>
          <Json value={p.result} />
        </div>
      )}
    </li>
  );
};

const RunTraceBody: React.FC<{ runId: string }> = ({ runId }) => {
  const runQ = useQuery({ queryKey: ['agent-run', runId], queryFn: () => agentsService.getRun(runId) });
  const run = runQ.data;
  if (runQ.isLoading) return <p className="text-sm text-gray-500">Loading…</p>;
  if (!run) return <p className="text-sm text-red-600">Could not load this run.</p>;
  const steps = [...(run.steps || [])].sort((a, b) => a.index - b.index);
  return (
    <div className="space-y-3">
      <div className="text-xs text-gray-600 dark:text-gray-400 space-y-0.5">
        <p>
          <span className="font-medium text-gray-900 dark:text-white">{run.status}</span> ·{' '}
          {run.total_prompt_tokens + run.total_completion_tokens} tokens · ${Number(run.total_cost_usd || 0).toFixed(5)}
          {run.finished_at && ` · ${ms(new Date(run.finished_at).getTime() - new Date(run.started_at).getTime())}`}
        </p>
        {run.tainted && (
          <p className="text-amber-700 dark:text-amber-400">
            Read outside content ({(run.taint_sources || []).join(', ')}): writes and sends needed approval after that.
          </p>
        )}
        {!!run.resume_count && <p>Resumed {run.resume_count}× after an interruption.</p>}
        {run.error_message && <p className="text-red-600 dark:text-red-400">{run.error_message}</p>}
      </div>
      <p className="text-xs italic text-gray-500 dark:text-gray-400 line-clamp-2">“{run.user_input}”</p>
      <ol className="divide-y divide-gray-100 dark:divide-gray-800">
        {steps.map((s) => (
          <StepRow key={s.id} step={s} />
        ))}
      </ol>
      {!!run.approvals?.length && (
        <div>
          <h4 className="text-xs font-semibold text-gray-500 uppercase">Approvals</h4>
          <ul className="text-xs mt-1 space-y-0.5">
            {run.approvals.map((a) => (
              <li key={a.id}>
                <code>{a.tool}</code> · {a.status}
                {a.edited ? ' (edited)' : ''} · {a.reason}
              </li>
            ))}
          </ul>
        </div>
      )}
    </div>
  );
};

const RunTrace: React.FC<{ conversationId: string; onClose: () => void }> = ({ conversationId, onClose }) => {
  const runsQ = useQuery({
    queryKey: ['conversation-runs', conversationId],
    queryFn: async () => {
      const r: any = await agentsService.conversationRuns(conversationId);
      return (Array.isArray(r) ? r : r.results || []) as AgentRun[];
    },
  });
  const runs = runsQ.data || [];
  const [runId, setRunId] = useState<string | null>(null);
  useEffect(() => {
    if (!runId && runs.length) {
      const latest = [...runs].sort((a, b) => b.started_at.localeCompare(a.started_at))[0];
      setRunId(latest.id);
    }
  }, [runs, runId]);

  return (
    <div className="fixed inset-0 z-50 flex justify-end bg-black/30" role="dialog" aria-label="Run trace" onClick={onClose}>
      <div
        className="h-full w-full max-w-md overflow-y-auto bg-white dark:bg-gray-900 p-4 shadow-xl"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="flex items-center justify-between mb-3">
          <h3 className="font-semibold text-gray-900 dark:text-white">Run trace</h3>
          <button aria-label="Close trace" onClick={onClose} className="p-1 text-gray-500 hover:text-gray-900">
            <XMarkIcon className="h-5 w-5" />
          </button>
        </div>
        {runs.length > 1 && (
          <select
            aria-label="Choose run"
            className="mb-3 w-full rounded-lg border border-gray-300 dark:border-gray-600 bg-white dark:bg-gray-900 px-2 py-1.5 text-xs"
            value={runId || ''}
            onChange={(e) => setRunId(e.target.value)}
          >
            {[...runs]
              .sort((a, b) => b.started_at.localeCompare(a.started_at))
              .map((r) => (
                <option key={r.id} value={r.id}>
                  {new Date(r.started_at).toLocaleString()} · {r.user_input.slice(0, 40)}
                </option>
              ))}
          </select>
        )}
        {runsQ.isLoading ? (
          <p className="text-sm text-gray-500">Loading…</p>
        ) : runId ? (
          <RunTraceBody runId={runId} />
        ) : (
          <p className="text-sm text-gray-500">No runs yet.</p>
        )}
      </div>
    </div>
  );
};

export default RunTrace;
