import React, { useMemo, useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { adminService, UsageDay, UsageReport } from '../../services/admin';
import { usePageTitle } from '../../hooks/usePageTitle';

const PERIODS = [
  { days: 7, label: 'Last 7 days' },
  { days: 30, label: 'Last 30 days' },
  { days: 90, label: 'Last 90 days' },
  { days: 365, label: 'Last 12 months' },
];

export const formatUsd = (value: number): string => {
  if (!value) return '$0.00';
  if (value < 0.01) return `$${value.toFixed(4)}`;
  return `$${value.toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;
};

export const formatNumber = (value: number): string => {
  if (value >= 1_000_000) return `${(value / 1_000_000).toFixed(1)}M`;
  if (value >= 10_000) return `${(value / 1_000).toFixed(1)}k`;
  return value.toLocaleString();
};

const pct = (part: number, whole: number) => (whole ? `${Math.round((part / whole) * 100)}%` : '0%');

const Stat: React.FC<{ label: string; value: string; hint?: string }> = ({ label, value, hint }) => (
  <div className="rounded-xl border border-gray-200 bg-white p-4 dark:border-gray-700 dark:bg-gray-900">
    <div className="text-sm text-gray-500 dark:text-gray-400">{label}</div>
    <div className="mt-1 text-2xl font-semibold text-gray-900 dark:text-white">{value}</div>
    {hint && <div className="mt-1 text-xs text-gray-500 dark:text-gray-400">{hint}</div>}
  </div>
);

const Est: React.FC = () => (
  <span title="Includes runs from before token metering; cost estimated from text length"
    className="ml-1 cursor-help text-amber-600 dark:text-amber-400">*</span>
);

type Metric = 'cost_usd' | 'runs';

const DailyChart: React.FC<{ days: UsageDay[]; metric: Metric }> = ({ days, metric }) => {
  const values = days.map((d) => (metric === 'cost_usd' ? d.cost_usd : d.tool_runs + d.agent_runs));
  const max = Math.max(...values, 0);
  return (
    <div>
      <div className="flex h-40 items-end gap-px" role="img"
        aria-label={metric === 'cost_usd' ? 'Daily cost' : 'Daily runs'}>
        {days.map((d, i) => {
          const v = values[i];
          const label = metric === 'cost_usd'
            ? `${d.date}: ${formatUsd(v)}`
            : `${d.date}: ${d.tool_runs} tool runs, ${d.agent_runs} agent runs`;
          return (
            <div key={d.date} className="group relative flex h-full flex-1 items-end" title={label}
              data-testid="usage-bar">
              <div className="w-full rounded-t bg-primary-500/80 group-hover:bg-primary-600 dark:bg-primary-400/80"
                style={{ height: max ? `${Math.max((v / max) * 100, v ? 2 : 0)}%` : '0%' }} />
            </div>
          );
        })}
      </div>
      <div className="mt-2 flex justify-between text-xs text-gray-500 dark:text-gray-400">
        <span>{days[0]?.date}</span>
        <span>{days[days.length - 1]?.date}</span>
      </div>
    </div>
  );
};

const Table: React.FC<{ head: string[]; children: React.ReactNode; empty: boolean }> = ({ head, children, empty }) => (
  <div className="overflow-x-auto rounded-xl border border-gray-200 dark:border-gray-700">
    <table className="min-w-full divide-y divide-gray-200 text-sm dark:divide-gray-700">
      <thead className="bg-gray-50 dark:bg-gray-800">
        <tr className="text-left text-gray-600 dark:text-gray-300">
          {head.map((h) => <th key={h} className="whitespace-nowrap px-4 py-3 font-medium">{h}</th>)}
        </tr>
      </thead>
      <tbody className="divide-y divide-gray-200 bg-white dark:divide-gray-700 dark:bg-gray-900">
        {empty
          ? <tr><td colSpan={head.length} className="px-4 py-6 text-center text-gray-500">No usage in this period.</td></tr>
          : children}
      </tbody>
    </table>
  </div>
);

const td = 'whitespace-nowrap px-4 py-3 text-gray-700 dark:text-gray-300';

const UsageDashboardPage: React.FC = () => {
  usePageTitle('Usage & costs');
  const [days, setDays] = useState(30);
  const [metric, setMetric] = useState<Metric>('cost_usd');

  const { data, isLoading, isError, refetch, isFetching } = useQuery<UsageReport>({
    queryKey: ['admin-usage', days],
    queryFn: () => adminService.usage(days),
  });

  const s = data?.summary;
  const costPerActiveUser = useMemo(
    () => (s && s.active_users ? s.total_cost_usd / s.active_users : 0),
    [s],
  );

  return (
    <div className="mx-auto max-w-7xl px-4 py-8 sm:px-6 lg:px-8">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="text-3xl font-bold text-gray-900 dark:text-white">Usage &amp; costs</h1>
          <p className="mt-1 text-gray-600 dark:text-gray-400">
            Who uses what, and what it costs in AI spend. Costs are estimates from token counts.
          </p>
        </div>
        <div className="flex items-center gap-2">
          <select className="input w-auto" aria-label="Period" value={days}
            onChange={(e) => setDays(Number(e.target.value))}>
            {PERIODS.map((p) => <option key={p.days} value={p.days}>{p.label}</option>)}
          </select>
          <button type="button" className="btn btn-secondary" onClick={() => refetch()} disabled={isFetching}>
            {isFetching ? 'Refreshing…' : 'Refresh'}
          </button>
        </div>
      </div>

      {isLoading && <p className="mt-8 text-gray-500">Loading…</p>}
      {isError && (
        <p className="mt-8 rounded-lg bg-red-50 p-4 text-red-700 dark:bg-red-900/30 dark:text-red-300">
          Couldn't load usage data. Try again.
        </p>
      )}

      {data && s && (
        <>
          <div className="mt-6 grid grid-cols-2 gap-4 lg:grid-cols-3">
            <Stat label="Estimated AI cost" value={formatUsd(s.total_cost_usd)}
              hint={`Tools ${formatUsd(s.tool_cost_usd)} · Agents ${formatUsd(s.agent_cost_usd)}`} />
            <Stat label="Active users" value={formatNumber(s.active_users)}
              hint={`of ${formatNumber(s.total_users)} total · ${formatNumber(s.new_users)} new`} />
            <Stat label="Runs" value={formatNumber(s.tool_runs + s.agent_runs)}
              hint={`${formatNumber(s.tool_runs)} tool · ${formatNumber(s.agent_runs)} agent`} />
            <Stat label="Tokens" value={formatNumber(s.tokens)}
              hint={`${formatUsd(costPerActiveUser)} per active user`} />
            <Stat label="Tool error rate" value={pct(s.tool_errors, s.tool_runs)}
              hint={`${s.tool_errors} failed tool runs`} />
            <Stat label="Agent failure rate" value={pct(s.agent_failures, s.agent_runs)}
              hint={`${s.agent_failures} failed agent runs`} />
          </div>

          {s.unmetered_tool_runs > 0 && (
            <p className="mt-4 rounded-lg bg-amber-50 p-3 text-sm text-amber-800 dark:bg-amber-900/30 dark:text-amber-200">
              <Est /> {s.unmetered_tool_runs} tool runs happened before token metering was added.
              Their cost ({formatUsd(s.estimated_cost_usd)}) is estimated from text length.
            </p>
          )}

          <section className="mt-8 rounded-xl border border-gray-200 bg-white p-4 dark:border-gray-700 dark:bg-gray-900">
            <div className="mb-4 flex items-center justify-between">
              <h2 className="text-lg font-semibold text-gray-900 dark:text-white">Daily</h2>
              <div className="flex gap-1 text-sm">
                {(['cost_usd', 'runs'] as Metric[]).map((m) => (
                  <button key={m} type="button" onClick={() => setMetric(m)}
                    className={`rounded-md px-3 py-1 ${metric === m
                      ? 'bg-primary-600 text-white'
                      : 'text-gray-600 hover:bg-gray-100 dark:text-gray-300 dark:hover:bg-gray-800'}`}>
                    {m === 'cost_usd' ? 'Cost' : 'Runs'}
                  </button>
                ))}
              </div>
            </div>
            <DailyChart days={data.daily} metric={metric} />
          </section>

          <section className="mt-8">
            <h2 className="mb-3 text-lg font-semibold text-gray-900 dark:text-white">Users</h2>
            <Table head={['User', 'Plan', 'Tool runs', 'Agent runs', 'Most used', 'Tokens', 'Cost', 'Last active']}
              empty={data.users.length === 0}>
              {data.users.map((u) => (
                <tr key={u.id}>
                  <td className="px-4 py-3">
                    <div className="text-gray-900 dark:text-white">{u.email}</div>
                    {u.name && <div className="text-xs text-gray-500">{u.name}</div>}
                  </td>
                  <td className={td}>
                    <span className={`rounded-full px-2 py-0.5 text-xs ${u.plan === 'pro'
                      ? 'bg-primary-100 text-primary-700 dark:bg-primary-900/40 dark:text-primary-300'
                      : 'bg-gray-100 text-gray-600 dark:bg-gray-800 dark:text-gray-300'}`}>{u.plan}</span>
                  </td>
                  <td className={td}>{u.tool_runs}</td>
                  <td className={td}>{u.agent_runs}</td>
                  <td className={td}>{u.top_tool || '—'}</td>
                  <td className={td}>{formatNumber(u.tokens)}</td>
                  <td className={td}>{formatUsd(u.cost_usd)}{u.estimated && <Est />}</td>
                  <td className={td}>{u.last_active ? new Date(u.last_active).toLocaleDateString() : '—'}</td>
                </tr>
              ))}
            </Table>
            {data.users.length >= 50 && (
              <p className="mt-2 text-xs text-gray-500">Showing the top 50 users by cost.</p>
            )}
          </section>

          <section className="mt-8">
            <h2 className="mb-3 text-lg font-semibold text-gray-900 dark:text-white">Tools</h2>
            <Table head={['Tool', 'Runs', 'Users', 'Errors', 'Avg time', 'Tokens', 'Cost']}
              empty={data.tools.length === 0}>
              {data.tools.map((t) => (
                <tr key={t.slug}>
                  <td className="px-4 py-3 text-gray-900 dark:text-white">{t.name}</td>
                  <td className={td}>{t.runs}</td>
                  <td className={td}>{t.users}</td>
                  <td className={td}>{t.errors ? `${t.errors} (${pct(t.errors, t.runs)})` : '0'}</td>
                  <td className={td}>{t.avg_seconds.toFixed(1)}s</td>
                  <td className={td}>{formatNumber(t.tokens)}</td>
                  <td className={td}>{formatUsd(t.cost_usd)}{t.estimated && <Est />}</td>
                </tr>
              ))}
            </Table>
          </section>

          <section className="mt-8">
            <h2 className="mb-3 text-lg font-semibold text-gray-900 dark:text-white">Agent models</h2>
            <Table head={['Provider', 'Model', 'Runs', 'Failed', 'Input tokens', 'Output tokens', 'Cost']}
              empty={data.agent_models.length === 0}>
              {data.agent_models.map((m) => (
                <tr key={`${m.provider}/${m.model}`}>
                  <td className={td}>{m.provider}</td>
                  <td className="px-4 py-3 font-mono text-xs text-gray-900 dark:text-gray-100">{m.model}</td>
                  <td className={td}>{m.runs}</td>
                  <td className={td}>{m.failed}</td>
                  <td className={td}>{formatNumber(m.prompt_tokens)}</td>
                  <td className={td}>{formatNumber(m.completion_tokens)}</td>
                  <td className={td}>{formatUsd(m.cost_usd)}</td>
                </tr>
              ))}
            </Table>
          </section>

          <p className="mt-6 text-xs text-gray-500 dark:text-gray-400">
            Generated {new Date(data.generated_at).toLocaleString()}. Costs use list prices per model and
            don't include hosting or free-tier credits.
          </p>
        </>
      )}
    </div>
  );
};

export default UsageDashboardPage;
