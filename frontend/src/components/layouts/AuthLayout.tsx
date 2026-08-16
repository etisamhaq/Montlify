import React from 'react';
import { Outlet, Link } from 'react-router-dom';
import { motion } from 'framer-motion';
import { CheckIcon } from '@heroicons/react/24/outline';

const AuthLayout: React.FC = () => {
  const highlights = [
    '38+ AI tools, agents & automation in one platform',
    'No credit card required to start',
    'Cancel anytime — Pro from just $12/month',
  ];

  return (
    <div className="flex min-h-screen bg-gray-50 dark:bg-gray-950">
      {/* Left side - Auth form */}
      <div className="flex flex-1 flex-col items-center justify-center px-4 py-12 sm:px-6 lg:px-8">
        <div className="w-full max-w-md">
          <motion.div
            initial={{ opacity: 0, y: 16 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.5 }}
          >
            <div className="mb-8 text-center">
              <Link to="/" className="inline-flex items-center gap-2">
                <img
                  src="/logo.jpg"
                  alt="Montlify"
                  className="h-11 w-11 rounded-xl ring-1 ring-gray-200 dark:ring-gray-700"
                />
                <span className="text-2xl font-bold tracking-tightish text-gray-900 dark:text-white">
                  Montlify
                </span>
              </Link>
            </div>
            <Outlet />
          </motion.div>
        </div>
      </div>

      {/* Right side - Brand panel */}
      <div className="relative hidden lg:block lg:flex-1">
        <div className="absolute inset-0 bg-gradient-to-br from-primary-600 via-primary-700 to-accent-700">
          {/* Decorative blobs */}
          <div className="absolute inset-0 overflow-hidden">
            <div className="absolute -right-24 -top-24 h-96 w-96 rounded-full bg-white/10 blur-3xl" />
            <div className="absolute -bottom-24 -left-24 h-96 w-96 rounded-full bg-accent-400/20 blur-3xl" />
          </div>

          <div className="relative flex h-full items-center justify-center p-12">
            <div className="max-w-md text-white">
              <h2 className="text-4xl font-bold leading-tight">
                Your all-in-one AI platform
              </h2>
              <p className="mt-4 text-lg leading-relaxed text-white/85">
                38+ AI tools, AI agents, and automation in a single workspace — to write,
                research, learn, create, and run your business, effortlessly.
              </p>

              <ul className="mt-8 space-y-3">
                {highlights.map((item) => (
                  <li key={item} className="flex items-center gap-3 text-white/90">
                    <span className="flex h-6 w-6 flex-shrink-0 items-center justify-center rounded-full bg-white/20">
                      <CheckIcon className="h-4 w-4" />
                    </span>
                    <span className="text-sm font-medium">{item}</span>
                  </li>
                ))}
              </ul>

              <div className="mt-10 flex gap-10 border-t border-white/15 pt-8">
                <div>
                  <div className="text-3xl font-bold">38+</div>
                  <div className="text-sm text-white/70">AI Tools</div>
                </div>
                <div>
                  <div className="text-3xl font-bold">20+</div>
                  <div className="text-sm text-white/70">Languages</div>
                </div>
                <div>
                  <div className="text-3xl font-bold">$12</div>
                  <div className="text-sm text-white/70">Per month</div>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};

export default AuthLayout;
