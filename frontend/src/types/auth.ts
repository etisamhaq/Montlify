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
  avatar?: string;
  bio?: string;
  preferred_language: string;
  email_notifications: boolean;
  dark_mode: boolean;
  is_pro: boolean;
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
}

export interface AuthTokens {
  access: string;
  refresh: string;
}

export interface AuthState {
  user: User | null;
  isAuthenticated: boolean;
  isLoading: boolean;
  error: string | null;
}