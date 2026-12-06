import { authService } from '../services/auth';
import { session } from '../services/session';
import { apiClient } from '../services/api';
import { analytics } from '../services/analytics';

jest.mock('../services/api');

const mockApiClient = apiClient as jest.Mocked<typeof apiClient>;

describe('AuthService', () => {
  beforeEach(() => {
    localStorage.clear();
    session.clear();
    jest.clearAllMocks();
  });

  describe('login', () => {
    test('successful login keeps the access token in memory only', async () => {
      const mockResponse = {
        tokens: {
          access: 'mock-access-token',
          refresh: 'mock-refresh-token',
        },
        user: {
          id: 1,
          email: 'test@example.com',
          first_name: 'Test',
          last_name: 'User',
        },
      };

      mockApiClient.post.mockResolvedValueOnce(mockResponse as any);

      const result = await authService.login({
        email: 'test@example.com',
        password: 'password123',
      });

      expect(mockApiClient.post).toHaveBeenCalledWith('/auth/login/', {
        email: 'test@example.com',
        password: 'password123',
      });

      // Access token in memory; nothing secret in localStorage (the refresh
      // token is an httpOnly cookie the browser stores).
      expect(session.getAccess()).toBe('mock-access-token');
      expect(localStorage.getItem('access_token')).toBeNull();
      expect(localStorage.getItem('refresh_token')).toBeNull();
      expect(authService.isAuthenticated()).toBe(true);
      expect(result).toEqual(mockResponse);
    });

    test('2FA accounts get a challenge and no session', async () => {
      mockApiClient.post.mockResolvedValueOnce({ mfa_required: true, mfa_token: 'challenge' } as any);
      const result: any = await authService.login({ email: 'a@b.c', password: 'pw' });
      expect(result.mfa_required).toBe(true);
      expect(session.getAccess()).toBeNull();
    });

    test('failed login throws error and does not store tokens', async () => {
      const mockError = {
        response: {
          data: {
            detail: 'Invalid credentials',
          },
        },
      };

      mockApiClient.post.mockRejectedValueOnce(mockError);

      await expect(
        authService.login({
          email: 'test@example.com',
          password: 'wrongpassword',
        })
      ).rejects.toBeDefined();

      expect(localStorage.getItem('access_token')).toBeNull();
      expect(localStorage.getItem('refresh_token')).toBeNull();
    });
  });

  describe('register', () => {
    test('successful registration starts an in-memory session', async () => {
      const mockResponse = {
        tokens: {
          access: 'mock-access-token',
          refresh: 'mock-refresh-token',
        },
        user: {
          id: 1,
          email: 'newuser@example.com',
          first_name: 'New',
          last_name: 'User',
        },
      };

      mockApiClient.post.mockResolvedValueOnce(mockResponse as any);

      const payload = {
        email: 'newuser@example.com',
        password: 'password123',
        password_confirm: 'password123',
        first_name: 'New',
        last_name: 'User',
        username: 'newuser',
      } as any;

      const result = await authService.register(payload);

      expect(mockApiClient.post).toHaveBeenCalledWith('/auth/register/', payload);
      expect(session.getAccess()).toBe('mock-access-token');
      expect(localStorage.getItem('refresh_token')).toBeNull();
      expect(result).toEqual(mockResponse);
    });
  });

  describe('logout', () => {
    test('clears the session (and legacy tokens) even when API call fails', async () => {
      session.setAccess('mock-access-token');
      localStorage.setItem('access_token', 'legacy-access');
      localStorage.setItem('refresh_token', 'legacy-refresh');

      mockApiClient.post.mockRejectedValueOnce(new Error('boom'));

      const consoleErr = jest.spyOn(console, 'error').mockImplementation(() => {});
      try {
        await authService.logout();
      } finally {
        consoleErr.mockRestore();
      }

      expect(mockApiClient.post).toHaveBeenCalledWith('/auth/logout/', {});
      expect(session.getAccess()).toBeNull();
      expect(authService.isAuthenticated()).toBe(false);
      expect(localStorage.getItem('access_token')).toBeNull();
      expect(localStorage.getItem('refresh_token')).toBeNull();
    });
  });

  describe('getProfile', () => {
    test('fetches the current user profile', async () => {
      const mockUser = {
        id: 1,
        email: 'test@example.com',
        first_name: 'Test',
        last_name: 'User',
      };
      mockApiClient.get.mockResolvedValueOnce(mockUser as any);

      const result = await authService.getProfile();
      expect(mockApiClient.get).toHaveBeenCalledWith('/auth/profile/');
      expect(result).toEqual(mockUser);
    });
  });

  describe('helpers', () => {
    test('isAuthenticated reflects the session', () => {
      expect(authService.isAuthenticated()).toBe(false);
      session.setAccess('tok');
      expect(authService.isAuthenticated()).toBe(true);
      // The hint survives a reload (refresh cookie) even without the token.
      expect(localStorage.getItem('mt_session')).toBe('1');
    });

    test('getAccessToken returns the in-memory token', async () => {
      expect(await authService.getAccessToken()).toBeNull();
      session.setAccess('tok');
      expect(await authService.getAccessToken()).toBe('tok');
    });
  });
});

describe('Analytics Service', () => {
  beforeEach(() => {
    window.gtag = jest.fn();
    window.dataLayer = [];
    analytics.setUserId(null);
  });

  test('trackPageView sends page view event', () => {
    analytics.trackPageView('/dashboard', 'Dashboard');

    expect(window.gtag).toHaveBeenCalledWith('event', 'page_view', {
      page_path: '/dashboard',
      page_title: 'Dashboard',
      user_id: null,
    });
  });

  test('trackEvent sends custom event', () => {
    analytics.trackEvent('button_click', {
      category: 'ui',
      label: 'header_cta',
      value: 1,
    });

    expect(window.gtag).toHaveBeenCalledWith('event', 'button_click', {
      event_category: 'ui',
      event_label: 'header_cta',
      value: 1,
      user_id: null,
    });
  });

  test('trackToolUsage sends tool usage event', () => {
    analytics.trackToolUsage('Paraphrasing Tool', 'writing');

    expect(window.gtag).toHaveBeenCalledWith(
      'event',
      'tool_usage',
      expect.objectContaining({
        event_category: 'tools',
        event_label: 'Paraphrasing Tool',
        tool_category: 'writing',
        user_id: null,
      })
    );
  });

  test('trackConversion sends conversion event', () => {
    analytics.trackConversion('subscription', 300);

    expect(window.gtag).toHaveBeenCalledWith(
      'event',
      'conversion_subscription',
      expect.objectContaining({
        event_category: 'conversion',
        value: 300,
        user_id: null,
      })
    );
  });

  test('setUserId updates user ID for tracking', () => {
    analytics.setUserId('user123');
    analytics.trackPageView('/profile');

    expect(window.gtag).toHaveBeenCalledWith(
      'event',
      'page_view',
      expect.objectContaining({
        page_path: '/profile',
        user_id: 'user123',
      })
    );
  });
});
