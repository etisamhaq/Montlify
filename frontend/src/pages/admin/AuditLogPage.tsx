import React, { useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { adminService } from '../../services/admin';
import { usePageTitle } from '../../hooks/usePageTitle';

const ACTION_GROUPS = [
  { value: '', label: 'All actions' },
  { value: 'role.', label: 'Role changes' },
  { value: 'user.', label: 'Account status' },
  { value: 'auth.', label: 'Sign-in & sessions' },
  { value: 'mfa.', label: 'Two-factor' },
  { value: 'community.', label: 'Moderation' },
  { value: 'user_content.', label: 'User content access' },
];

const AuditLogPage: React.FC = () => {
  usePageTitle('Audit log');
  const [action, setAction] = useState('');
  const [actorInput, setActorInput] = useState('');
  const [actor, setActor] = useState('');
  const [page, setPage] = useState(1);

  const { data, isLoading } = useQuery({
    queryKey: ['audit-log', action, actor, page],
    queryFn: () => adminService.auditLog({ action, actor, page }),
  });

  return (
    <div className="mx-auto max-w-7xl px-4 py-8 sm:px-6 lg:px-8">
      <h1 className="text-3xl font-bold text-gray-900 dark:text-white">Audit log</h1>
      <p className="mt-1 text-gray-600 dark:text-gray-400">
        Append-only record of privileged and security-relevant actions.
      </p>

      <form className="mt-6 flex flex-wrap gap-3"
        onSubmit={(e) => { e.preventDefault(); setPage(1); setActor(actorInput.trim()); }}>
        <select className="input w-auto" value={action}
          onChange={(e) => { setAction(e.target.value); setPage(1); }}>
          {ACTION_GROUPS.map((g) => <option key={g.value} value={g.value}>{g.label}</option>)}
        </select>
        <input className="input min-w-0 flex-1" placeholder="Filter by actor email"
          value={actorInput} onChange={(e) => setActorInput(e.target.value)} />
        <button type="submit" className="btn btn-primary">Filter</button>
      </form>

      <div className="mt-6 overflow-x-auto rounded-xl border border-gray-200 dark:border-gray-700">
        <table className="min-w-full divide-y divide-gray-200 text-sm dark:divide-gray-700">
          <thead className="bg-gray-50 dark:bg-gray-800">
            <tr className="text-left text-gray-600 dark:text-gray-300">
              <th className="px-4 py-3 font-medium">When</th>
              <th className="px-4 py-3 font-medium">Who</th>
              <th className="px-4 py-3 font-medium">Action</th>
              <th className="px-4 py-3 font-medium">Target</th>
              <th className="px-4 py-3 font-medium">Details</th>
              <th className="px-4 py-3 font-medium">IP</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-gray-200 bg-white dark:divide-gray-700 dark:bg-gray-900">
            {isLoading && (
              <tr><td colSpan={6} className="px-4 py-6 text-center text-gray-500">Loading…</td></tr>
            )}
            {data?.results.length === 0 && (
              <tr><td colSpan={6} className="px-4 py-6 text-center text-gray-500">No events.</td></tr>
            )}
            {data?.results.map((e) => (
              <tr key={e.id} className="align-top">
                <td className="whitespace-nowrap px-4 py-3 text-gray-600 dark:text-gray-400">
                  {new Date(e.created_at).toLocaleString()}
                </td>
                <td className="px-4 py-3 text-gray-900 dark:text-white">{e.actor_email || 'system'}</td>
                <td className="px-4 py-3 font-mono text-xs text-gray-900 dark:text-gray-100">{e.action}</td>
                <td className="px-4 py-3 text-gray-700 dark:text-gray-300">
                  {e.target_repr}
                  {e.target_type && <div className="text-xs text-gray-400">{e.target_type}</div>}
                </td>
                <td className="px-4 py-3 font-mono text-xs text-gray-600 dark:text-gray-400">
                  {Object.keys(e.metadata || {}).length ? JSON.stringify(e.metadata) : ''}
                </td>
                <td className="whitespace-nowrap px-4 py-3 text-gray-500">{e.ip_address || ''}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {data && data.count > 20 && (
        <div className="mt-4 flex items-center justify-between text-sm text-gray-600 dark:text-gray-400">
          <span>{data.count} events</span>
          <div className="flex gap-2">
            <button type="button" className="btn btn-secondary btn-sm" disabled={!data.previous}
              onClick={() => setPage((p) => p - 1)}>Previous</button>
            <button type="button" className="btn btn-secondary btn-sm" disabled={!data.next}
              onClick={() => setPage((p) => p + 1)}>Next</button>
          </div>
        </div>
      )}
    </div>
  );
};

export default AuditLogPage;
