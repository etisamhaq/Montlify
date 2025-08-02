import React, { useState, useEffect } from 'react';
import { motion } from 'framer-motion';
import { useForm } from 'react-hook-form';
import { toast } from 'react-hot-toast';
import { 
  UserCircleIcon, 
  CreditCardIcon, 
  BellIcon, 
  ShieldCheckIcon,
  CogIcon,
  ArrowUpIcon
} from '@heroicons/react/24/outline';
import { useAuthStore } from '../store/authStore';
import { useQuery, useMutation } from '@tanstack/react-query';
import { apiClient } from '../services/api';
import { authService } from '../services/auth';
import { useTheme } from '../contexts/ThemeContext';

const ProfilePage: React.FC = () => {
  const { user, updateUser } = useAuthStore();
  const [activeTab, setActiveTab] = useState('profile');

  const tabs = [
    { id: 'profile', name: 'Profile', icon: UserCircleIcon },
    { id: 'subscription', name: 'Subscription', icon: CreditCardIcon },
    { id: 'notifications', name: 'Notifications', icon: BellIcon },
    { id: 'security', name: 'Security', icon: ShieldCheckIcon },
    { id: 'preferences', name: 'Preferences', icon: CogIcon },
  ];

  return (
    <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8 py-8">
      <div className="mb-8">
        <h1 className="text-3xl font-bold text-gray-900 dark:text-white">
          Account Settings
        </h1>
        <p className="mt-2 text-gray-600 dark:text-gray-400">
          Manage your account settings and preferences
        </p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-4 gap-8">
        {/* Sidebar */}
        <div className="lg:col-span-1">
          <nav className="space-y-1">
            {tabs.map((tab) => (
              <button
                key={tab.id}
                onClick={() => setActiveTab(tab.id)}
                className={`w-full flex items-center px-4 py-2 text-sm font-medium rounded-lg transition-colors ${
                  activeTab === tab.id
                    ? 'bg-primary-100 text-primary-700 dark:bg-primary-900 dark:text-primary-200'
                    : 'text-gray-600 hover:bg-gray-100 dark:text-gray-300 dark:hover:bg-gray-800'
                }`}
              >
                <tab.icon className="mr-3 h-5 w-5" />
                {tab.name}
              </button>
            ))}
          </nav>
        </div>

        {/* Content */}
        <div className="lg:col-span-3">
          <motion.div
            key={activeTab}
            initial={{ opacity: 0, x: 20 }}
            animate={{ opacity: 1, x: 0 }}
            transition={{ duration: 0.3 }}
          >
            {activeTab === 'profile' && <ProfileTab />}
            {activeTab === 'subscription' && <SubscriptionTab />}
            {activeTab === 'notifications' && <NotificationsTab />}
            {activeTab === 'security' && <SecurityTab />}
            {activeTab === 'preferences' && <PreferencesTab />}
          </motion.div>
        </div>
      </div>
    </div>
  );
};

// Profile Tab Component
interface ProfileFormData {
  first_name: string;
  last_name: string;
  username: string;
  bio: string;
}

const ProfileTab: React.FC = () => {
  const { user, updateUser } = useAuthStore();
  const { register, handleSubmit, formState: { errors } } = useForm<ProfileFormData>({
    defaultValues: {
      first_name: user?.first_name || '',
      last_name: user?.last_name || '',
      username: user?.username || '',
      bio: user?.bio || '',
    }
  });

  const updateMutation = useMutation({
    mutationFn: (data: any) => authService.updateProfile(data),
    onSuccess: (updatedUser) => {
      updateUser(updatedUser);
      toast.success('Profile updated successfully');
    },
    onError: () => {
      toast.error('Failed to update profile');
    },
  });

  const onSubmit = (data: any) => {
    updateMutation.mutate(data);
  };

  return (
    <div className="card">
      <h2 className="text-xl font-semibold text-gray-900 dark:text-white mb-6">
        Profile Information
      </h2>
      
      <form onSubmit={handleSubmit(onSubmit)} className="space-y-6">
        <div className="grid grid-cols-1 gap-6 sm:grid-cols-2">
          <div>
            <label className="block text-sm font-medium text-gray-700 dark:text-gray-300">
              First Name
            </label>
            <input
              type="text"
              className="input mt-1"
              {...register('first_name')}
            />
          </div>
          
          <div>
            <label className="block text-sm font-medium text-gray-700 dark:text-gray-300">
              Last Name
            </label>
            <input
              type="text"
              className="input mt-1"
              {...register('last_name')}
            />
          </div>
        </div>
        
        <div>
          <label className="block text-sm font-medium text-gray-700 dark:text-gray-300">
            Username
          </label>
          <input
            type="text"
            className="input mt-1"
            {...register('username')}
          />
        </div>
        
        <div>
          <label className="block text-sm font-medium text-gray-700 dark:text-gray-300">
            Email Address
          </label>
          <input
            type="email"
            className="input mt-1"
            value={user?.email}
            disabled
          />
        </div>
        
        <div>
          <label className="block text-sm font-medium text-gray-700 dark:text-gray-300">
            Bio
          </label>
          <textarea
            rows={4}
            className="input mt-1"
            {...register('bio')}
          />
        </div>
        
        <div className="flex justify-end">
          <button
            type="submit"
            disabled={updateMutation.isPending}
            className="btn btn-primary"
          >
            {updateMutation.isPending ? 'Saving...' : 'Save Changes'}
          </button>
        </div>
      </form>
    </div>
  );
};

// Subscription Tab Component
const SubscriptionTab: React.FC = () => {
  const { user } = useAuthStore();
  
  const { data: subscriptionResponse } = useQuery({
    queryKey: ['subscription'],
    queryFn: () => apiClient.get('/payments/subscription/'),
  });

  const { data: usageResponse } = useQuery({
    queryKey: ['usage-quota'],
    queryFn: () => apiClient.get('/payments/usage-quota/'),
  });

  const subscription = (subscriptionResponse as any)?.data;
  const usage = (usageResponse as any)?.data;

  return (
    <div className="space-y-6">
      <div className="card">
        <h2 className="text-xl font-semibold text-gray-900 dark:text-white mb-6">
          Current Plan
        </h2>
        
        <div className="mb-6">
          <div>
            <div className="flex items-center justify-between mb-4">
              <div>
                <h3 className="text-lg font-medium text-gray-900 dark:text-white">
                  {user?.is_pro ? 'Pro Plan' : 'Free Plan'}
                </h3>
                <p className="text-sm text-gray-500 dark:text-gray-400">
                  {user?.is_pro 
                    ? 'Unlimited access to all tools' 
                    : '100 uses per month'}
                </p>
              </div>
              {!user?.is_pro && (
                <button className="btn btn-primary">
                  <ArrowUpIcon className="h-4 w-4 mr-2" />
                  Upgrade to Pro
                </button>
              )}
            </div>
            
            {subscription && user?.is_pro && (
              <div className="text-sm text-gray-600 dark:text-gray-400">
                <p>Next billing date: {new Date(subscription.current_period_end).toLocaleDateString()}</p>
                <p>Amount: $3.00/month</p>
              </div>
            )}
          </div>
        </div>
        
        {/* Usage Stats */}
        <div className="border-t border-gray-200 dark:border-gray-700 pt-6">
          <h4 className="text-sm font-medium text-gray-900 dark:text-white mb-4">
            Usage This Month
          </h4>
          <div className="mb-4">
            <div className="flex justify-between text-sm text-gray-600 dark:text-gray-400 mb-1">
              <span>{usage?.current_usage || 0} used</span>
              <span>{usage?.monthly_limit || 100} limit</span>
            </div>
            <div className="w-full bg-gray-200 rounded-full h-2.5 dark:bg-gray-700">
              <div
                className="bg-primary-600 h-2.5 rounded-full"
                style={{ 
                  width: `${Math.min((usage?.current_usage || 0) / (usage?.monthly_limit || 100) * 100, 100)}%` 
                }}
              ></div>
            </div>
          </div>
        </div>
      </div>
      
      {user?.is_pro && (
        <div className="card">
          <h3 className="text-lg font-medium text-gray-900 dark:text-white mb-4">
            Manage Subscription
          </h3>
          <div className="space-y-4">
            <button className="btn btn-outline w-full">
              Update Payment Method
            </button>
            <button className="btn btn-outline w-full text-red-600 hover:bg-red-50 dark:hover:bg-red-900/20">
              Cancel Subscription
            </button>
          </div>
        </div>
      )}
    </div>
  );
};

// Notifications Tab Component
const NotificationsTab: React.FC = () => {
  const { user, updateUser } = useAuthStore();
  const [emailNotifications, setEmailNotifications] = useState(user?.email_notifications ?? false);

  const handleSave = async () => {
    try {
      const updatedUser = await authService.updateProfile({ email_notifications: emailNotifications });
      updateUser(updatedUser);
      toast.success('Notification preferences updated');
    } catch (error) {
      toast.error('Failed to update preferences');
    }
  };

  return (
    <div className="card">
      <h2 className="text-xl font-semibold text-gray-900 dark:text-white mb-6">
        Notification Preferences
      </h2>
      
      <div className="space-y-4">
        <div className="flex items-center justify-between">
          <div>
            <h3 className="text-sm font-medium text-gray-900 dark:text-white">
              Email Notifications
            </h3>
            <p className="text-sm text-gray-500 dark:text-gray-400">
              Receive updates about your account and usage
            </p>
          </div>
          <label className="relative inline-flex items-center cursor-pointer">
            <input
              type="checkbox"
              className="sr-only peer"
              checked={emailNotifications}
              onChange={(e) => setEmailNotifications(e.target.checked)}
            />
            <div className="w-11 h-6 bg-gray-200 peer-focus:outline-none peer-focus:ring-4 peer-focus:ring-primary-300 dark:peer-focus:ring-primary-800 rounded-full peer dark:bg-gray-700 peer-checked:after:translate-x-full peer-checked:after:border-white after:content-[''] after:absolute after:top-[2px] after:left-[2px] after:bg-white after:border-gray-300 after:border after:rounded-full after:h-5 after:w-5 after:transition-all dark:border-gray-600 peer-checked:bg-primary-600"></div>
          </label>
        </div>
        
        <div className="pt-4">
          <button onClick={handleSave} className="btn btn-primary">
            Save Preferences
          </button>
        </div>
      </div>
    </div>
  );
};

// Security Tab Component
interface SecurityFormData {
  old_password: string;
  new_password: string;
  new_password_confirm: string;
}

const SecurityTab: React.FC = () => {
  const { register, handleSubmit, watch, formState: { errors } } = useForm<SecurityFormData>();
  const newPassword = watch('new_password');

  const onSubmit = async (data: any) => {
    try {
      await authService.changePassword(data);
      toast.success('Password changed successfully');
    } catch (error) {
      toast.error('Failed to change password');
    }
  };

  return (
    <div className="card">
      <h2 className="text-xl font-semibold text-gray-900 dark:text-white mb-6">
        Change Password
      </h2>
      
      <form onSubmit={handleSubmit(onSubmit)} className="space-y-6">
        <div>
          <label className="block text-sm font-medium text-gray-700 dark:text-gray-300">
            Current Password
          </label>
          <input
            type="password"
            className="input mt-1"
            {...register('old_password', { required: 'Current password is required' })}
          />
          {errors.old_password && (
            <p className="mt-1 text-sm text-red-600">
              {errors.old_password.message || 'Invalid password'}
            </p>
          )}
        </div>
        
        <div>
          <label className="block text-sm font-medium text-gray-700 dark:text-gray-300">
            New Password
          </label>
          <input
            type="password"
            className="input mt-1"
            {...register('new_password', { 
              required: 'New password is required',
              minLength: { value: 8, message: 'Password must be at least 8 characters' }
            })}
          />
          {errors.new_password && (
            <p className="mt-1 text-sm text-red-600">
              {errors.new_password.message || 'Invalid password'}
            </p>
          )}
        </div>
        
        <div>
          <label className="block text-sm font-medium text-gray-700 dark:text-gray-300">
            Confirm New Password
          </label>
          <input
            type="password"
            className="input mt-1"
            {...register('new_password_confirm', { 
              required: 'Please confirm your new password',
              validate: value => value === newPassword || 'Passwords do not match'
            })}
          />
          {errors.new_password_confirm && (
            <p className="mt-1 text-sm text-red-600">
              {errors.new_password_confirm.message || 'Passwords do not match'}
            </p>
          )}
        </div>
        
        <div className="flex justify-end">
          <button type="submit" className="btn btn-primary">
            Change Password
          </button>
        </div>
      </form>
    </div>
  );
};

// Preferences Tab Component
const PreferencesTab: React.FC = () => {
  const { user, updateUser } = useAuthStore();
  const { darkMode: currentDarkMode, setDarkMode: setThemeDarkMode } = useTheme();
  const [darkMode, setDarkMode] = useState(currentDarkMode);
  const [language, setLanguage] = useState(user?.preferred_language ?? 'en');

  // Sync dark mode with current theme
  useEffect(() => {
    setDarkMode(currentDarkMode);
  }, [currentDarkMode]);

  const handleSave = async () => {
    try {
      const updatedUser = await authService.updateProfile({ 
        dark_mode: darkMode,
        preferred_language: language 
      });
      updateUser(updatedUser);
      
      // Apply dark mode immediately
      setThemeDarkMode(darkMode);
      
      toast.success('Preferences updated');
    } catch (error) {
      toast.error('Failed to update preferences');
    }
  };

  return (
    <div className="card">
      <h2 className="text-xl font-semibold text-gray-900 dark:text-white mb-6">
        Preferences
      </h2>
      
      <div className="space-y-6">
        <div>
          <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
            Language
          </label>
          <select
            className="input"
            value={language}
            onChange={(e) => setLanguage(e.target.value)}
          >
            <option value="en">English</option>
            <option value="es">Spanish</option>
            <option value="fr">French</option>
            <option value="de">German</option>
            <option value="zh">Chinese</option>
          </select>
        </div>
        
        <div className="flex items-center justify-between">
          <div>
            <h3 className="text-sm font-medium text-gray-900 dark:text-white">
              Dark Mode
            </h3>
            <p className="text-sm text-gray-500 dark:text-gray-400">
              Use dark theme across the platform
            </p>
          </div>
          <label className="relative inline-flex items-center cursor-pointer">
            <input
              type="checkbox"
              className="sr-only peer"
              checked={darkMode}
              onChange={(e) => setDarkMode(e.target.checked)}
            />
            <div className="w-11 h-6 bg-gray-200 peer-focus:outline-none peer-focus:ring-4 peer-focus:ring-primary-300 dark:peer-focus:ring-primary-800 rounded-full peer dark:bg-gray-700 peer-checked:after:translate-x-full peer-checked:after:border-white after:content-[''] after:absolute after:top-[2px] after:left-[2px] after:bg-white after:border-gray-300 after:border after:rounded-full after:h-5 after:w-5 after:transition-all dark:border-gray-600 peer-checked:bg-primary-600"></div>
          </label>
        </div>
        
        <div className="pt-4">
          <button onClick={handleSave} className="btn btn-primary">
            Save Preferences
          </button>
        </div>
      </div>
    </div>
  );
};

export default ProfilePage;