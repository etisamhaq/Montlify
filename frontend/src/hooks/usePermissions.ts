import { useCallback } from 'react';
import { useAuthStore } from '../store/authStore';
import { AppPermission } from '../types/auth';

/**
 * Role/permission checks for the UI. These only decide what to *show* —
 * the API enforces every rule independently.
 */
export function usePermissions() {
  const user = useAuthStore((s) => s.user);
  const permissions = user?.permissions || [];
  const roles = user?.roles || [];

  const can = useCallback(
    (...perms: AppPermission[]) => perms.every((p) => permissions.includes(p)),
    [permissions]
  );
  const canAny = useCallback(
    (...perms: AppPermission[]) => perms.some((p) => permissions.includes(p)),
    [permissions]
  );
  const hasRole = useCallback((role: string) => roles.includes(role), [roles]);

  return {
    can,
    canAny,
    hasRole,
    roles,
    permissions,
    /** Has any staff power (shows the Admin menu). */
    isStaff: permissions.length > 0,
    mfaEnabled: !!user?.mfa_enabled,
  };
}
