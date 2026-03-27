import React, { useMemo, useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { Link } from 'react-router-dom';
import { toast } from 'react-hot-toast';
import { motion } from 'framer-motion';
import { apiClient } from '../services/api';
import { usePageTitle } from '../hooks/usePageTitle';
import SEOHead from '../components/SEOHead';
import {
  PlayIcon,
  SparklesIcon,
  ClockIcon,
  CheckCircleIcon,
  XCircleIcon,
  PauseCircleIcon,
  ArrowPathIcon,
} from '@heroicons/react/24/outline';

interface Template {
  id: string;
  name: string;
  slug: string;
  description: string;
  template_type: string;
  version: number;
}

interface RunItem {
  id: string;
  template_slug: string;
  status: 'queued' | 'running' | 'waiting_approval' | 'succeeded' | 'failed' | 'cancelled';
  trigger_type: string;
  created_at: string;
  started_at: string | null;
  finished_at: string | null;
  duration_ms: number;
}

interface ApprovalItem {
  id: string;
  run: string;
  step_run: string;
  step_key: string;
  status: 'pending' | 'approved' | 'rejected';
  review_notes: string;
  requested_at: string;
}

interface Dashboard {
  total_runs: number;
  success_runs: number;
  failed_runs: number;
  avg_duration_ms: number;
  total_tokens: number;
  estimated_cost_usd: number;
  pending_approvals: number;
}

const statusBadge: Record<RunItem['status'], string> = {
  queued: 'bg-gray-100 text-gray-700 dark:bg-gray-700 dark:text-gray-200',
  running: 'bg-blue-100 text-blue-700 dark:bg-blue-900/40 dark:text-blue-300',
  waiting_approval: 'bg-amber-100 text-amber-700 dark:bg-amber-900/40 dark:text-amber-300',
  succeeded: 'bg-green-100 text-green-700 dark:bg-green-900/40 dark:text-green-300',
  failed: 'bg-red-100 text-red-700 dark:bg-red-900/40 dark:text-red-300',
  cancelled: 'bg-zinc-100 text-zinc-700 dark:bg-zinc-800 dark:text-zinc-300',
};

const AgentsPage: React.FC = () => {
  usePageTitle('AI Agents', 'Run and monitor autonomous AI workflows in Montlify.');
  const qc = useQueryClient();

  const [selectedTemplate, setSelectedTemplate] = useState('content-repurposing-agent');
  const [runInput, setRunInput] = useState<string>(JSON.stringify({ prompt: 'Create a growth content strategy for AI SaaS' }, null, 2));

  const { data: templates } = useQuery<Template[]>({
    queryKey: ['agent-templates'],
    queryFn: () => apiClient.get('/agents/templates/'),
  });

  const { data: runsData, isFetching: runsRefreshing } = useQuery<{ count: number; results: RunItem[] }>({
    queryKey: ['agent-runs'],
    queryFn: () => apiClient.get('/agents/runs/'),
    refetchInterval: 5000,
  });

  const { data: approvals } = useQuery<ApprovalItem[]>({
    queryKey: ['agent-approvals'],
    queryFn: () => apiClient.get('/agents/approvals/'),
    refetchInterval: 5000,
  });

  const { data: dashboard } = useQuery<Dashboard>({
    queryKey: ['agent-dashboard'],
    queryFn: () => apiClient.get('/agents/dashboard/'),
    refetchInterval: 10000,
  });

  const startRun = useMutation({
    mutationFn: async () => {
      let parsed: Record<string, unknown> = {};
      try {
        parsed = JSON.parse(runInput || '{}');
      } catch {
        throw new Error('Input JSON is invalid');
      }
      return apiClient.post('/agents/runs/', {
        template_slug: selectedTemplate,
        input_payload_json: parsed,
      });
    },
    onSuccess: () => {
      toast.success('Agent run started');
      qc.invalidateQueries({ queryKey: ['agent-runs'] });
      qc.invalidateQueries({ queryKey: ['agent-dashboard'] });
    },
    onError: (e: any) => toast.error(e?.message || 'Failed to start run'),
  });

  const approveMutation = useMutation({
    mutationFn: (approvalId: string) => apiClient.post(`/agents/approvals/${approvalId}/approve/`, { review_notes: 'Approved from dashboard' }),
    onSuccess: () => {
      toast.success('Approved. Workflow resumed.');
      qc.invalidateQueries({ queryKey: ['agent-approvals'] });
      qc.invalidateQueries({ queryKey: ['agent-runs'] });
      qc.invalidateQueries({ queryKey: ['agent-dashboard'] });
    },
    onError: () => toast.error('Failed to approve'),
  });

  const rejectMutation = useMutation({
    mutationFn: (approvalId: string) => apiClient.post(`/agents/approvals/${approvalId}/reject/`, { review_notes: 'Rejected from dashboard' }),
    onSuccess: () => {
      toast.success('Approval rejected');
      qc.invalidateQueries({ queryKey: ['agent-approvals'] });
      qc.invalidateQueries({ queryKey: ['agent-runs'] });
      qc.invalidateQueries({ queryKey: ['agent-dashboard'] });
    },
    onError: () => toast.error('Failed to reject'),
  });

  const pendingApprovals = useMemo(() => (approvals || []).filter((a) => a.status === 'pending'), [approvals]);

  return (
    <div className="bg-white dark:bg-gray-900 min-h-screen">
      <SEOHead
        title="AI Agents"
        description="Run and monitor autonomous workflows with approvals, memory, and observability."
        canonical="/agents"
        noIndex
      />

      <div className="mx-auto max-w-7xl px-6 lg:px-8 py-12">
        <div className="flex items-center justify-between gap-4 flex-wrap">
          <div>
            <div className="inline-flex items-center gap-2 rounded-full px-4 py-1.5 bg-primary-100 dark:bg-primary-900/30 text-primary-700 dark:text-primary-300 text-sm font-medium">
              <SparklesIcon className="h-4 w-4" />
              Agentic Workflows
            </div>
            <h1 className="mt-3 text-3xl font-bold text-gray-900 dark:text-white">Montlify Agents Control Center</h1>
            <p className="mt-2 text-gray-600 dark:text-gray-300">Create runs, monitor outcomes, and resolve approval gates.</p>
          </div>

          <button
            onClick={() => {
              qc.invalidateQueries({ queryKey: ['agent-runs'] });
              qc.invalidateQueries({ queryKey: ['agent-approvals'] });
              qc.invalidateQueries({ queryKey: ['agent-dashboard'] });
            }}
            className="inline-flex items-center rounded-lg px-4 py-2.5 border border-gray-300 dark:border-gray-700 text-gray-700 dark:text-gray-200 hover:bg-gray-50 dark:hover:bg-gray-800"
          >
            <ArrowPathIcon className={`h-4 w-4 mr-2 ${runsRefreshing ? 'animate-spin' : ''}`} />
            Refresh
          </button>
        </div>

        <div className="mt-8 grid grid-cols-1 md:grid-cols-4 gap-4">
          <div className="rounded-xl border border-gray-200 dark:border-gray-700 p-4">
            <p className="text-sm text-gray-500">Total Runs</p>
            <p className="text-2xl font-semibold text-gray-900 dark:text-white">{dashboard?.total_runs ?? 0}</p>
          </div>
          <div className="rounded-xl border border-gray-200 dark:border-gray-700 p-4">
            <p className="text-sm text-gray-500">Successful</p>
            <p className="text-2xl font-semibold text-green-600">{dashboard?.success_runs ?? 0}</p>
          </div>
          <div className="rounded-xl border border-gray-200 dark:border-gray-700 p-4">
            <p className="text-sm text-gray-500">Pending Approvals</p>
            <p className="text-2xl font-semibold text-amber-600">{dashboard?.pending_approvals ?? 0}</p>
          </div>
          <div className="rounded-xl border border-gray-200 dark:border-gray-700 p-4">
            <p className="text-sm text-gray-500">Estimated Cost</p>
            <p className="text-2xl font-semibold text-gray-900 dark:text-white">${(dashboard?.estimated_cost_usd ?? 0).toFixed(4)}</p>
          </div>
        </div>

        <div className="mt-10 grid grid-cols-1 lg:grid-cols-3 gap-6">
          <div className="lg:col-span-1 rounded-2xl border border-gray-200 dark:border-gray-700 p-5">
            <h2 className="text-lg font-semibold text-gray-900 dark:text-white">Start New Run</h2>
            <div className="mt-4 space-y-3">
              <select
                className="input"
                value={selectedTemplate}
                onChange={(e) => setSelectedTemplate(e.target.value)}
              >
                {(templates || []).map((t) => (
                  <option key={t.id} value={t.slug}>{t.name} ({t.template_type})</option>
                ))}
              </select>

              <textarea
                className="input min-h-[180px] font-mono text-xs"
                value={runInput}
                onChange={(e) => setRunInput(e.target.value)}
              />

              <button
                onClick={() => startRun.mutate()}
                disabled={startRun.isPending}
                className="w-full inline-flex items-center justify-center rounded-lg bg-primary-600 px-4 py-2.5 text-white font-semibold hover:bg-primary-500 disabled:opacity-60"
              >
                <PlayIcon className="h-4 w-4 mr-2" />
                {startRun.isPending ? 'Starting...' : 'Start Agent Run'}
              </button>
            </div>
          </div>

          <div className="lg:col-span-2 rounded-2xl border border-gray-200 dark:border-gray-700 p-5">
            <h2 className="text-lg font-semibold text-gray-900 dark:text-white">Runs</h2>
            <div className="mt-4 space-y-3">
              {(runsData?.results || []).length === 0 ? (
                <p className="text-sm text-gray-500">No runs yet.</p>
              ) : (runsData?.results || []).map((run) => (
                <motion.div
                  key={run.id}
                  initial={{ opacity: 0, y: 8 }}
                  animate={{ opacity: 1, y: 0 }}
                  className="rounded-xl border border-gray-200 dark:border-gray-700 p-4 flex items-center justify-between"
                >
                  <div>
                    <p className="font-semibold text-gray-900 dark:text-white">{run.template_slug}</p>
                    <div className="mt-1 flex items-center gap-2 text-xs text-gray-500">
                      <ClockIcon className="h-3.5 w-3.5" />
                      {new Date(run.created_at).toLocaleString()} • {run.duration_ms} ms
                    </div>
                  </div>
                  <div className="flex items-center gap-2">
                    <span className={`text-xs px-2 py-1 rounded-full ${statusBadge[run.status]}`}>{run.status}</span>
                    <Link to={`/agents/runs/${run.id}`} className="text-primary-600 hover:text-primary-500 text-sm font-medium">Details</Link>
                  </div>
                </motion.div>
              ))}
            </div>
          </div>
        </div>

        <div className="mt-8 rounded-2xl border border-gray-200 dark:border-gray-700 p-5">
          <h2 className="text-lg font-semibold text-gray-900 dark:text-white">Pending Approvals</h2>
          <div className="mt-4 space-y-3">
            {pendingApprovals.length === 0 ? (
              <p className="text-sm text-gray-500">No pending approvals.</p>
            ) : pendingApprovals.map((a) => (
              <div key={a.id} className="rounded-xl border border-amber-200 dark:border-amber-800 p-4 bg-amber-50/50 dark:bg-amber-900/10 flex items-center justify-between">
                <div>
                  <p className="font-semibold text-gray-900 dark:text-white">{a.step_key}</p>
                  <p className="text-xs text-gray-500">Run: {a.run}</p>
                </div>
                <div className="flex items-center gap-2">
                  <button
                    onClick={() => approveMutation.mutate(a.id)}
                    className="inline-flex items-center rounded-lg bg-green-600 px-3 py-1.5 text-white text-sm hover:bg-green-500"
                  >
                    <CheckCircleIcon className="h-4 w-4 mr-1" /> Approve
                  </button>
                  <button
                    onClick={() => rejectMutation.mutate(a.id)}
                    className="inline-flex items-center rounded-lg bg-red-600 px-3 py-1.5 text-white text-sm hover:bg-red-500"
                  >
                    <XCircleIcon className="h-4 w-4 mr-1" /> Reject
                  </button>
                </div>
              </div>
            ))}
          </div>
        </div>

        <div className="mt-8 text-sm text-gray-500 flex items-center gap-2">
          <PauseCircleIcon className="h-4 w-4" />
          Runs in waiting approval state resume automatically after approval.
        </div>
      </div>
    </div>
  );
};

export default AgentsPage;
