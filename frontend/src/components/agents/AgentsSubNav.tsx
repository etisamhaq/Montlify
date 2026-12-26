/**
 * Tabs linking the agent hub pages: agents, memory, files, routines and
 * connected accounts.
 */

import React from 'react';
import { NavLink } from 'react-router-dom';

const TABS = [
  { to: '/agents', label: 'Agents', end: true },
  { to: '/agents/memory', label: 'Memory' },
  { to: '/agents/files', label: 'My Files' },
  { to: '/agents/routines', label: 'Routines' },
  { to: '/agents/connections', label: 'Connections' },
];

const AgentsSubNav: React.FC = () => (
  <nav aria-label="Agent pages" className="mb-6 border-b border-gray-200 dark:border-gray-800">
    <ul className="flex gap-1 overflow-x-auto -mb-px">
      {TABS.map((tab) => (
        <li key={tab.to}>
          <NavLink
            to={tab.to}
            end={tab.end}
            className={({ isActive }) =>
              `inline-block whitespace-nowrap px-3 py-2 text-sm font-medium border-b-2 transition-colors ${
                isActive
                  ? 'border-primary-600 text-primary-700 dark:text-primary-300'
                  : 'border-transparent text-gray-600 dark:text-gray-400 hover:text-gray-900 dark:hover:text-gray-200'
              }`
            }
          >
            {tab.label}
          </NavLink>
        </li>
      ))}
    </ul>
  </nav>
);

export default AgentsSubNav;
