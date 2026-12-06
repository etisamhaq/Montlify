import { apiClient } from './api';
import { session } from './session';
import { User, LoginCredentials, RegisterData, AuthTokens, MFAChallenge } from '../types/auth';

export interface AuthResponse {
  user: User;
  tokens: AuthTokens;
  message?: string;
  needs_verification?: boolean;
  is_new_user?: boolean;
}

/** A login step either signs in, or asks for a second factor. */
export type LoginResult = AuthResponse | MFAChallenge;

export const isMFAChallenge = (r: any): r is MFAChallenge => !!r && r.mfa_required === true;

/** Keep the access token in memory; the refresh token arrived as a cookie. */
function startSession<T>(response: T): T {
  const access = (response as any)?.tokens?.access;
  if (access) session.setAccess(access);
  return response;
}

export interface MFASetup {
  secret: string;
  otpauth_uri: string;
  qr_svg: string;
}

export interface MFAStatus {
  enabled: boolean;
  confirmed_at: string | null;
  recovery_codes_remaining: number;
  required: boolean;
}

export const authService = {
  async login(credentials: LoginCredentials): Promise<LoginResult> {
    return startSession(await apiClient.post<LoginResult>('/auth/login/', credentials));
  },

  async register(data: RegisterData): Promise<AuthResponse> {
    return startSession(await apiClient.post<AuthResponse>('/auth/register/', data));
  },

  /** Second login step for accounts with two-factor authentication. */
  async verifyMFA(mfa_token: string, code: string): Promise<AuthResponse> {
    return startSession(await apiClient.post<AuthResponse>('/auth/mfa/verify/', { mfa_token, code }));
  },

  async logout() {
    try {
      await apiClient.post('/auth/logout/', {});
    } catch (error) {
      console.error('Logout error:', error);
    } finally {
      session.clear();
    }
  },

  /** Sign out on every device (revokes all tokens server-side). */
  async logoutAll() {
    try {
      await apiClient.post('/auth/logout-all/', {});
    } finally {
      session.clear();
    }
  },

  async getProfile() {
    return apiClient.get<User>('/auth/profile/');
  },

  async updateProfile(data: Partial<User>) {
    return apiClient.patch<User>('/auth/profile/', data);
  },

  async updateProfileWithAvatar(data: FormData) {
    return apiClient.patch<User>('/auth/profile/', data, {
      headers: { 'Content-Type': 'multipart/form-data' },
    });
  },

  async changePassword(data: {
    old_password: string;
    new_password: string;
    new_password_confirm: string;
  }) {
    // Other devices are signed out; this one gets fresh tokens.
    return startSession(await apiClient.post<AuthResponse>('/auth/password/change/', data));
  },

  async requestPasswordReset(email: string) {
    return apiClient.post('/auth/password/reset/', { email });
  },

  async confirmPasswordReset(data: {
    token: string;
    password: string;
    password_confirm: string;
  }) {
    return apiClient.post('/auth/password/reset/confirm/', data);
  },

  async verifyEmail(token: string): Promise<LoginResult & { message?: string }> {
    // Signs the user in when possible (2FA accounts get a challenge instead).
    return startSession(await apiClient.post<LoginResult>('/auth/email/verify/', { token }));
  },

  async resendVerificationEmail(email?: string) {
    return apiClient.post('/auth/email/resend-verification/', email ? { email } : {});
  },

  async googleAuth(credential: string): Promise<LoginResult> {
    return startSession(await apiClient.post<LoginResult>('/auth/google/', { credential }));
  },

  // Two-factor authentication management
  async getMFAStatus() {
    return apiClient.get<MFAStatus>('/auth/mfa/');
  },

  async startMFASetup() {
    return apiClient.post<MFASetup>('/auth/mfa/setup/', {});
  },

  async confirmMFASetup(code: string) {
    return startSession(
      await apiClient.post<AuthResponse & { recovery_codes: string[] }>('/auth/mfa/confirm/', { code })
    );
  },

  async disableMFA(code: string) {
    return startSession(await apiClient.post<AuthResponse>('/auth/mfa/disable/', { code }));
  },

  async regenerateRecoveryCodes(code: string) {
    return apiClient.post<{ recovery_codes: string[] }>('/auth/mfa/recovery-codes/', { code });
  },

  // Referral program
  async getReferralStats() {
    return apiClient.get('/rewards/referrals/');
  },

  async getReferralHistory(page = 1) {
    return apiClient.get(`/rewards/referrals/history/?page=${page}`);
  },

  async validateReferralCode(referral_code: string) {
    return apiClient.post('/rewards/referrals/validate/', { referral_code });
  },

  async getReferralLeaderboard() {
    return apiClient.get('/rewards/referrals/leaderboard/');
  },

  /** True if a session (access token or refresh cookie) probably exists. */
  isAuthenticated() {
    return session.hasSession();
  },

  /** Current access token, refreshing via the cookie if needed. */
  getAccessToken() {
    return session.ensureAccess();
  },
};
