import { authService } from '../services/auth';
import { apiClient } from '../services/api';
import { analytics } from '../services/analytics';

// Mock axios
jest.mock('../services/api');

const mockApiClient = apiClient as jest.Mocked<typeof apiClient>;

describe('AuthService', () => {
  beforeEach(() => {
    // Clear localStorage
    localStorage.clear();
    jest.clearAllMocks();
  });

  describe('login', () => {
    test('successful login stores tokens', async () => {
      const mockResponse = {
        data: {
          access: 'mock-access-token',
          refresh: 'mock-refresh-token',
          user: {
            id: 1,
            email: 'test@example.com',
            first_name: 'Test',
            last_name: 'User',
          },
        },
      };

      mockApiClient.post.mockResolvedValueOnce(mockResponse);

      const result = await authService.login({
        email: 'test@example.com',
        password: 'password123',
      });

      expect(mockApiClient.post).toHaveBeenCalledWith('/auth/login/', {
        email: 'test@example.com',
        password: 'password123',
      });

      expect(localStorage.getItem('access_token')).toBe('mock-access-token');
      expect(localStorage.getItem('refresh_token')).toBe('mock-refresh-token');
      expect(result).toEqual(mockResponse.data);
    });

    test('failed login throws error', async () => {
      const mockError = {
        response: {
          data: {
            detail: 'Invalid credentials',
          },
        },
      };

      mockApiClient.post.mockRejectedValueOnce(mockError);

      await expect(authService.login({
        email: 'test@example.com',
        password: 'wrongpassword',
      })).rejects.toThrow();

      expect(localStorage.getItem('access_token')).toBeNull();
      expect(localStorage.getItem('refresh_token')).toBeNull();
    });
  });

  describe('register', () => {
    test('successful registration stores tokens', async () => {
      const mockResponse = {
        data: {
          access: 'mock-access-token',
          refresh: 'mock-refresh-token',
          user: {
            id: 1,
            email: 'newuser@example.com',
            first_name: 'New',
            last_name: 'User',
          },
        },
      };

      mockApiClient.post.mockResolvedValueOnce(mockResponse);

      const result = await authService.register({
        email: 'newuser@example.com',
        password: 'password123',
        first_name: 'New',
        last_name: 'User',
      });

      expect(mockApiClient.post).toHaveBeenCalledWith('/auth/register/', {
        email: 'newuser@example.com',
        password: 'password123',
        first_name: 'New',
        last_name: 'User',
      });

      expect(localStorage.getItem('access_token')).toBe('mock-access-token');
      expect(localStorage.getItem('refresh_token')).toBe('mock-refresh-token');
      expect(result).toEqual(mockResponse.data);
    });
  });

  describe('logout', () => {
    test('clears tokens from localStorage', () => {
      // Set tokens
      localStorage.setItem('access_token', 'mock-access-token');
      localStorage.setItem('refresh_token', 'mock-refresh-token');

      authService.logout();

      expect(localStorage.getItem('access_token')).toBeNull();
      expect(localStorage.getItem('refresh_token')).toBeNull();
    });
  });

  describe('refreshToken', () => {
    test('successful token refresh updates tokens', async () => {
      const mockResponse = {
        data: {
          access: 'new-access-token',
          refresh: 'new-refresh-token',
        },
      };

      localStorage.setItem('refresh_token', 'old-refresh-token');
      mockApiClient.post.mockResolvedValueOnce(mockResponse);

      const result = await authService.refreshToken();

      expect(mockApiClient.post).toHaveBeenCalledWith('/auth/refresh/', {
        refresh: 'old-refresh-token',
      });

      expect(localStorage.getItem('access_token')).toBe('new-access-token');
      expect(localStorage.getItem('refresh_token')).toBe('new-refresh-token');
      expect(result).toEqual(mockResponse.data);
    });

    test('failed token refresh clears tokens', async () => {
      localStorage.setItem('access_token', 'old-access-token');
      localStorage.setItem('refresh_token', 'old-refresh-token');

      mockApiClient.post.mockRejectedValueOnce(new Error('Invalid token'));

      await expect(authService.refreshToken()).rejects.toThrow();

      expect(localStorage.getItem('access_token')).toBeNull();
      expect(localStorage.getItem('refresh_token')).toBeNull();
    });
  });

  describe('getCurrentUser', () => {
    test('fetches current user with valid token', async () => {
      const mockResponse = {
        data: {
          id: 1,
          email: 'test@example.com',
          first_name: 'Test',
          last_name: 'User',
        },
      };

      localStorage.setItem('access_token', 'valid-token');
      mockApiClient.get.mockResolvedValueOnce(mockResponse);

      const result = await authService.getCurrentUser();

      expect(mockApiClient.get).toHaveBeenCalledWith('/auth/user/');
      expect(result).toEqual(mockResponse.data);
    });

    test('returns null when no token', async () => {
      const result = await authService.getCurrentUser();
      expect(result).toBeNull();
      expect(mockApiClient.get).not.toHaveBeenCalled();
    });
  });
});

describe('Analytics Service', () => {
  beforeEach(() => {
    // Reset window.gtag
    window.gtag = jest.fn();
    window.dataLayer = [];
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

    expect(window.gtag).toHaveBeenCalledWith('event', 'tool_usage', {
      event_category: 'tools',
      event_label: 'Paraphrasing Tool',
      tool_category: 'writing',
      user_id: null,
    });
  });

  test('trackConversion sends conversion event', () => {
    analytics.trackConversion('subscription', 300);

    expect(window.gtag).toHaveBeenCalledWith('event', 'conversion_subscription', {
      event_category: 'conversion',
      value: 300,
      user_id: null,
    });
  });

  test('setUserId updates user ID for tracking', () => {
    analytics.setUserId('user123');
    analytics.trackPageView('/profile');

    expect(window.gtag).toHaveBeenCalledWith('config', process.env.REACT_APP_GA_TRACKING_ID, {
      user_id: 'user123',
    });

    expect(window.gtag).toHaveBeenCalledWith('event', 'page_view', {
      page_path: '/profile',
      page_title: expect.any(String),
      user_id: 'user123',
    });
  });
});