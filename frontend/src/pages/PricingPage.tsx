import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { motion } from 'framer-motion';
import { CheckIcon } from '@heroicons/react/24/outline';
import { useAuthStore } from '../store/authStore';
import { apiClient } from '../services/api';
import { toast } from 'react-hot-toast';

const plans = [
  {
    name: 'Free',
    price: 0,
    period: 'forever',
    features: [
      '100 uses per month',
      'Access to basic tools',
      'Save up to 10 documents',
      'Basic email support',
      'Standard processing speed',
    ],
    limitations: [
      'No premium tools',
      'Limited API access',
      'No priority support',
    ],
    cta: 'Current Plan',
    popular: false,
  },
  {
    name: 'Pro',
    price: 3,
    period: 'month',
    productId: '7a620e51-4f87-4a0a-a28f-f4bb3de333b7', // Polar product ID
    features: [
      'Unlimited uses per month',
      'Access to all 150+ tools',
      'Unlimited document storage',
      'Priority email support',
      'Fastest processing speed',
      'API access included',
      'Export in multiple formats',
      'Advanced analytics',
      'Early access to new features',
    ],
    cta: 'Upgrade to Pro',
    popular: true,
  },
];

const PricingPage: React.FC = () => {
  const { user, isAuthenticated } = useAuthStore();
  const navigate = useNavigate();
  const [isLoading, setIsLoading] = useState(false);

  const handleSelectPlan = async (plan: any) => {
    if (!isAuthenticated) {
      navigate('/register');
      return;
    }

    if (plan.price === 0 || user?.is_pro) {
      return;
    }

    setIsLoading(true);
    try {
      // Create Polar checkout session
      const response = await apiClient.post('/payments/checkout-session/', {
        product_id: plan.productId,
      });

      // Redirect to Polar checkout
      if ((response as any).checkout_url) {
        window.location.href = (response as any).checkout_url;
      } else {
        toast.error('Failed to create checkout session');
        console.error('Checkout response:', response);
      }
    } catch (error: any) {
      toast.error(error.response?.data?.error || 'Failed to create checkout session');
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8 py-12">
      {/* Header */}
      <div className="text-center mb-12">
        <h1 className="text-4xl font-bold text-gray-900 dark:text-white sm:text-5xl">
          Simple, Transparent Pricing
        </h1>
        <p className="mt-4 text-lg text-gray-600 dark:text-gray-400 max-w-2xl mx-auto">
          Start free and upgrade when you need more power. No hidden fees, cancel anytime.
        </p>
      </div>

      {/* Pricing Cards */}
      <div className="grid grid-cols-1 gap-8 lg:grid-cols-2 max-w-5xl mx-auto">
        {plans.map((plan, index) => (
          <motion.div
            key={plan.name}
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: index * 0.1 }}
            className={`relative rounded-2xl ${
              plan.popular
                ? 'ring-2 ring-primary-600 shadow-xl'
                : 'border border-gray-200 dark:border-gray-700'
            } bg-white dark:bg-gray-800 p-8`}
          >
            {plan.popular && (
              <div className="absolute -top-4 left-1/2 -translate-x-1/2">
                <span className="inline-flex items-center px-4 py-1 rounded-full text-sm font-medium bg-primary-600 text-white">
                  Most Popular
                </span>
              </div>
            )}

            <div className="text-center mb-8">
              <h2 className="text-2xl font-bold text-gray-900 dark:text-white">
                {plan.name}
              </h2>
              <div className="mt-4 flex items-baseline justify-center">
                <span className="text-5xl font-bold text-gray-900 dark:text-white">
                  ${plan.price}
                </span>
                <span className="ml-2 text-gray-500 dark:text-gray-400">
                  /{plan.period}
                </span>
              </div>
            </div>

            <ul className="space-y-4 mb-8">
              {plan.features.map((feature) => (
                <li key={feature} className="flex items-start">
                  <CheckIcon className="h-5 w-5 text-green-500 mr-3 mt-0.5 flex-shrink-0" />
                  <span className="text-gray-700 dark:text-gray-300">
                    {feature}
                  </span>
                </li>
              ))}
              {plan.limitations?.map((limitation) => (
                <li key={limitation} className="flex items-start opacity-60">
                  <span className="h-5 w-5 mr-3 mt-0.5 flex-shrink-0 text-gray-400">✕</span>
                  <span className="text-gray-500 dark:text-gray-400">
                    {limitation}
                  </span>
                </li>
              ))}
            </ul>

            <button
              onClick={() => handleSelectPlan(plan)}
              disabled={(plan.price === 0 && user?.subscription_tier === 'free') || isLoading}
              className={`w-full py-3 px-6 rounded-lg font-medium transition-colors ${
                plan.popular
                  ? 'bg-primary-600 text-white hover:bg-primary-700'
                  : 'bg-gray-100 text-gray-900 hover:bg-gray-200 dark:bg-gray-700 dark:text-white dark:hover:bg-gray-600'
              } disabled:opacity-50 disabled:cursor-not-allowed`}
            >
              {isLoading ? 'Processing...' : (
                user?.is_pro && plan.price > 0
                  ? 'Current Plan'
                  : plan.cta
              )}
            </button>
          </motion.div>
        ))}
      </div>

      {/* FAQ Section */}
      <div className="mt-20 max-w-3xl mx-auto">
        <h2 className="text-3xl font-bold text-center text-gray-900 dark:text-white mb-8">
          Frequently Asked Questions
        </h2>
        <div className="space-y-6">
          <div className="card">
            <h3 className="text-lg font-medium text-gray-900 dark:text-white mb-2">
              Can I cancel my subscription anytime?
            </h3>
            <p className="text-gray-600 dark:text-gray-400">
              Yes! You can cancel your Pro subscription at any time. You'll continue to have access
              until the end of your billing period.
            </p>
          </div>
          <div className="card">
            <h3 className="text-lg font-medium text-gray-900 dark:text-white mb-2">
              What payment methods do you accept?
            </h3>
            <p className="text-gray-600 dark:text-gray-400">
              We accept all major credit cards and debit cards through our secure payment processor, 
              Polar. International payments are supported.
            </p>
          </div>
          <div className="card">
            <h3 className="text-lg font-medium text-gray-900 dark:text-white mb-2">
              Is there a free trial?
            </h3>
            <p className="text-gray-600 dark:text-gray-400">
              We offer a generous free tier with 100 uses per month. This allows you to try all
              our basic tools before upgrading to Pro.
            </p>
          </div>
          <div className="card">
            <h3 className="text-lg font-medium text-gray-900 dark:text-white mb-2">
              How secure is my payment information?
            </h3>
            <p className="text-gray-600 dark:text-gray-400">
              Your payment information is handled securely by Polar, our payment processor. 
              We never store your credit card details on our servers.
            </p>
          </div>
        </div>
      </div>
    </div>
  );
};

export default PricingPage;