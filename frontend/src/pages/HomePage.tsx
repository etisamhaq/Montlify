import React from 'react';
import { Link } from 'react-router-dom';
import { motion } from 'framer-motion';
import { 
  CheckIcon, 
  PencilSquareIcon, 
  DocumentTextIcon, 
  AcademicCapIcon,
  SparklesIcon,
  LanguageIcon,
  ChartBarIcon,
  EyeIcon
} from '@heroicons/react/24/outline';

const HomePage: React.FC = () => {
  const features = [
    {
      name: 'VisiSense AI Screen Analyzer',
      description: 'Extract text from screenshots with OCR, analyze content in multiple languages, and get instant AI insights.',
      icon: EyeIcon,
    },
    {
      name: 'AI-Powered Paraphrasing',
      description: 'Rewrite text instantly with multiple modes: formal, creative, simple, and more.',
      icon: PencilSquareIcon,
    },
    {
      name: 'Smart Essay Writer',
      description: 'Generate well-structured essays with AI assistance and proper citations.',
      icon: DocumentTextIcon,
    },
    {
      name: 'Grammar & Style Checker',
      description: 'Fix grammar errors and improve writing style with context-aware suggestions.',
      icon: CheckIcon,
    },
    {
      name: 'Study Tools',
      description: 'Create summaries, flashcards, and quizzes from any text content.',
      icon: AcademicCapIcon,
    },
    {
      name: 'Multi-language Support',
      description: 'Translate and work with content in 20+ languages seamlessly.',
      icon: LanguageIcon,
    },
  ];

  const stats = [
    { label: 'Time Saved Per Day', value: '2+ Hours' },
    { label: 'Tools Available', value: '100+' },
    { label: 'Productivity Increase', value: '75%' },
    { label: 'Languages Supported', value: '20+' },
  ];

  return (
    <div className="relative">
      {/* Hero Section */}
      <div className="relative overflow-hidden bg-gradient-to-br from-primary-50 to-primary-100 dark:from-gray-900 dark:to-gray-800">
        <div className="mx-auto max-w-7xl px-4 py-24 sm:px-6 lg:px-8">
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.5 }}
            className="text-center"
          >
            <h1 className="text-5xl font-bold tracking-tight text-gray-900 dark:text-white sm:text-6xl">
              Welcome to <span className="text-primary-600">Montlify</span>
              <br />
              <span className="text-4xl">100+ AI Tools in One Platform</span>
            </h1>
            <p className="mx-auto mt-6 max-w-2xl text-lg text-gray-600 dark:text-gray-300">
              Access 100+ advanced AI tools for just $5/month with unlimited usage. 
              Writing, education, research, and productivity - all in one powerful platform.
            </p>
            <div className="mt-10 flex items-center justify-center gap-x-6">
              <Link
                to="/register"
                className="rounded-md bg-primary-600 px-6 py-3 text-lg font-semibold text-white shadow-sm hover:bg-primary-700 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-primary-600"
              >
                Get Started Free
              </Link>
              <Link
                to="/tools"
                className="text-lg font-semibold leading-6 text-gray-900 dark:text-white"
              >
                Explore Tools <span aria-hidden="true">→</span>
              </Link>
            </div>
          </motion.div>
        </div>
        
        {/* Decorative background elements */}
        <div className="absolute inset-x-0 top-0 -z-10 h-[64rem] transform-gpu overflow-hidden blur-3xl">
          <div
            className="relative left-[calc(50%-11rem)] aspect-[1155/678] w-[36.125rem] -translate-x-1/2 rotate-[30deg] bg-gradient-to-tr from-primary-300 to-primary-600 opacity-30 sm:left-[calc(50%-30rem)] sm:w-[72.1875rem]"
            style={{
              clipPath:
                'polygon(74.1% 44.1%, 100% 61.6%, 97.5% 26.9%, 85.5% 0.1%, 80.7% 2%, 72.5% 32.5%, 60.2% 62.4%, 52.4% 68.1%, 47.5% 58.3%, 45.2% 34.5%, 27.5% 76.7%, 0.1% 64.9%, 17.9% 100%, 27.6% 76.8%, 76.1% 97.7%, 74.1% 44.1%)',
            }}
          />
        </div>
      </div>

      {/* Features Section */}
      <div className="py-24 sm:py-32">
        <div className="mx-auto max-w-7xl px-6 lg:px-8">
          <div className="mx-auto max-w-2xl text-center">
            <h2 className="text-base font-semibold leading-7 text-primary-600">Everything you need</h2>
            <p className="mt-2 text-3xl font-bold tracking-tight text-gray-900 dark:text-white sm:text-4xl">
              Powerful AI Tools at Your Fingertips
            </p>
            <p className="mt-6 text-lg leading-8 text-gray-600 dark:text-gray-300">
              Our platform offers a comprehensive suite of AI-powered writing tools designed to enhance your productivity and improve your content quality.
            </p>
          </div>
          <div className="mx-auto mt-16 max-w-2xl sm:mt-20 lg:mt-24 lg:max-w-none">
            <dl className="grid max-w-xl grid-cols-1 gap-x-8 gap-y-16 lg:max-w-none lg:grid-cols-3">
              {features.map((feature) => (
                <motion.div
                  key={feature.name}
                  initial={{ opacity: 0, y: 20 }}
                  whileInView={{ opacity: 1, y: 0 }}
                  transition={{ duration: 0.5 }}
                  viewport={{ once: true }}
                  className="flex flex-col"
                >
                  <dt className="text-base font-semibold leading-7 text-gray-900 dark:text-white">
                    <div className="mb-6 flex h-10 w-10 items-center justify-center rounded-lg bg-primary-600">
                      <feature.icon className="h-6 w-6 text-white" aria-hidden="true" />
                    </div>
                    {feature.name}
                  </dt>
                  <dd className="mt-1 flex flex-auto flex-col text-base leading-7 text-gray-600 dark:text-gray-300">
                    <p className="flex-auto">{feature.description}</p>
                  </dd>
                </motion.div>
              ))}
            </dl>
          </div>
        </div>
      </div>

      {/* Stats Section */}
      <div className="bg-gray-900 py-24 sm:py-32">
        <div className="mx-auto max-w-7xl px-6 lg:px-8">
          <div className="mx-auto max-w-2xl lg:max-w-none">
            <div className="text-center">
              <h2 className="text-3xl font-bold tracking-tight text-white sm:text-4xl">
                Boost Your Productivity with AI
              </h2>
              <p className="mt-4 text-lg leading-8 text-gray-300">
                Save time, enhance quality, and streamline your content creation workflow
              </p>
            </div>
            <dl className="mt-16 grid grid-cols-1 gap-0.5 overflow-hidden rounded-2xl text-center sm:grid-cols-2 lg:grid-cols-4">
              {stats.map((stat) => (
                <motion.div
                  key={stat.label}
                  initial={{ scale: 0.9, opacity: 0 }}
                  whileInView={{ scale: 1, opacity: 1 }}
                  transition={{ duration: 0.5 }}
                  viewport={{ once: true }}
                  className="flex flex-col bg-white/5 p-8"
                >
                  <dt className="text-sm font-semibold leading-6 text-gray-300">{stat.label}</dt>
                  <dd className="order-first text-3xl font-semibold tracking-tight text-white">
                    {stat.value}
                  </dd>
                </motion.div>
              ))}
            </dl>
          </div>
        </div>
      </div>

      {/* CTA Section */}
      <div className="relative isolate overflow-hidden bg-primary-600 px-6 py-24 sm:px-24 xl:py-32">
        <h2 className="mx-auto max-w-2xl text-center text-3xl font-bold tracking-tight text-white sm:text-4xl">
          Start Writing Better Today
        </h2>
        <p className="mx-auto mt-2 max-w-xl text-center text-lg leading-8 text-primary-100">
          Join thousands of writers who are already using our AI tools to create amazing content.
        </p>
        <div className="mt-10 flex items-center justify-center">
          <Link
            to="/register"
            className="rounded-md bg-white px-6 py-3 text-base font-semibold text-primary-600 shadow-sm hover:bg-primary-50 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-white"
          >
            Get Started for Free
          </Link>
        </div>
        <svg
          viewBox="0 0 1024 1024"
          className="absolute left-1/2 top-1/2 -z-10 h-[64rem] w-[64rem] -translate-x-1/2"
          aria-hidden="true"
        >
          <circle
            cx={512}
            cy={512}
            r={512}
            fill="url(#gradient)"
            fillOpacity="0.15"
          />
          <defs>
            <radialGradient
              id="gradient"
              cx={0}
              cy={0}
              r={1}
              gradientUnits="userSpaceOnUse"
              gradientTransform="translate(512 512) rotate(90) scale(512)"
            >
              <stop stopColor="#7C3AED" />
              <stop offset={1} stopColor="#4F46E5" stopOpacity={0} />
            </radialGradient>
          </defs>
        </svg>
      </div>
    </div>
  );
};

export default HomePage;