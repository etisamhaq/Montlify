import { useEffect } from 'react';
import { useAuthStore } from '../store/authStore';
import { useNavigate } from 'react-router-dom';
import { session } from '../services/session';

export const useAuthCheck = (redirectTo?: string) => {
  const { isAuthenticated, fetchUser } = useAuthStore();
  const navigate = useNavigate();

  useEffect(() => {
    const checkAuth = async () => {
      // A session may exist (refresh cookie) even though state says signed out.
      if (session.hasSession() && !isAuthenticated) {
        await fetchUser();
      }
      
      // If still not authenticated and redirect specified, navigate
      if (!isAuthenticated && redirectTo) {
        navigate(redirectTo);
      }
    };

    checkAuth();
  }, [isAuthenticated, fetchUser, navigate, redirectTo]);

  return isAuthenticated;
};