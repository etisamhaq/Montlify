import React from 'react';
import { motion } from 'framer-motion';

const LoadingScreen: React.FC = () => {
  return (
    <div className="fixed inset-0 flex items-center justify-center bg-gray-50 dark:bg-gray-950">
      {/* Soft brand glow */}
      <div className="pointer-events-none absolute inset-0 overflow-hidden">
        <div className="absolute left-1/2 top-1/2 h-72 w-72 -translate-x-1/2 -translate-y-1/2 rounded-full bg-primary-300/20 blur-3xl dark:bg-primary-600/20" />
      </div>

      <div className="relative text-center">
        <div className="relative inline-flex items-center justify-center">
          {/* Spinning ring */}
          <motion.span
            className="absolute h-20 w-20 rounded-2xl border-2 border-transparent border-t-primary-500 border-r-accent-500"
            animate={{ rotate: 360 }}
            transition={{ duration: 1, repeat: Infinity, ease: 'linear' }}
          />
          <motion.div
            className="inline-block"
            animate={{ scale: [1, 1.08, 1] }}
            transition={{ duration: 1.2, repeat: Infinity, ease: 'easeInOut' }}
          >
            <img
              src="/logo.jpg"
              alt="Montlify"
              className="h-14 w-14 rounded-xl shadow-card"
            />
          </motion.div>
        </div>
        <p className="mt-6 text-sm font-medium text-gray-500 dark:text-gray-400">
          Loading Montlify…
        </p>
      </div>
    </div>
  );
};

export default LoadingScreen;
