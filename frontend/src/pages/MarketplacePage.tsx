import React from 'react';
import { useQuery } from '@tanstack/react-query';
import { motion } from 'framer-motion';
import { Link } from 'react-router-dom';
import { apiClient } from '../services/api';
import { usePageTitle } from '../hooks/usePageTitle';
import SEOHead from '../components/SEOHead';
import {
  ArrowTopRightOnSquareIcon,
  SparklesIcon,
  RocketLaunchIcon,
  PlusCircleIcon,
} from '@heroicons/react/24/outline';

interface MarketplaceTool {
  name: string;
  slug: string;
  description: string;
  external_url: string;
  icon: string;
  is_free: boolean;
}

interface MarketplaceResponse {
  count: number;
  results: MarketplaceTool[];
  can_submit_tools: boolean;
  submission_status: 'coming_soon' | string;
}

const MarketplacePage: React.FC = () => {
  usePageTitle('Marketplace', 'Discover external AI tools in the Montlify Marketplace. Free to access for logged-in users.');

  const { data, isLoading, error } = useQuery<MarketplaceResponse>({
    queryKey: ['marketplace-tools'],
    queryFn: () => apiClient.get('/tools/marketplace/'),
  });

  const tools = data?.results || [];

  return (
    <div className="bg-white dark:bg-gray-900 min-h-screen">
      <SEOHead
        title="Marketplace"
        description="Discover external AI tools in the Montlify Marketplace. Free to access for logged-in users."
        canonical="/marketplace"
        keywords="AI marketplace, Montlify marketplace, external AI tools, prepza, logiforge, vixora, slideo"
        noIndex
      />

      <div className="mx-auto max-w-7xl px-6 lg:px-8 py-14">
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.4 }}
          className="text-center"
        >
          <div className="inline-flex items-center gap-2 px-4 py-2 rounded-full bg-primary-100 dark:bg-primary-900/40 text-primary-700 dark:text-primary-300 text-sm font-medium">
            <SparklesIcon className="h-4 w-4" />
            Montlify Marketplace
          </div>
          <h1 className="mt-4 text-4xl font-bold text-gray-900 dark:text-white">Discover AI Tools Beyond Montlify</h1>
          <p className="mt-4 text-lg text-gray-600 dark:text-gray-300 max-w-3xl mx-auto">
            Access partner and external tools curated by Montlify. Marketplace access is free for all logged-in users.
          </p>
        </motion.div>

        {isLoading ? (
          <div className="mt-12 grid grid-cols-1 md:grid-cols-2 gap-6">
            {[1, 2, 3, 4].map((i) => (
              <div key={i} className="animate-pulse rounded-2xl border border-gray-200 dark:border-gray-700 p-6">
                <div className="h-6 bg-gray-200 dark:bg-gray-700 rounded w-1/3 mb-4" />
                <div className="h-4 bg-gray-200 dark:bg-gray-700 rounded w-full mb-2" />
                <div className="h-4 bg-gray-200 dark:bg-gray-700 rounded w-2/3" />
              </div>
            ))}
          </div>
        ) : error ? (
          <div className="mt-12 text-center text-red-500">Failed to load marketplace tools. Please try again.</div>
        ) : (
          <div className="mt-12 grid grid-cols-1 md:grid-cols-2 gap-6">
            {tools.map((tool, index) => (
              <motion.div
                key={tool.slug}
                initial={{ opacity: 0, y: 16 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ delay: index * 0.08 }}
                className="rounded-2xl border border-gray-200 dark:border-gray-700 bg-white dark:bg-gray-800 p-6 shadow-sm hover:shadow-md transition-shadow"
              >
                <div className="flex items-start justify-between gap-3">
                  <div>
                    <h3 className="text-xl font-semibold text-gray-900 dark:text-white">{tool.name}</h3>
                    <p className="mt-2 text-gray-600 dark:text-gray-300">{tool.description}</p>
                  </div>
                  <span className="text-xs px-2 py-1 rounded-full bg-green-100 dark:bg-green-900/40 text-green-700 dark:text-green-300 font-medium">
                    Free
                  </span>
                </div>

                <a
                  href={tool.external_url}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="mt-6 inline-flex items-center rounded-lg bg-primary-600 px-4 py-2.5 text-white font-semibold hover:bg-primary-500 transition-colors"
                >
                  Open Tool
                  <ArrowTopRightOnSquareIcon className="h-4 w-4 ml-2" />
                </a>
              </motion.div>
            ))}
          </div>
        )}

        <motion.div
          initial={{ opacity: 0, y: 20 }}
          whileInView={{ opacity: 1, y: 0 }}
          viewport={{ once: true }}
          className="mt-14 rounded-2xl border border-dashed border-primary-300 dark:border-primary-700 bg-primary-50/60 dark:bg-primary-900/20 p-8"
        >
          <div className="flex items-center gap-3 text-primary-700 dark:text-primary-300">
            <PlusCircleIcon className="h-6 w-6" />
            <h2 className="text-xl font-semibold">Add Your Tool (Coming Soon)</h2>
          </div>
          <p className="mt-3 text-gray-700 dark:text-gray-300">
            Soon, creators will be able to submit and list their own AI tools in the Montlify Marketplace.
            We’re preparing review, quality, and trust systems before opening submissions.
          </p>
          <div className="mt-4 inline-flex items-center gap-2 text-sm text-primary-700 dark:text-primary-300 font-medium">
            <RocketLaunchIcon className="h-4 w-4" />
            Submission portal launch planned in a future release
          </div>
        </motion.div>

        <div className="mt-10 text-center">
          <Link to="/tools" className="text-primary-600 hover:text-primary-500 font-semibold">
            Back to Montlify Tools
          </Link>
        </div>
      </div>
    </div>
  );
};

export default MarketplacePage;