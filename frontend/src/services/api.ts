import axios, { AxiosInstance, AxiosError, AxiosRequestConfig, AxiosHeaders } from 'axios';
import { toast } from 'react-hot-toast';
import { showRewardToast } from '../components/rewards/RewardToast';
import { queryClient } from './queryClient';
import { API_URL, session } from './session';

// Auth endpoints that must not trigger a proactive refresh or a 401 retry.
const NO_REFRESH = [
  '/auth/login/', '/auth/register/', '/auth/google/', '/auth/token/refresh/',
  '/auth/mfa/verify/', '/auth/password/reset/', '/auth/logout/',
];
const isNoRefresh = (url?: string) => !!url && NO_REFRESH.some((p) => url.includes(p));

class ApiClient {
  private client: AxiosInstance;

  constructor() {
    this.client = axios.create({
      baseURL: API_URL,
      // The backend runs on a free tier that sleeps after ~15 min idle; the
      // first request has to wake it. Without a timeout axios would hang for
      // the entire cold start (minutes) with no feedback. 75s is long enough
      // for a normal cold boot, and cold-start errors are handled below.
      timeout: 75000,
      // Lets the API set/read the httpOnly refresh cookie.
      withCredentials: true,
      headers: {
        'Content-Type': 'application/json',
        'X-Requested-With': 'XMLHttpRequest',
      },
    });

    this.setupInterceptors();
  }

  private setupInterceptors() {
    // Request interceptor
    this.client.interceptors.request.use(
      async (config) => {
        // Default Content-Type is application/json; axios would otherwise stringify FormData as JSON.
        if (typeof FormData !== 'undefined' && config.data instanceof FormData) {
          const headers = AxiosHeaders.from(config.headers);
          headers.delete('Content-Type');
          config.headers = headers;
        }
        // After a page load only the refresh cookie exists; mint an access
        // token first so the request goes out authenticated.
        let token = session.getAccess();
        if (!token && !isNoRefresh(config.url) && session.hasSession()) {
          token = await session.refresh();
        }
        if (token) {
          config.headers.Authorization = `Bearer ${token}`;
        }
        return config;
      },
      (error) => {
        return Promise.reject(error);
      }
    );

    // Response interceptor
    this.client.interceptors.response.use(
      (response) => response,
      async (error: AxiosError) => {
        const originalRequest = error.config as AxiosRequestConfig & {
          _retry?: boolean;
          _coldRetry?: number;
        };

        // ── Cold-start handling ──────────────────────────────────────────
        // A timeout or network error with NO response usually means the
        // free-tier backend is waking up. Auto-retry idempotent GETs a couple
        // of times (the retry lands once the server is warm); for writes
        // (login, register, etc.) surface a clear "waking up" message instead
        // of a silent failure so the user can simply try again.
        const noResponse = !error.response;
        const isTimeout = error.code === 'ECONNABORTED' || /timeout/i.test(error.message || '');
        const isNetwork = error.code === 'ERR_NETWORK';
        if (originalRequest && noResponse && (isTimeout || isNetwork)) {
          const method = (originalRequest.method || 'get').toLowerCase();
          if (method === 'get') {
            originalRequest._coldRetry = (originalRequest._coldRetry || 0) + 1;
            if (originalRequest._coldRetry <= 2) {
              if (originalRequest._coldRetry === 1) {
                toast('Waking up the server, one moment…', { id: 'cold-start', icon: '⏳' });
              }
              await new Promise((r) => setTimeout(r, 2000 * originalRequest._coldRetry!));
              return this.client(originalRequest);
            }
          }
          toast.error(
            'The server is waking up (free hosting) — this can take up to a minute. Please try again.',
            { id: 'cold-start' }
          );
          return Promise.reject(error);
        }

        if (
          error.response?.status === 401 &&
          originalRequest &&
          !originalRequest._retry &&
          !isNoRefresh(originalRequest.url)
        ) {
          originalRequest._retry = true;
          const hadSession = session.hasSession();
          const access = hadSession ? await session.refresh() : null;
          if (access) {
            if (originalRequest.headers) {
              (originalRequest.headers as any).Authorization = `Bearer ${access}`;
            }
            return this.client(originalRequest);
          }
          if (hadSession) {
            // Session expired or was revoked (e.g. "sign out everywhere").
            session.clear();
            if (!window.location.pathname.startsWith('/login')) {
              window.location.href = '/login';
            }
          }
        }

        if (error.response?.status === 429) {
          const detail = (error.response?.data as any)?.detail || '';
          const match = detail.match(/(\d+)\s*second/);
          if ((error.response?.data as any)?.code === 'budget_exceeded') {
            // Monthly AI budget used up: the server's message says when it resets.
            toast.error(detail, { id: 'budget-exceeded' });
          } else if (match) {
            const secs = parseInt(match[1], 10);
            const mins = Math.ceil(secs / 60);
            toast.error(`Too many requests. Please try again in ${mins > 1 ? mins + ' minutes' : secs + ' seconds'}.`);
          } else {
            toast.error('Too many requests. Please wait a moment and try again.');
          }
        } else if (error.response?.status === 403) {
          const detail = (error.response?.data as any)?.detail || '';
          const code = (error.response?.data as any)?.code;
          if (code === 'mfa_required') {
            toast.error('Two-factor authentication is required for this action. Enable it in Settings → Security, then sign in again.', { id: 'mfa-required' });
          } else if (detail.includes('usage limit') || detail.includes('monthly limit')) {
            toast.error('Monthly usage limit reached. Upgrade to Pro for more.');
          } else if (detail.includes('premium') || detail.includes('Pro subscription')) {
            toast.error('This is a Pro feature. Upgrade to unlock it.');
          } else {
            toast.error('You do not have permission to perform this action');
          }
        } else if (error.response?.status === 500) {
          toast.error('Server error. Please try again later');
        }

        return Promise.reject(error);
      }
    );
  }

  async get<T>(url: string, config?: AxiosRequestConfig) {
    const response = await this.client.get<T>(url, config);
    return response.data;
  }

  async post<T>(url: string, data?: any, config?: AxiosRequestConfig) {
    const response = await this.client.post<T>(url, data, config);

    // Auto-show reward toast for tool API calls
    if (url.startsWith('/tools/') && (response.data as any)?.rewards) {
      showRewardToast((response.data as any).rewards);
      // Immediately refresh the header coin display
      queryClient.invalidateQueries({ queryKey: ['reward-balance'] });
    }

    return response.data;
  }

  /** Multipart upload; browser sets multipart boundary (see request interceptor for FormData). */
  async postFormData<T>(url: string, data: FormData, config?: AxiosRequestConfig) {
    const response = await this.client.post<T>(url, data, config);
    return response.data;
  }

  async put<T>(url: string, data?: any, config?: AxiosRequestConfig) {
    const response = await this.client.put<T>(url, data, config);
    return response.data;
  }

  async patch<T>(url: string, data?: any, config?: AxiosRequestConfig) {
    const response = await this.client.patch<T>(url, data, config);
    return response.data;
  }

  async delete<T>(url: string, config?: AxiosRequestConfig) {
    const response = await this.client.delete<T>(url, config);
    return response.data;
  }
}

export const apiClient = new ApiClient();