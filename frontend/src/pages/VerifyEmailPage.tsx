import React, { useEffect, useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import { motion } from 'framer-motion';
import {
  CheckCircleIcon,
  ExclamationTriangleIcon,
  ArrowPathIcon,
} from '@heroicons/react/24/outline';
import { authService } from '../services/auth';
import { usePageTitle } from '../hooks/usePageTitle';

const VerifyEmailPage: React.FC = () => {
  usePageTitle('Verify Email');
  const [searchParams] = useSearchParams();
  const token = searchParams.get('token');

  const [status, setStatus] = useState<'loading' | 'success' | 'error' | 'no-token'>('loading');
  const [message, setMessage] = useState('');

  useEffect(() => {
    if (!token) {
      setStatus('no-token');
      return;
    }

    const verify = async () => {
      try {
        const response: any = await authService.verifyEmail(token);
        setStatus('success');
        setMessage(response?.message || 'Email verified successfully.');
      } catch (err: any) {
        setStatus('error');
        setMessage(
          err.response?.data?.token?.[0] ||
            err.response?.data?.detail ||
            'Verification failed. The link may be invalid or expired.'
        );
      }
    };

    verify();
  }, [token]);

  return (
    <div className="w-full text-center">
      <motion.div
        initial={{ opacity: 0, scale: 0.9 }}
        animate={{ opacity: 1, scale: 1 }}
        transition={{ duration: 0.3 }}
      >
        {status === 'loading' && (
          <>
            <ArrowPathIcon className="mx-auto h-16 w-16 text-primary-500 animate-spin mb-4" />
            <h2 className="text-2xl font-bold text-gray-900 dark:text-white mb-2">
              Verifying your email...
            </h2>
            <p className="text-gray-600 dark:text-gray-400">
              Please wait a moment.
            </p>
          </>
        )}

        {status === 'success' && (
          <>
            <CheckCircleIcon className="mx-auto h-16 w-16 text-green-500 mb-4" />
            <h2 className="text-2xl font-bold text-gray-900 dark:text-white mb-2">
              Email Verified!
            </h2>
            <p className="text-gray-600 dark:text-gray-400 mb-6">{message}</p>
            <Link to="/dashboard" className="btn btn-primary">
              Go to Dashboard
            </Link>
          </>
        )}

        {status === 'error' && (
          <>
            <ExclamationTriangleIcon className="mx-auto h-16 w-16 text-red-500 mb-4" />
            <h2 className="text-2xl font-bold text-gray-900 dark:text-white mb-2">
              Verification Failed
            </h2>
            <p className="text-gray-600 dark:text-gray-400 mb-6">{message}</p>
            <div className="flex items-center justify-center gap-4">
              <Link to="/login" className="btn btn-outline">
                Sign In
              </Link>
              <Link to="/dashboard" className="btn btn-primary">
                Dashboard
              </Link>
            </div>
          </>
        )}

        {status === 'no-token' && (
          <>
            <ExclamationTriangleIcon className="mx-auto h-16 w-16 text-yellow-500 mb-4" />
            <h2 className="text-2xl font-bold text-gray-900 dark:text-white mb-2">
              Missing Verification Token
            </h2>
            <p className="text-gray-600 dark:text-gray-400 mb-6">
              No verification token was found. Please check your email for the
              verification link.
            </p>
            <Link to="/login" className="btn btn-primary">
              Sign In
            </Link>
          </>
        )}
      </motion.div>
    </div>
  );
};

export default VerifyEmailPage;
