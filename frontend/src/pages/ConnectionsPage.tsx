/**
 * ConnectionsPage — connect Google (Gmail, Calendar, Drive) for agents (#26).
 *
 * Agents reach Google only through Google's official MCP servers, with the
 * scopes of the services picked here. Reading mail, events or files counts
 * as outside content, so later writes need approval; new calendar events
 * always do. Gmail access creates drafts only — the user sends them.
 */

import React, { useEffect, useState } from 'react';
import { Helmet } from 'react-helmet-async';
import { useSearchParams } from 'react-router-dom';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { toast } from 'react-hot-toast';
import { LinkIcon, ShieldCheckIcon } from '@heroicons/react/24/outline';
import AgentsSubNav from '../components/agents/AgentsSubNav';
import { connectionsService } from '../services/personal';
import { GoogleService } from '../types/personal';

const ConnectionsPage: React.FC = () => {
  const queryClient = useQueryClient();
  const [params, setParams] = useSearchParams();
  const [picked, setPicked] = useState<GoogleService[]>(['calendar']);

  const listQ = useQuery({ queryKey: ['connections'], queryFn: connectionsService.list });
  const g = listQ.data?.google;

  // Result of the Google redirect.
  useEffect(() => {
    const connected = params.get('connected');
    const error = params.get('error');
    if (connected) toast.success('Google connected');
    if (error) toast.error(error);
    if (connected || error) {
      setParams({}, { replace: true });
      queryClient.invalidateQueries({ queryKey: ['connections'] });
    }
  }, [params, setParams, queryClient]);

  useEffect(() => {
    if (g?.connected && g.services.length) setPicked(g.services);
  }, [g?.connected, g?.services]);

  const start = useMutation({
    mutationFn: () => connectionsService.startGoogle(picked),
    onSuccess: ({ authorize_url }) => {
      window.location.assign(authorize_url);
    },
    onError: (e: any) => toast.error(e?.response?.data?.detail || 'Could not start Google sign-in'),
  });
  const disconnect = useMutation({
    mutationFn: connectionsService.disconnectGoogle,
    onSuccess: () => {
      toast.success('Google disconnected');
      queryClient.invalidateQueries({ queryKey: ['connections'] });
    },
  });

  const toggle = (key: GoogleService) =>
    setPicked((p) => (p.includes(key) ? p.filter((k) => k !== key) : [...p, key]));

  return (
    <div className="mx-auto max-w-3xl px-4 sm:px-6 lg:px-8 py-8">
      <Helmet>
        <title>Connections · Montlify</title>
      </Helmet>
      <AgentsSubNav />

      <h1 className="text-2xl font-bold text-gray-900 dark:text-white flex items-center gap-2">
        <LinkIcon className="h-7 w-7 text-primary-600" />
        Connections
      </h1>
      <p className="mt-1 mb-6 text-sm text-gray-600 dark:text-gray-400">
        Let your agents use your Google account: find emails, draft replies, check your calendar and
        add events, and read your Drive files.
      </p>

      {listQ.isLoading ? (
        <p className="text-sm text-gray-500">Loading…</p>
      ) : !g ? (
        <p className="text-sm text-red-600">Could not load your connections.</p>
      ) : !g.configured ? (
        <div className="rounded-xl border border-gray-200 dark:border-gray-800 p-4 text-sm text-gray-600 dark:text-gray-400">
          Google connections aren't set up on this server yet.
        </div>
      ) : (
        <div className="rounded-xl border border-gray-200 dark:border-gray-800 bg-white dark:bg-gray-900 p-5">
          <div className="flex items-start justify-between gap-4">
            <div>
              <h2 className="font-semibold text-gray-900 dark:text-white">Google</h2>
              {g.connected ? (
                <p className="text-sm text-gray-600 dark:text-gray-400">
                  Connected as <span className="font-medium">{g.email || 'your Google account'}</span>
                </p>
              ) : (
                <p className="text-sm text-gray-600 dark:text-gray-400">Not connected</p>
              )}
              {g.status === 'error' && (
                <p className="mt-1 text-sm text-red-600 dark:text-red-400">
                  {g.last_error || 'This connection stopped working.'} Reconnect below.
                </p>
              )}
            </div>
            {g.connected && (
              <button
                className="btn btn-secondary text-sm"
                disabled={disconnect.isPending}
                onClick={() => {
                  if (window.confirm('Disconnect Google? Agents will lose access right away.')) disconnect.mutate();
                }}
              >
                Disconnect
              </button>
            )}
          </div>

          <fieldset className="mt-4 space-y-2">
            <legend className="text-sm font-medium text-gray-700 dark:text-gray-200 mb-1">
              {g.connected ? 'Services (change and reconnect)' : 'Choose what agents can use'}
            </legend>
            {g.available_services.map((s) => (
              <label key={s.key} className="flex items-center gap-2 text-sm text-gray-700 dark:text-gray-300">
                <input type="checkbox" checked={picked.includes(s.key)} onChange={() => toggle(s.key)} />
                {s.label}
                {g.connected && g.services.includes(s.key) && (
                  <span className="text-xs text-green-700 dark:text-green-400">connected</span>
                )}
              </label>
            ))}
          </fieldset>

          <button
            className="btn btn-primary mt-4"
            disabled={!picked.length || start.isPending}
            onClick={() => start.mutate()}
          >
            {start.isPending ? 'Opening Google…' : g.connected ? 'Reconnect' : 'Connect Google'}
          </button>

          <div className="mt-5 rounded-lg bg-gray-50 dark:bg-gray-800/60 p-3 text-xs text-gray-600 dark:text-gray-400 flex gap-2">
            <ShieldCheckIcon className="h-5 w-5 flex-shrink-0 text-primary-600" />
            <ul className="space-y-1">
              <li>Agents can create Gmail drafts but never send them: you review and send from Gmail.</li>
              <li>You approve every new or changed calendar event before it's saved.</li>
              <li>
                Emails, events and shared files are written by other people. After an agent reads them, anything
                it tries to write or send waits for your approval.
              </li>
              <li>Montlify stores encrypted access tokens, not your email or files. Disconnect any time.</li>
            </ul>
          </div>
        </div>
      )}
    </div>
  );
};

export default ConnectionsPage;
