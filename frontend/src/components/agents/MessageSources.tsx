import React from 'react';
import type { AgentSource } from '../../services/agents';
import { safeComponents } from './SafeMarkdown';

const SourceLink = safeComponents.a;

const MessageSources: React.FC<{ sources?: AgentSource[] }> = ({ sources }) => {
  if (!sources?.length) return null;
  return (
    <div className="mt-3 border-t border-gray-200 pt-2 text-xs dark:border-gray-700">
      <span className="font-semibold">Sources</span>
      <ol aria-label="Sources" className="mt-1 mb-0 list-decimal space-y-1 pl-5">
        {sources.map(({ url, title }) => (
          <li key={url}>
            <SourceLink href={url}>{title}</SourceLink>
          </li>
        ))}
      </ol>
    </div>
  );
};

export default MessageSources;
