/**
 * ApprovalCard — asks the user to approve a risky tool call before it runs.
 *
 * Shows exactly what will run (the tool and its arguments, as structured
 * fields, never the model's own description of it), why approval is needed,
 * and Approve / Edit / Decline. Editing sends changed arguments, which the
 * server validates against the tool's schema before running it.
 */

import React, { useState } from 'react';
import { ShieldExclamationIcon } from '@heroicons/react/24/outline';
import { PendingApproval } from '../../services/agents';

interface ApprovalCardProps {
  approval: PendingApproval;
  onDecide: (decision: 'approve' | 'deny', args?: Record<string, any>) => Promise<void> | void;
}

function formatValue(value: any): string {
  if (value === null || value === undefined) return '—';
  if (typeof value === 'string') return value;
  return JSON.stringify(value, null, 2);
}

function timeLeft(expiresAt: string | null): string | null {
  if (!expiresAt) return null;
  const ms = new Date(expiresAt).getTime() - Date.now();
  if (Number.isNaN(ms) || ms <= 0) return 'expired';
  const hours = Math.floor(ms / 3_600_000);
  const minutes = Math.max(1, Math.round((ms % 3_600_000) / 60_000));
  return hours > 0 ? `${hours}h ${minutes}m` : `${minutes}m`;
}

const ApprovalCard: React.FC<ApprovalCardProps> = ({ approval, onDecide }) => {
  const [editing, setEditing] = useState(false);
  const [draft, setDraft] = useState(() => JSON.stringify(approval.arguments, null, 2));
  const [draftError, setDraftError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const decide = async (decision: 'approve' | 'deny') => {
    let args: Record<string, any> | undefined;
    if (decision === 'approve' && editing) {
      try {
        const parsed = JSON.parse(draft);
        if (!parsed || typeof parsed !== 'object' || Array.isArray(parsed)) {
          throw new Error('not an object');
        }
        args = parsed;
      } catch {
        setDraftError('The arguments must be a valid JSON object.');
        return;
      }
    }
    setBusy(true);
    try {
      await onDecide(decision, args);
    } finally {
      setBusy(false);
    }
  };

  const remaining = timeLeft(approval.expires_at);
  const entries = Object.entries(approval.arguments || {});

  return (
    <div
      role="alertdialog"
      aria-labelledby={`approval-${approval.action_id}`}
      className="ml-9 rounded-xl border border-amber-300 dark:border-amber-700 bg-amber-50 dark:bg-amber-900/20 p-4 text-sm"
    >
      <div className="flex items-start gap-2">
        <ShieldExclamationIcon className="w-5 h-5 text-amber-600 dark:text-amber-400 flex-shrink-0 mt-0.5" />
        <div className="min-w-0 flex-1">
          <h3 id={`approval-${approval.action_id}`} className="font-semibold text-gray-900 dark:text-white">
            Approve this action?
          </h3>
          <p className="mt-0.5 text-gray-700 dark:text-gray-300">
            The agent wants to run <code className="font-mono">{approval.tool}</code>
            {approval.tool_description ? ` — ${approval.tool_description}` : ''}
          </p>
          {approval.reason_text && (
            <p className="mt-1 text-xs text-amber-800 dark:text-amber-300">{approval.reason_text}</p>
          )}
        </div>
      </div>

      {editing ? (
        <div className="mt-3">
          <label htmlFor={`approval-args-${approval.action_id}`} className="text-xs font-medium text-gray-600 dark:text-gray-400">
            Arguments (JSON)
          </label>
          <textarea
            id={`approval-args-${approval.action_id}`}
            value={draft}
            onChange={(e) => {
              setDraft(e.target.value);
              setDraftError(null);
            }}
            rows={Math.min(12, draft.split('\n').length + 1)}
            className="mt-1 w-full font-mono text-xs rounded-lg border border-gray-300 dark:border-gray-600 bg-white dark:bg-gray-900 p-2 text-gray-900 dark:text-gray-100"
          />
          {draftError && <p className="mt-1 text-xs text-red-600 dark:text-red-400">{draftError}</p>}
        </div>
      ) : (
        <dl className="mt-3 rounded-lg bg-white dark:bg-gray-900 border border-gray-200 dark:border-gray-700 divide-y divide-gray-100 dark:divide-gray-800">
          {entries.length === 0 && <div className="px-3 py-2 text-gray-500">No arguments</div>}
          {entries.map(([key, value]) => (
            <div key={key} className="px-3 py-2 grid grid-cols-[minmax(0,8rem)_1fr] gap-3">
              <dt className="text-xs font-medium text-gray-500 dark:text-gray-400 break-words">{key}</dt>
              <dd className="text-gray-900 dark:text-gray-100 whitespace-pre-wrap break-words">
                {formatValue(value)}
              </dd>
            </div>
          ))}
        </dl>
      )}

      <div className="mt-3 flex flex-wrap items-center gap-2">
        <button
          type="button"
          disabled={busy}
          onClick={() => decide('approve')}
          className="px-3 py-1.5 rounded-lg bg-primary-600 hover:bg-primary-700 text-white font-medium disabled:opacity-50"
        >
          {editing ? 'Approve with changes' : 'Approve'}
        </button>
        <button
          type="button"
          disabled={busy}
          onClick={() => {
            setEditing((v) => !v);
            setDraftError(null);
          }}
          className="px-3 py-1.5 rounded-lg border border-gray-300 dark:border-gray-600 text-gray-700 dark:text-gray-200 hover:bg-gray-100 dark:hover:bg-gray-800 disabled:opacity-50"
        >
          {editing ? 'Cancel edit' : 'Edit'}
        </button>
        <button
          type="button"
          disabled={busy}
          onClick={() => decide('deny')}
          className="px-3 py-1.5 rounded-lg border border-red-300 dark:border-red-700 text-red-700 dark:text-red-300 hover:bg-red-50 dark:hover:bg-red-900/30 disabled:opacity-50"
        >
          Decline
        </button>
        {remaining && (
          <span className="ml-auto text-xs text-gray-500 dark:text-gray-400">
            {remaining === 'expired' ? 'Expired' : `Expires in ${remaining}`}
          </span>
        )}
      </div>
    </div>
  );
};

export default ApprovalCard;
