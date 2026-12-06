import React from 'react';
import { Link } from 'react-router-dom';
import { ShieldExclamationIcon } from '@heroicons/react/24/outline';
import { usePermissions } from '../hooks/usePermissions';
import { AppPermission } from '../types/auth';

interface Props {
  /** User needs ANY of these permissions. */
  anyOf: AppPermission[];
  children: React.ReactNode;
}

/** Route/section guard. UI only — the API re-checks every request. */
const RequirePermission: React.FC<Props> = ({ anyOf, children }) => {
  const { canAny } = usePermissions();
  if (canAny(...anyOf)) return <>{children}</>;
  return (
    <div className="mx-auto max-w-lg px-4 py-24 text-center">
      <ShieldExclamationIcon className="mx-auto h-12 w-12 text-gray-400" />
      <h1 className="mt-4 text-2xl font-semibold text-gray-900 dark:text-white">Access denied</h1>
      <p className="mt-2 text-gray-600 dark:text-gray-400">
        Your account doesn't have permission to view this page.
      </p>
      <Link to="/dashboard" className="btn btn-primary mt-6 inline-flex">
        Back to dashboard
      </Link>
    </div>
  );
};

export default RequirePermission;
