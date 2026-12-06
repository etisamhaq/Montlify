import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { toast } from 'react-hot-toast';
import { MagnifyingGlassIcon, ShieldCheckIcon } from '@heroicons/react/24/outline';
import { adminService, AdminUser } from '../../services/admin';
import { usePermissions } from '../../hooks/usePermissions';
import { useAuthStore } from '../../store/authStore';
import { usePageTitle } from '../../hooks/usePageTitle';

const errorText = (err: any, fallback: string) => err?.response?.data?.detail || fallback;

const RoleChip: React.FC<{ name: string }> = ({ name }) => (
  <span className="inline-flex items-center rounded-full bg-primary-50 px-2 py-0.5 text-xs font-medium text-primary-700 dark:bg-primary-900/30 dark:text-primary-300">
    {name}
  </span>
);

const AdminUsersPage: React.FC = () => {
  usePageTitle('Users & roles');
  const queryClient = useQueryClient();
  const me = useAuthStore((s) => s.user);
  const { can } = usePermissions();
  const canManageRoles = can('manage_user_roles');
  const isSuperuser = !!me?.roles?.includes('superuser');

  const [search, setSearch] = useState('');
  const [query, setQuery] = useState('');
  const [roleFilter, setRoleFilter] = useState('');
  const [page, setPage] = useState(1);

  const { data: roles } = useQuery({
    queryKey: ['admin-roles'],
    queryFn: () => adminService.listRoles(),
    enabled: canManageRoles,
  });
  const { data, isLoading } = useQuery({
    queryKey: ['admin-users', query, roleFilter, page],
    queryFn: () => adminService.listUsers({ search: query, role: roleFilter, page }),
  });

  const invalidate = () => {
    queryClient.invalidateQueries({ queryKey: ['admin-users'] });
    queryClient.invalidateQueries({ queryKey: ['admin-roles'] });
  };

  const roleMutation = useMutation({
    mutationFn: (v: { user: AdminUser; role: string; action: 'add' | 'remove' }) =>
      adminService.changeRole(v.user.id, v.role, v.action),
    onSuccess: (_, v) => {
      toast.success(`${v.action === 'add' ? 'Granted' : 'Removed'} ${v.role} for ${v.user.email}`);
      invalidate();
    },
    onError: (err) => toast.error(errorText(err, 'Role change failed')),
  });

  const statusMutation = useMutation({
    mutationFn: (v: { user: AdminUser; active: boolean }) => adminService.setActive(v.user.id, v.active),
    onSuccess: (_, v) => {
      toast.success(v.active ? 'User reactivated' : 'User deactivated and signed out');
      invalidate();
    },
    onError: (err) => toast.error(errorText(err, 'Status change failed')),
  });

  const revokeMutation = useMutation({
    mutationFn: (user: AdminUser) => adminService.revokeSessions(user.id),
    onSuccess: () => toast.success('User signed out of all devices'),
    onError: (err) => toast.error(errorText(err, 'Could not revoke sessions')),
  });

  const toggleRole = (user: AdminUser, role: string) => {
    const action = user.roles.includes(role) ? 'remove' : 'add';
    const verb = action === 'add' ? 'Grant' : 'Remove';
    if (window.confirm(`${verb} the "${role}" role ${action === 'add' ? 'to' : 'from'} ${user.email}?`)) {
      roleMutation.mutate({ user, role, action });
    }
  };

  const roleEditable = (user: AdminUser, role: string) =>
    canManageRoles && user.id !== me?.id && (!user.is_superuser || isSuperuser) &&
    (role !== 'admin' || isSuperuser);

  const totalPages = data ? Math.max(1, Math.ceil(data.count / 20)) : 1;

  return (
    <div className="mx-auto max-w-7xl px-4 py-8 sm:px-6 lg:px-8">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="text-3xl font-bold text-gray-900 dark:text-white">Users &amp; roles</h1>
          <p className="mt-1 text-gray-600 dark:text-gray-400">
            Grant staff roles, deactivate accounts and sign users out. Every change is audited.
          </p>
        </div>
        {can('view_audit_log') && (
          <Link to="/admin/audit-log" className="btn btn-secondary">View audit log</Link>
        )}
      </div>

      {roles && (
        <div className="mt-6 grid gap-4 sm:grid-cols-3">
          {roles.map((r) => (
            <div key={r.name} className="card">
              <div className="flex items-center justify-between">
                <h2 className="font-semibold capitalize text-gray-900 dark:text-white">{r.name}</h2>
                <span className="text-sm text-gray-500">{r.member_count} member(s)</span>
              </div>
              <p className="mt-1 text-sm text-gray-600 dark:text-gray-400">{r.description}</p>
            </div>
          ))}
        </div>
      )}

      <form
        className="mt-6 flex flex-wrap gap-3"
        onSubmit={(e) => { e.preventDefault(); setPage(1); setQuery(search.trim()); }}
      >
        <div className="relative min-w-0 flex-1">
          <MagnifyingGlassIcon className="pointer-events-none absolute left-3 top-1/2 h-5 w-5 -translate-y-1/2 text-gray-400" />
          <input className="input pl-10" placeholder="Search by email or name"
            value={search} onChange={(e) => setSearch(e.target.value)} />
        </div>
        <select className="input w-auto" value={roleFilter}
          onChange={(e) => { setRoleFilter(e.target.value); setPage(1); }}>
          <option value="">All users</option>
          <option value="any">Any staff role</option>
          {(roles || []).map((r) => <option key={r.name} value={r.name}>{r.name}</option>)}
        </select>
        <button type="submit" className="btn btn-primary">Search</button>
      </form>

      <div className="mt-6 overflow-x-auto rounded-xl border border-gray-200 dark:border-gray-700">
        <table className="min-w-full divide-y divide-gray-200 text-sm dark:divide-gray-700">
          <thead className="bg-gray-50 dark:bg-gray-800">
            <tr className="text-left text-gray-600 dark:text-gray-300">
              <th className="px-4 py-3 font-medium">User</th>
              <th className="px-4 py-3 font-medium">Roles</th>
              <th className="px-4 py-3 font-medium">Status</th>
              <th className="px-4 py-3 font-medium">Actions</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-gray-200 bg-white dark:divide-gray-700 dark:bg-gray-900">
            {isLoading && (
              <tr><td colSpan={4} className="px-4 py-6 text-center text-gray-500">Loading…</td></tr>
            )}
            {data?.results.length === 0 && (
              <tr><td colSpan={4} className="px-4 py-6 text-center text-gray-500">No users found.</td></tr>
            )}
            {data?.results.map((u) => (
              <tr key={u.id} className="align-top">
                <td className="px-4 py-3">
                  <div className="font-medium text-gray-900 dark:text-white">{u.email}</div>
                  <div className="text-gray-500">{u.full_name !== u.email ? u.full_name : ''}</div>
                  <div className="mt-1 flex items-center gap-2 text-xs text-gray-500">
                    <span className="uppercase">{u.plan}</span>
                    {u.mfa_enabled && (
                      <span className="inline-flex items-center gap-1 text-green-600">
                        <ShieldCheckIcon className="h-3.5 w-3.5" /> 2FA
                      </span>
                    )}
                  </div>
                </td>
                <td className="px-4 py-3">
                  <div className="flex flex-wrap gap-1">
                    {u.is_superuser && <RoleChip name="superuser" />}
                    {u.roles.map((r) => <RoleChip key={r} name={r} />)}
                    {!u.is_superuser && u.roles.length === 0 && <span className="text-gray-400">—</span>}
                  </div>
                  {canManageRoles && (
                    <div className="mt-2 flex flex-wrap gap-2">
                      {(roles || []).map((r) => (
                        <label key={r.name}
                          className={`inline-flex items-center gap-1 text-xs ${roleEditable(u, r.name) ? 'text-gray-700 dark:text-gray-300' : 'text-gray-400'}`}>
                          <input type="checkbox" checked={u.roles.includes(r.name)}
                            disabled={!roleEditable(u, r.name) || roleMutation.isPending}
                            onChange={() => toggleRole(u, r.name)} />
                          {r.name}
                        </label>
                      ))}
                    </div>
                  )}
                </td>
                <td className="px-4 py-3">
                  {u.is_active
                    ? <span className="text-green-600">Active</span>
                    : <span className="text-red-600">Deactivated</span>}
                </td>
                <td className="px-4 py-3">
                  {u.id !== me?.id && (
                    <div className="flex flex-wrap gap-2">
                      <button type="button" className="btn btn-ghost btn-sm"
                        onClick={() => window.confirm(`Sign ${u.email} out of all devices?`) && revokeMutation.mutate(u)}>
                        Sign out
                      </button>
                      <button type="button"
                        className={u.is_active ? 'btn btn-danger btn-sm' : 'btn btn-secondary btn-sm'}
                        onClick={() => window.confirm(`${u.is_active ? 'Deactivate' : 'Reactivate'} ${u.email}?`) &&
                          statusMutation.mutate({ user: u, active: !u.is_active })}>
                        {u.is_active ? 'Deactivate' : 'Reactivate'}
                      </button>
                    </div>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {data && data.count > 20 && (
        <div className="mt-4 flex items-center justify-between text-sm text-gray-600 dark:text-gray-400">
          <span>Page {page} of {totalPages} · {data.count} users</span>
          <div className="flex gap-2">
            <button type="button" className="btn btn-secondary btn-sm" disabled={!data.previous}
              onClick={() => setPage((p) => p - 1)}>Previous</button>
            <button type="button" className="btn btn-secondary btn-sm" disabled={!data.next}
              onClick={() => setPage((p) => p + 1)}>Next</button>
          </div>
        </div>
      )}
    </div>
  );
};

export default AdminUsersPage;
