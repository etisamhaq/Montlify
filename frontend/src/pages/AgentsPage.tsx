/**
 * AgentsPage — the "My Agents" gallery.
 *
 * Users browse public starter agents + their own agents, create/edit/delete
 * their own (name, persona, toolset, temperature), and launch a streaming chat
 * with any of them.
 */

import React, { useMemo, useRef, useState } from 'react';
import { Helmet } from 'react-helmet-async';
import AgentsSubNav from '../components/agents/AgentsSubNav';
import { useNavigate } from 'react-router-dom';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { toast } from 'react-hot-toast';
import {
  PlusIcon,
  PencilSquareIcon,
  TrashIcon,
  ChatBubbleLeftRightIcon,
  SparklesIcon,
  XMarkIcon,
  RocketLaunchIcon,
  ArrowDownTrayIcon,
  ArrowUpTrayIcon,
} from '@heroicons/react/24/outline';

import {
  agentsService,
  Agent,
  AgentWriteInput,
  AgentTool,
} from '../services/agents';

/* ─── Helpers ──────────────────────────────────────────────────────────── */

function unwrapList<T>(r: { results: T[]; count: number } | T[]): T[] {
  return Array.isArray(r) ? r : r?.results || [];
}

const EMPTY_FORM: AgentWriteInput = {
  name: '',
  description: '',
  system_prompt: '',
  allowed_tools: [],
  temperature: 0.7,
  icon: '🤖',
};

/* ─── Page ─────────────────────────────────────────────────────────────── */

const AgentsPage: React.FC = () => {
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const [editing, setEditing] = useState<Agent | null>(null);
  const [creating, setCreating] = useState(false);

  const agentsQ = useQuery({
    queryKey: ['agents'],
    queryFn: async () => unwrapList<Agent>(await agentsService.listAgents()),
    staleTime: 15_000,
  });

  const toolsQ = useQuery({
    queryKey: ['agent-tools'],
    queryFn: () => agentsService.listTools(),
    staleTime: 60_000,
  });

  const usageQ = useQuery({
    queryKey: ['agent-usage'],
    queryFn: () => agentsService.getUsage(),
    staleTime: 10_000,
  });

  const importInput = useRef<HTMLInputElement>(null);
  const importMut = useMutation({
    mutationFn: (yaml: string) => agentsService.importAgent(yaml),
    onSuccess: (agent) => {
      toast.success(`Imported “${agent.name}”`);
      agent.warnings?.forEach((w) => toast(w));
      queryClient.invalidateQueries({ queryKey: ['agents'] });
      queryClient.invalidateQueries({ queryKey: ['agent-usage'] });
    },
    onError: (e: any) => toast.error(e?.response?.data?.detail || 'Could not import that file'),
  });

  const deleteMut = useMutation({
    mutationFn: (id: string) => agentsService.deleteAgent(id),
    onSuccess: () => {
      toast.success('Agent deleted');
      queryClient.invalidateQueries({ queryKey: ['agents'] });
      queryClient.invalidateQueries({ queryKey: ['agent-usage'] });
    },
    onError: (e: any) =>
      toast.error(e?.response?.data?.detail || 'Could not delete agent'),
  });

  const agents = agentsQ.data || [];
  const myAgents = agents.filter((a) => a.is_owner);
  const starters = agents.filter((a) => a.is_public && !a.is_owner);

  const openCreate = () => {
    setEditing(null);
    setCreating(true);
  };
  const openEdit = (a: Agent) => {
    setEditing(a);
    setCreating(true);
  };
  const closeModal = () => {
    setCreating(false);
    setEditing(null);
  };

  const startChat = (a: Agent) => navigate(`/chat?agent=${a.id}`);

  return (
    <div className="mx-auto max-w-6xl px-4 sm:px-6 lg:px-8 py-8">
      <Helmet>
        <title>AI Agents · Montlify</title>
        <meta
          name="description"
          content="Create and chat with custom AI agents — each with its own persona and toolset."
        />
      </Helmet>

      <AgentsSubNav />

      {/* Header */}
      <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between mb-8">
        <div>
          <h1 className="text-3xl font-bold text-gray-900 dark:text-white flex items-center gap-2">
            <SparklesIcon className="h-8 w-8 text-primary-600" />
            AI Agents
          </h1>
          <p className="mt-1 text-gray-600 dark:text-gray-400">
            Build a specialist assistant with its own persona and tools, then chat with it.
          </p>
        </div>
        <div className="flex flex-col items-start sm:items-end gap-1">
          <div className="flex gap-2">
            <button
              onClick={() => importInput.current?.click()}
              className="btn btn-secondary inline-flex items-center gap-2"
              disabled={importMut.isPending}
            >
              <ArrowUpTrayIcon className="h-5 w-5" />
              Import
            </button>
            <button onClick={openCreate} className="btn btn-primary inline-flex items-center gap-2">
              <PlusIcon className="h-5 w-5" />
              New Agent
            </button>
          </div>
          <input
            ref={importInput}
            type="file"
            accept=".yaml,.yml,application/x-yaml,text/yaml"
            className="hidden"
            data-testid="agent-import-input"
            onChange={async (e) => {
              const file = e.target.files?.[0];
              e.target.value = '';
              if (file) importMut.mutate(await file.text());
            }}
          />
          {usageQ.data && (
            <span className="text-xs text-gray-500 dark:text-gray-400">
              {usageQ.data.agents_used} / {usageQ.data.agents_limit} agents used
            </span>
          )}
        </div>
      </div>

      {agentsQ.isLoading ? (
        <GridSkeleton />
      ) : agentsQ.isError ? (
        <ErrorState onRetry={() => agentsQ.refetch()} />
      ) : (
        <div className="space-y-10">
          {/* My agents */}
          <section>
            <h2 className="text-lg font-semibold text-gray-900 dark:text-white mb-4">Your agents</h2>
            {myAgents.length === 0 ? (
              <EmptyMine onCreate={openCreate} />
            ) : (
              <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
                {myAgents.map((a) => (
                  <AgentCard
                    key={a.id}
                    agent={a}
                    onChat={() => startChat(a)}
                    onEdit={() => openEdit(a)}
                    onDelete={() => {
                      if (window.confirm(`Delete "${a.name}"? This cannot be undone.`)) {
                        deleteMut.mutate(a.id);
                      }
                    }}
                  />
                ))}
              </div>
            )}
          </section>

          {/* Starter templates */}
          {starters.length > 0 && (
            <section>
              <h2 className="text-lg font-semibold text-gray-900 dark:text-white mb-1">Starter agents</h2>
              <p className="text-sm text-gray-500 dark:text-gray-400 mb-4">
                Ready-made agents you can chat with right away.
              </p>
              <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
                {starters.map((a) => (
                  <AgentCard key={a.id} agent={a} onChat={() => startChat(a)} />
                ))}
              </div>
            </section>
          )}

          {/* Coming soon: agentic workflows */}
          <section>
            <div className="rounded-2xl border border-dashed border-primary-300 dark:border-primary-800 bg-primary-50/40 dark:bg-primary-900/10 p-6 sm:p-8">
              <div className="flex flex-col sm:flex-row sm:items-center gap-4 sm:justify-between">
                <div className="min-w-0">
                  <span className="inline-block rounded-full bg-primary-100 dark:bg-primary-900/40 px-2.5 py-0.5 text-xs font-semibold text-primary-700 dark:text-primary-300 mb-2">
                    Coming soon
                  </span>
                  <h2 className="text-xl font-bold text-gray-900 dark:text-white">Agentic Workflows</h2>
                  <p className="mt-1 text-sm text-gray-600 dark:text-gray-400 max-w-2xl">
                    Chain your agents and tools into automated, multi-step pipelines — research → outline →
                    write → publish — that run end to end on a schedule or a single click. We're building it now.
                  </p>
                </div>
                <RocketLaunchIcon className="hidden sm:block h-12 w-12 text-primary-400 flex-shrink-0" />
              </div>
            </div>
          </section>
        </div>
      )}

      {creating && (
        <AgentFormModal
          agent={editing}
          tools={toolsQ.data?.tools || []}
          onClose={closeModal}
          onSaved={() => {
            queryClient.invalidateQueries({ queryKey: ['agents'] });
            queryClient.invalidateQueries({ queryKey: ['agent-usage'] });
            closeModal();
          }}
        />
      )}
    </div>
  );
};

/* ─── Agent card ───────────────────────────────────────────────────────── */

const AgentCard: React.FC<{
  agent: Agent;
  onChat: () => void;
  onEdit?: () => void;
  onDelete?: () => void;
}> = ({ agent, onChat, onEdit, onDelete }) => {
  const exportFile = async () => {
    try {
      const text = await agentsService.exportAgent(agent.id);
      const blob = new Blob([text], { type: 'application/x-yaml' });
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `${agent.name.toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '') || 'agent'}.agent.yaml`;
      a.click();
      URL.revokeObjectURL(url);
    } catch {
      toast.error('Could not export this agent');
    }
  };
  const toolLabel =
    !agent.allowed_tools || agent.allowed_tools.length === 0
      ? 'All tools'
      : `${agent.allowed_tools.length} tool${agent.allowed_tools.length === 1 ? '' : 's'}`;

  return (
    <div className="card flex flex-col h-full hover:shadow-md transition-shadow">
      <div className="flex items-start justify-between">
        <div className="flex items-center gap-3 min-w-0">
          {agent.icon ? <span className="text-3xl leading-none">{agent.icon}</span> : null}
          <div className="min-w-0">
            <h3 className="font-semibold text-gray-900 dark:text-white truncate">{agent.name}</h3>
            <span className="text-xs text-gray-500 dark:text-gray-400">{toolLabel}</span>
          </div>
        </div>
        {agent.is_public && !agent.is_owner && (
          <span className="badge badge-primary shrink-0">Starter</span>
        )}
      </div>

      <p className="mt-3 text-sm text-gray-600 dark:text-gray-400 line-clamp-3 flex-1">
        {agent.description || 'No description.'}
      </p>

      <div className="mt-4 flex items-center gap-2">
        <button onClick={onChat} className="btn btn-primary btn-sm inline-flex items-center gap-1.5 flex-1 justify-center">
          <ChatBubbleLeftRightIcon className="h-4 w-4" />
          Chat
        </button>
        <button onClick={exportFile} aria-label={`Export ${agent.name}`} title="Export as YAML" className="btn btn-outline btn-sm px-2.5">
          <ArrowDownTrayIcon className="h-4 w-4" />
        </button>
        {onEdit && (
          <button onClick={onEdit} aria-label="Edit agent" className="btn btn-outline btn-sm px-2.5">
            <PencilSquareIcon className="h-4 w-4" />
          </button>
        )}
        {onDelete && (
          <button
            onClick={onDelete}
            aria-label="Delete agent"
            className="btn btn-outline btn-sm px-2.5 text-red-600 hover:bg-red-50 dark:hover:bg-red-900/20"
          >
            <TrashIcon className="h-4 w-4" />
          </button>
        )}
      </div>
    </div>
  );
};

/* ─── Create / edit modal ──────────────────────────────────────────────── */

const AgentFormModal: React.FC<{
  agent: Agent | null;
  tools: AgentTool[];
  onClose: () => void;
  onSaved: () => void;
}> = ({ agent, tools, onClose, onSaved }) => {
  const [form, setForm] = useState<AgentWriteInput>(
    agent
      ? {
          name: agent.name,
          description: agent.description,
          system_prompt: agent.system_prompt,
          allowed_tools: agent.allowed_tools || [],
          temperature: agent.temperature,
          icon: agent.icon || '🤖',
        }
      : { ...EMPTY_FORM }
  );

  const saveMut = useMutation({
    mutationFn: (payload: AgentWriteInput) =>
      agent ? agentsService.updateAgent(agent.id, payload) : agentsService.createAgent(payload),
    onSuccess: () => {
      toast.success(agent ? 'Agent updated' : 'Agent created');
      onSaved();
    },
    onError: (e: any) => {
      const data = e?.response?.data;
      const msg =
        (data && (data.detail || data.name?.[0] || data.system_prompt?.[0])) ||
        'Could not save agent';
      toast.error(msg);
    },
  });

  const toolsByCategory = useMemo(() => {
    const grouped: Record<string, AgentTool[]> = {};
    for (const t of tools) {
      (grouped[t.category] = grouped[t.category] || []).push(t);
    }
    return grouped;
  }, [tools]);

  const selected = new Set(form.allowed_tools || []);
  const toggleTool = (name: string) => {
    const next = new Set(selected);
    if (next.has(name)) next.delete(name);
    else next.add(name);
    setForm({ ...form, allowed_tools: Array.from(next) });
  };

  const submit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!form.name.trim()) {
      toast.error('Please give your agent a name');
      return;
    }
    saveMut.mutate({ ...form, name: form.name.trim() });
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-4" onClick={onClose}>
      <div
        className="bg-white dark:bg-gray-900 rounded-xl shadow-xl w-full max-w-2xl max-h-[90vh] overflow-y-auto"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="flex items-center justify-between p-5 border-b border-gray-200 dark:border-gray-800 sticky top-0 bg-white dark:bg-gray-900">
          <h2 className="text-lg font-semibold text-gray-900 dark:text-white">
            {agent ? 'Edit agent' : 'Create agent'}
          </h2>
          <button onClick={onClose} aria-label="Close" className="text-gray-400 hover:text-gray-600 dark:hover:text-gray-200">
            <XMarkIcon className="h-6 w-6" />
          </button>
        </div>

        <form onSubmit={submit} className="p-5 space-y-5">
          <div className="flex gap-3">
            <div className="w-20">
              <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">Icon</label>
              <input
                type="text"
                value={form.icon}
                onChange={(e) => setForm({ ...form, icon: e.target.value.slice(0, 4) })}
                className="input text-center text-2xl"
                maxLength={4}
              />
            </div>
            <div className="flex-1">
              <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">Name</label>
              <input
                type="text"
                value={form.name}
                onChange={(e) => setForm({ ...form, name: e.target.value })}
                className="input"
                placeholder="e.g. Blog Post Writer"
                maxLength={120}
                required
              />
            </div>
          </div>

          <div>
            <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">Description</label>
            <input
              type="text"
              value={form.description}
              onChange={(e) => setForm({ ...form, description: e.target.value })}
              className="input"
              placeholder="One line about what this agent does"
            />
          </div>

          <div>
            <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
              Persona / instructions
            </label>
            <textarea
              value={form.system_prompt}
              onChange={(e) => setForm({ ...form, system_prompt: e.target.value })}
              className="input min-h-[120px]"
              placeholder="You are a concise blog writer who… Describe how the agent should behave, its tone, and what it should focus on."
            />
          </div>

          <div>
            <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
              Creativity (temperature): {form.temperature?.toFixed(1)}
            </label>
            <input
              type="range"
              min={0}
              max={1.5}
              step={0.1}
              value={form.temperature}
              onChange={(e) => setForm({ ...form, temperature: parseFloat(e.target.value) })}
              className="w-full"
            />
            <div className="flex justify-between text-xs text-gray-400">
              <span>Precise</span>
              <span>Creative</span>
            </div>
          </div>

          <div>
            <div className="flex items-center justify-between mb-2">
              <label className="block text-sm font-medium text-gray-700 dark:text-gray-300">Tools</label>
              <span className="text-xs text-gray-500 dark:text-gray-400">
                {selected.size === 0 ? 'All available tools' : `${selected.size} selected`}
              </span>
            </div>
            <p className="text-xs text-gray-500 dark:text-gray-400 mb-3">
              Leave everything unchecked to let the agent use every tool your plan allows.
            </p>
            <div className="space-y-4 max-h-64 overflow-y-auto pr-1">
              {Object.entries(toolsByCategory).map(([category, list]) => (
                <div key={category}>
                  <p className="text-xs font-semibold uppercase tracking-wide text-gray-400 mb-1.5">{category}</p>
                  <div className="grid grid-cols-1 sm:grid-cols-2 gap-1.5">
                    {list.map((t) => (
                      <label
                        key={t.name}
                        className={`flex items-start gap-2 text-sm rounded-md px-2 py-1.5 cursor-pointer border ${
                          selected.has(t.name)
                            ? 'border-primary-400 bg-primary-50 dark:bg-primary-900/20'
                            : 'border-transparent hover:bg-gray-50 dark:hover:bg-gray-800'
                        } ${!t.available ? 'opacity-60' : ''}`}
                        title={t.description}
                      >
                        <input
                          type="checkbox"
                          checked={selected.has(t.name)}
                          onChange={() => toggleTool(t.name)}
                          className="mt-0.5"
                        />
                        <span className="min-w-0">
                          <span className="text-gray-800 dark:text-gray-200">{t.name}</span>
                          {t.is_premium && (
                            <span className="ml-1 text-[10px] font-semibold text-amber-600">PRO</span>
                          )}
                        </span>
                      </label>
                    ))}
                  </div>
                </div>
              ))}
              {tools.length === 0 && <p className="text-sm text-gray-500">No tools available.</p>}
            </div>
          </div>

          <div className="flex justify-end gap-2 pt-2">
            <button type="button" onClick={onClose} className="btn btn-outline">
              Cancel
            </button>
            <button type="submit" disabled={saveMut.isPending} className="btn btn-primary">
              {saveMut.isPending ? 'Saving…' : agent ? 'Save changes' : 'Create agent'}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
};

/* ─── States ───────────────────────────────────────────────────────────── */

const GridSkeleton: React.FC = () => (
  <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
    {Array.from({ length: 6 }).map((_, i) => (
      <div key={i} className="card animate-pulse h-40 bg-gray-100 dark:bg-gray-800" />
    ))}
  </div>
);

const ErrorState: React.FC<{ onRetry: () => void }> = ({ onRetry }) => (
  <div className="card text-center py-12">
    <p className="text-gray-600 dark:text-gray-400 mb-4">Couldn't load your agents.</p>
    <button onClick={onRetry} className="btn btn-primary">
      Try again
    </button>
  </div>
);

const EmptyMine: React.FC<{ onCreate: () => void }> = ({ onCreate }) => (
  <div className="card text-center py-10 border-dashed">
    <SparklesIcon className="mx-auto h-10 w-10 text-gray-400 mb-3" />
    <p className="text-gray-700 dark:text-gray-300 font-medium">You haven't created any agents yet</p>
    <p className="text-sm text-gray-500 dark:text-gray-400 mt-1 mb-4">
      Create a specialist assistant, or start from a starter agent below.
    </p>
    <button onClick={onCreate} className="btn btn-primary inline-flex items-center gap-2">
      <PlusIcon className="h-5 w-5" />
      Create your first agent
    </button>
  </div>
);

export default AgentsPage;
