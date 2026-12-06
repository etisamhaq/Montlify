export interface User {
  id: string;
  email: string;
  username?: string;
  first_name: string;
  last_name: string;
  is_verified: boolean;
  date_joined: string;
  subscription_tier: 'free' | 'pro';
  monthly_usage_count: number;
  usage_limit: number;
  usage_remaining: number;
  avatar?: string;
  bio?: string;
  preferred_language: string;
  email_notifications: boolean;
  dark_mode: boolean;
  is_pro: boolean;
  is_staff?: boolean;
  referral_code?: string;
  referral_count?: number;
  /** Staff roles, e.g. ['moderator'] ('superuser' for superusers). */
  roles?: string[];
  /** App permissions held via roles, e.g. ['moderate_community']. UI hints only. */
  permissions?: AppPermission[];
  plan?: 'free' | 'pro';
  features?: Record<string, boolean | number | null>;
  mfa_enabled?: boolean;
}

export type AppPermission =
  | 'moderate_community'
  | 'manage_service_requests'
  | 'view_user_content'
  | 'manage_users'
  | 'manage_user_roles'
  | 'view_audit_log'
  | 'bypass_plan_limits'
  | 'view_api_docs'
  | 'manage_billing_config'
  | 'view_usage_analytics';

export interface UsageInfo {
  monthly_usage: number;
  monthly_limit: number;
  remaining: number;
  percentage_used: number;
  is_pro: boolean;
  subscription_tier: string;
  free_tool_slugs: string[];
  premium_tool_slugs: string[];
}

export interface LoginCredentials {
  email: string;
  password: string;
}

export interface RegisterData {
  email: string;
  password: string;
  password_confirm: string;
  first_name?: string;
  last_name?: string;
  username?: string;
  referral_code?: string;
}

export interface AuthTokens {
  /** Short-lived access token. The refresh token is an httpOnly cookie. */
  access: string;
}

/** Returned instead of tokens when the account has two-factor auth enabled. */
export interface MFAChallenge {
  mfa_required: true;
  mfa_token: string;
  is_new_user?: boolean;
  needs_verification?: boolean;
}

export interface AuthState {
  user: User | null;
  isAuthenticated: boolean;
  isLoading: boolean;
  error: string | null;
}