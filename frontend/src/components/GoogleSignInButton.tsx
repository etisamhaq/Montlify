import React from 'react';
import { GoogleLogin } from '@react-oauth/google';
import { useAuthStore } from '../store/authStore';
import { useNavigate } from 'react-router-dom';
import { isMFAChallenge } from '../services/auth';

interface GoogleSignInButtonProps {
  /** Where to redirect after successful auth (default: /dashboard) */
  redirectTo?: string;
  /** Display text variant */
  mode?: 'signin' | 'signup';
}

const GoogleSignInButton: React.FC<GoogleSignInButtonProps> = ({
  redirectTo = '/dashboard',
  mode = 'signin',
}) => {
  const { googleLogin } = useAuthStore();
  const navigate = useNavigate();

  const handleSuccess = async (credentialResponse: any) => {
    const credential = credentialResponse.credential;
    if (!credential) return;

    try {
      const result = await googleLogin(credential);
      if (isMFAChallenge(result)) {
        // The login page shows the 2FA code step (challenge is in the store).
        navigate(`/login?redirect=${encodeURIComponent(redirectTo)}`);
        return;
      }
      navigate(redirectTo);
    } catch {
      // Error is handled in the store
    }
  };

  return (
    <div className="w-full">
      <GoogleLogin
        onSuccess={handleSuccess}
        onError={() => {
          useAuthStore.getState().clearError();
        }}
        text={mode === 'signup' ? 'signup_with' : 'signin_with'}
        shape="rectangular"
        width="100%"
        size="large"
        theme="outline"
        logo_alignment="center"
      />
    </div>
  );
};

export default GoogleSignInButton;
