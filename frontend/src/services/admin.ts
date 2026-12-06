import { apiClient } from './api';

export interface RoleInfo {
  name: string;
  description: string;
  permissions: string[];
  member_count: number;
}

export interface AdminUser {
  id: string;
  email: string;
  full_name: string;
  is_active: boolean;
  is_staff: boolean;
  is_superuser: boolean;
  is_verified: boolean;
  roles: string[];
  mfa_enabled: boolean;
  plan: 'free' | 'pro';
  date_joined: string;
  last_login: string | null;
}

export interface AuditEvent {
  id: string;
  created_at: string;
  actor: string | null;
  actor_email: string;
  action: string;
  target_type: string;
  target_id: string;
  target_repr: string;
  metadata: Record<string, any>;
  ip_address: string | null;
  user_agent: string;
}

export interface Paginated<T> {
  count: number;
  next: string | null;
  previous: string | null;
  results: T[];
}

export interface UsageSummary {
  total_users: number;
  new_users: number;
  active_users: number;
  tool_runs: number;
  tool_errors: number;
  agent_runs: number;
  agent_failures: number;
  tokens: number;
  tool_cost_usd: number;
  agent_cost_usd: number;
  total_cost_usd: number;
  estimated_cost_usd: number;
  unmetered_tool_runs: number;
}

export interface UsageDay {
  date: string;
  tool_runs: number;
  agent_runs: number;
  cost_usd: number;
}

export interface UsageByTool {
  name: string;
  slug: string;
  runs: number;
  users: number;
  errors: number;
  tokens: number;
  cost_usd: number;
  estimated: boolean;
  avg_seconds: number;
}

export interface UsageByModel {
  provider: string;
  model: string;
  runs: number;
  failed: number;
  prompt_tokens: number;
  completion_tokens: number;
  cost_usd: number;
}

export interface UsageByUser {
  id: string;
  email: string;
  name: string;
  plan: 'free' | 'pro';
  tool_runs: number;
  agent_runs: number;
  tokens: number;
  cost_usd: number;
  estimated: boolean;
  top_tool: string | null;
  last_active: string | null;
}

export interface UsageReport {
  days: number;
  since: string;
  generated_at: string;
  summary: UsageSummary;
  daily: UsageDay[];
  tools: UsageByTool[];
  agent_models: UsageByModel[];
  users: UsageByUser[];
}

const qs = (params: Record<string, string | number | undefined>) => {
  const p = new URLSearchParams();
  Object.entries(params).forEach(([k, v]) => {
    if (v !== undefined && v !== '') p.append(k, String(v));
  });
  const s = p.toString();
  return s ? `?${s}` : '';
};

export const adminService = {
  listRoles: () => apiClient.get<RoleInfo[]>('/auth/admin/roles/'),

  listUsers: (params: { search?: string; role?: string; page?: number }) =>
    apiClient.get<Paginated<AdminUser>>(`/auth/admin/users/${qs(params)}`),

  changeRole: (userId: string, role: string, action: 'add' | 'remove') =>
    apiClient.post<AdminUser>(`/auth/admin/users/${userId}/roles/`, { role, action }),

  setActive: (userId: string, is_active: boolean) =>
    apiClient.post<AdminUser>(`/auth/admin/users/${userId}/status/`, { is_active }),

  revokeSessions: (userId: string) =>
    apiClient.post(`/auth/admin/users/${userId}/revoke-sessions/`, {}),

  auditLog: (params: { action?: string; actor?: string; target_id?: string; page?: number }) =>
    apiClient.get<Paginated<AuditEvent>>(`/auth/admin/audit-log/${qs(params)}`),

  usage: (days: number) => apiClient.get<UsageReport>(`/auth/admin/usage/${qs({ days })}`),
};
