import React, { useState } from 'react';
import { CheckIcon, XMarkIcon } from '@heroicons/react/24/outline';
import { motion } from 'framer-motion';
import { useNavigate } from 'react-router-dom';
import { useAuthStore } from '../store/authStore';
import { apiClient } from '../services/api';
import { toast } from 'react-hot-toast';
import { usePageTitle } from '../hooks/usePageTitle';
import SEOHead from '../components/SEOHead';
import { BRAND } from '../config/brand';

const plans = [
  {
    name: 'Free',
    price: 0,
    period: 'forever',
    features: [
      '50 uses per month',
      '12 AI writing & utility tools',
      'Paraphrase, Grammar Check, Summarizer',
      'Translator, Title & Outline Generator',
      'Citation Generator, Flashcard Creator',
      'Standard processing speed',
    ],
    limitations: [
      'No access to premium tools',
      '50 monthly usage cap',
      'No priority support',
    ],
    cta: 'Get Started Free',
    popular: false,
  },
  {
    name: 'Pro',
    price: BRAND.pricing.pro.price,
    period: BRAND.pricing.pro.period,
    productId: BRAND.polar.proProductId,
    priceId: BRAND.polar.proPriceId,
    features: [
      '2,000 uses per month',
      'All 30+ AI tools included',
      'Essay Writer, Quiz Generator, Research Assistant',
      'VisiSense AI, Blog Post Generator, Ad Copy Generator',
      'Content Calendar, Course Outline Creator',
      'Build & chat with AI agents (premium tools included)',
      'Priority processing speed & support',
      'Early access to agentic workflows & 100+ upcoming tools',
    ],
    cta: 'Upgrade to Pro',
    popular: true,
  },
];

const PricingPage: React.FC = () => {
  usePageTitle('Pricing', 'Simple, transparent pricing for the Montlify AI platform. Start free with 50 uses/month, or go Pro at $12/month for 2,000 uses across all 30+ AI tools — plus early access to AI agents.');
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
      }
    } catch (error: any) {
      toast.error(error.response?.data?.error || 'Failed to create checkout session');
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="bg-white dark:bg-gray-900">
      <SEOHead
        title="Pricing"
        description="Simple, transparent pricing for the Montlify AI platform. Start free with 50 uses/month, or go Pro at $12/month for 2,000 uses across all 30+ AI tools — plus early access to AI agents."
        canonical="/pricing"
        keywords="Montlify pricing, AI tools pricing, cheap AI tools, AI writing subscription, $12 AI tools"
      />
      <div className="mx-auto max-w-7xl px-6 lg:px-8 py-16 sm:py-24">
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.5 }}
          className="mx-auto max-w-4xl text-center"
        >
          <span className="badge badge-primary mb-4">Pricing</span>
          <h1 className="text-4xl font-bold tracking-tightish text-gray-900 dark:text-white sm:text-5xl">
            Simple, <span className="heading-gradient">Transparent</span> Pricing
          </h1>
          <p className="mt-6 text-lg leading-8 text-gray-600 dark:text-gray-300">
            One subscription for the entire platform — 30+ AI tools today, with AI agents and 100+ more on the way. Upgrade or cancel anytime.
          </p>
        </motion.div>

        <div className="mx-auto mt-16 max-w-2xl grid grid-cols-1 gap-8 sm:mt-20 lg:mx-0 lg:max-w-none lg:grid-cols-2">
          {plans.map((plan, index) => (
            <motion.div
              key={plan.name}
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.5, delay: index * 0.1 }}
              className={`relative rounded-3xl p-8 xl:p-10 ${
                plan.popular
                  ? 'bg-white shadow-elevated ring-2 ring-primary-600 dark:bg-gray-800'
                  : 'bg-white ring-1 ring-gray-200 dark:bg-gray-800/50 dark:ring-gray-700'
              }`}
            >
              {plan.popular && (
                <span className="absolute -top-3.5 left-1/2 -translate-x-1/2 rounded-full bg-gradient-to-r from-primary-600 to-accent-600 px-4 py-1.5 text-xs font-semibold text-white shadow-primary">
                  ⭐ Most Popular
                </span>
              )}

              <h3 className={`text-2xl font-semibold ${plan.popular ? 'text-primary-600 dark:text-primary-400' : 'text-gray-900 dark:text-white'}`}>
                {plan.name}
              </h3>

              <p className="mt-4 flex items-baseline">
                <span className="text-5xl font-bold tracking-tight text-gray-900 dark:text-white">
                  ${plan.price}
                </span>
                <span className="ml-1 text-xl font-semibold text-gray-600 dark:text-gray-300">
                  /{plan.period}
                </span>
              </p>

              <button
                onClick={() => handleSelectPlan(plan)}
                disabled={
                  isLoading ||
                  (plan.price === 0 && user?.subscription_tier === 'free') ||
                  (plan.price > 0 && user?.is_pro)
                }
                className={`btn mt-8 w-full ${plan.popular ? 'btn-gradient' : 'btn-outline'}`}
              >
                {isLoading ? 'Processing...' :
                 (plan.price === 0 && user?.subscription_tier === 'free') ? 'Current Plan' :
                 (plan.price > 0 && user?.is_pro) ? 'Current Plan' :
                 plan.cta}
              </button>

              <ul className="mt-10 space-y-4 text-sm leading-6 text-gray-600 dark:text-gray-300">
                {plan.features.map((feature) => (
                  <li key={feature} className="flex gap-x-3">
                    <CheckIcon className="h-6 w-5 flex-none text-primary-600" aria-hidden="true" />
                    {feature}
                  </li>
                ))}
                {plan.limitations?.map((limitation) => (
                  <li key={limitation} className="flex gap-x-3">
                    <XMarkIcon className="h-6 w-5 flex-none text-gray-400" aria-hidden="true" />
                    <span className="text-gray-400">{limitation}</span>
                  </li>
                ))}
              </ul>
            </motion.div>
          ))}
        </div>

        <motion.div
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          transition={{ duration: 0.5, delay: 0.3 }}
          className="mt-16 text-center"
        >
          <p className="text-sm text-gray-600 dark:text-gray-300">
            All plans include a 7-day money-back guarantee. No questions asked.
          </p>
        </motion.div>
      </div>
    </div>
  );
};

export default PricingPage;