/**
 * AgentFlow — a live visual timeline of what the agent is doing on the current
 * turn: understanding the request, thinking, calling MCP tools (with which tool
 * and how long), and answering. Driven by the `stage` / `tool_result` SSE
 * events surfaced through `useAgentChat`.
 */

import React from 'react';
import { CheckCircleIcon, ExclamationCircleIcon } from '@heroicons/react/24/solid';
import {
  SparklesIcon,
  CpuChipIcon,
  WrenchScrewdriverIcon,
  PencilSquareIcon,
} from '@heroicons/react/24/outline';
import { FlowStep } from '../../hooks/useAgentChat';

const STAGE_ICON: Record<string, React.ComponentType<any>> = {
  start: SparklesIcon,
  analyzing: CpuChipIcon,
  tool: WrenchScrewdriverIcon,
  responding: PencilSquareIcon,
};

const AgentFlow: React.FC<{ steps: FlowStep[]; availableTools: string[] }> = ({
  steps,
  availableTools,
}) => {
  if (steps.length === 0 && availableTools.length === 0) return null;

  return (
    <div className="rounded-xl border border-gray-200 dark:border-gray-800 bg-white dark:bg-gray-900 p-4">
      <h3 className="text-xs font-semibold uppercase tracking-wide text-gray-500 dark:text-gray-400 mb-3">
        Agent flow
      </h3>

      {availableTools.length > 0 && (
        <div className="mb-4">
          <p className="text-[11px] text-gray-400 mb-1.5">Toolkit ({availableTools.length})</p>
          <div className="flex flex-wrap gap-1">
            {availableTools.slice(0, 12).map((t) => (
              <span
                key={t}
                className="rounded-md bg-gray-100 dark:bg-gray-800 px-1.5 py-0.5 text-[10px] font-medium text-gray-600 dark:text-gray-300"
              >
                {t}
              </span>
            ))}
            {availableTools.length > 12 && (
              <span className="text-[10px] text-gray-400">+{availableTools.length - 12}</span>
            )}
          </div>
        </div>
      )}

      <ol className="relative space-y-1">
        {steps.map((step, i) => {
          const Icon = STAGE_ICON[step.stage] || CpuChipIcon;
          const isLast = i === steps.length - 1;
          return (
            <li key={step.id} className="relative flex gap-3 pb-1">
              {/* connector line */}
              {!isLast && (
                <span
                  className="absolute left-[11px] top-6 bottom-0 w-px bg-gray-200 dark:bg-gray-700"
                  aria-hidden
                />
              )}
              {/* node */}
              <span
                className={[
                  'relative z-10 flex h-6 w-6 shrink-0 items-center justify-center rounded-full border',
                  step.status === 'active'
                    ? 'border-primary-500 bg-primary-50 dark:bg-primary-900/30'
                    : step.status === 'error'
                    ? 'border-red-400 bg-red-50 dark:bg-red-900/20'
                    : 'border-green-400 bg-green-50 dark:bg-green-900/20',
                ].join(' ')}
              >
                {step.status === 'active' ? (
                  <Icon className="h-3.5 w-3.5 text-primary-600 animate-pulse" />
                ) : step.status === 'error' ? (
                  <ExclamationCircleIcon className="h-4 w-4 text-red-500" />
                ) : (
                  <CheckCircleIcon className="h-4 w-4 text-green-500" />
                )}
              </span>

              {/* label */}
              <div className="min-w-0 flex-1 pt-0.5">
                <p
                  className={[
                    'text-sm truncate',
                    step.status === 'active'
                      ? 'font-medium text-gray-900 dark:text-white'
                      : 'text-gray-600 dark:text-gray-400',
                  ].join(' ')}
                >
                  {step.label}
                  {step.status === 'active' && <span className="ml-1 animate-pulse">…</span>}
                </p>
                {step.tool && (
                  <p className="text-[11px] text-gray-400">
                    <code>{step.tool}</code>
                    {typeof step.durationMs === 'number' && step.status !== 'active'
                      ? ` · ${(step.durationMs / 1000).toFixed(1)}s`
                      : ''}
                  </p>
                )}
              </div>
            </li>
          );
        })}
      </ol>
    </div>
  );
};

export default AgentFlow;
