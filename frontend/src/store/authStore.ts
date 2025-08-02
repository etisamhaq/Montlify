import { create } from 'zustand';
import { authService } from '../services/auth';
import { User, LoginCredentials, RegisterData } from '../types/auth';
import { toast } from 'react-hot-toast';

interface AuthStore {
  user: User | null;
  isAuthenticated: boolean;
  isLoading: boolean;
  error: string | null;
  
  login: (credentials: LoginCredentials) => Promise<void>;
  register: (data: RegisterData) => Promise<void>;
  logout: () => Promise<void>;
  fetchUser: () => Promise<void>;
  updateUser: (data: Partial<User>) => Promise<void>;
  clearError: () => void;
}

export const useAuthStore = create<AuthStore>((set) => ({
  user: null,
  isAuthenticated: authService.isAuthenticated(),
  isLoading: false,
  error: null,

  login: async (credentials) => {
    set({ isLoading: true, error: null });
    try {
      const response = await authService.login(credentials);
      set({
        user: response.user,
        isAuthenticated: true,
        isLoading: false,
      });
      toast.success('Login successful!');
    } catch (error: any) {
      set({
        error: error.response?.data?.message || 'Login failed',
        isLoading: false,
      });
      toast.error(error.response?.data?.message || 'Login failed');
      throw error;
    }
  },

  register: async (data) => {
    set({ isLoading: true, error: null });
    try {
      const response = await authService.register(data);
      set({
        user: response.user,
        isAuthenticated: true,
        isLoading: false,
      });
      toast.success(response.message);
    } catch (error: any) {
      // Handle different error formats
      let errorMessage = 'Registration failed';
      
      if (error.response?.data) {
        const data = error.response.data;
        
        // Check if it's a field-specific error
        if (typeof data === 'object' && !data.message) {
          // Format field errors
          const errors = Object.entries(data).map(([field, msg]) => {
            if (field === 'password') {
              return `Password: ${msg}`;
            }
            return `${field}: ${msg}`;
          });
          errorMessage = errors.join('. ');
        } else {
          errorMessage = data.message || data.error || 'Registration failed';
        }
      }
      
      set({
        error: errorMessage,
        isLoading: false,
      });
      toast.error(errorMessage);
      throw error;
    }
  },

  logout: async () => {
    set({ isLoading: true });
    try {
      await authService.logout();
      set({
        user: null,
        isAuthenticated: false,
        isLoading: false,
      });
      toast.success('Logged out successfully');
    } catch (error) {
      set({ isLoading: false });
      toast.error('Logout failed');
    }
  },

  fetchUser: async () => {
    if (!authService.isAuthenticated()) {
      set({ user: null, isAuthenticated: false });
      return;
    }

    set({ isLoading: true });
    try {
      const user = await authService.getProfile();
      set({
        user,
        isAuthenticated: true,
        isLoading: false,
      });
    } catch (error) {
      set({
        user: null,
        isAuthenticated: false,
        isLoading: false,
      });
    }
  },

  updateUser: async (data) => {
    set({ isLoading: true });
    try {
      const updatedUser = await authService.updateProfile(data);
      set({
        user: updatedUser,
        isLoading: false,
      });
      toast.success('Profile updated successfully');
    } catch (error: any) {
      set({ isLoading: false });
      toast.error(error.response?.data?.message || 'Update failed');
      throw error;
    }
  },

  clearError: () => set({ error: null }),
}));