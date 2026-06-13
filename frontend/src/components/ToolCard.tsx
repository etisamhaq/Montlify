import React from 'react';
import { Link } from 'react-router-dom';
import {
  LockClosedIcon,
  ArrowRightIcon,
  ArrowTopRightOnSquareIcon,
} from '@heroicons/react/24/outline';
import { useAuthStore } from '../store/authStore';
import { getToolIcon } from '../utils/toolIcons';

interface Tool {
  id: string;
  name: string;
  slug: string;
  description: string;
  category: string;
  icon: string;
  is_premium: boolean;
  is_implemented: boolean;
  usage_count: number;
  external_url?: string;
  user_has_access: boolean;
}

interface ToolCardProps {
  tool: Tool;
}

const ToolCard: React.FC<ToolCardProps> = ({ tool }) => {
  const { isAuthenticated } = useAuthStore();
  const Icon = getToolIcon(tool.icon);

  const canUseTool = tool.user_has_access;

  return (
    <div
      className={`card card-hover flex h-full flex-col ${!canUseTool ? 'opacity-95' : ''}`}
    >
      <div className="mb-4 flex items-start justify-between">
        <div
          className={`flex h-12 w-12 items-center justify-center rounded-xl transition-colors ${
            canUseTool
              ? 'bg-gradient-to-br from-primary-50 to-accent-50 dark:from-primary-900/40 dark:to-accent-900/30'
              : 'bg-gray-100 dark:bg-gray-700/60'
          }`}
        >
          <Icon
            className={`h-6 w-6 ${
              canUseTool
                ? 'text-primary-600 dark:text-primary-400'
                : 'text-gray-400 dark:text-gray-500'
            }`}
          />
        </div>
        <div className="flex gap-1.5">
          {!tool.is_implemented && (
            <span className="badge badge-neutral">Coming Soon</span>
          )}
          {tool.is_premium && (
            <span className="badge badge-warning">⭐ Pro</span>
          )}
        </div>
      </div>

      <h3 className="mb-1.5 text-lg font-semibold text-gray-900 dark:text-white">
        {tool.name}
      </h3>

      <p className="mb-4 flex-grow text-sm leading-relaxed text-gray-600 dark:text-gray-400">
        {tool.description}
      </p>

      <div className="mt-auto">
        <div className="mb-3 text-xs font-medium text-gray-400 dark:text-gray-500">
          Used {tool.usage_count.toLocaleString()} times
        </div>

        {!tool.is_implemented ? (
          <button
            disabled
            className="btn btn-secondary w-full cursor-not-allowed opacity-75"
          >
            Coming Soon
          </button>
        ) : !isAuthenticated ? (
          <Link to="/login" className="btn btn-primary w-full">
            Login to Use
          </Link>
        ) : canUseTool ? (
          tool.external_url ? (
            <a
              href={tool.external_url}
              target="_blank"
              rel="noopener noreferrer"
              className="btn btn-primary w-full"
            >
              Use Tool
              <ArrowTopRightOnSquareIcon className="h-4 w-4" />
            </a>
          ) : (
            <Link to={`/tools/${tool.slug}`} className="btn btn-primary w-full group">
              Use Tool
              <ArrowRightIcon className="h-4 w-4 transition-transform group-hover:translate-x-0.5" />
            </Link>
          )
        ) : (
          <Link to="/pricing" className="btn btn-secondary w-full">
            <LockClosedIcon className="h-4 w-4" />
            Upgrade to Pro
          </Link>
        )}
      </div>
    </div>
  );
};

export default ToolCard;
