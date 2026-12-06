import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import { motion } from 'framer-motion';
import { usePageTitle } from '../hooks/usePageTitle';
import SEOHead from '../components/SEOHead';
import PromoVideoSection from '../components/PromoVideoSection';
import { useAuthStore } from '../store/authStore';
import { PERSONAS, personaColors, personaIcons } from '../config/personas';
import {
  CheckIcon,
  PencilSquareIcon,
  AcademicCapIcon,
  MagnifyingGlassCircleIcon,
  PhotoIcon,
  BeakerIcon,
  ChartBarIcon,
  SparklesIcon,
  ArrowRightIcon,
  GlobeAltIcon,
  ShieldCheckIcon,
  CurrencyDollarIcon,
  ArrowTopRightOnSquareIcon,
  CpuChipIcon,
  RocketLaunchIcon,
  WrenchScrewdriverIcon,
  UserGroupIcon,
  AdjustmentsHorizontalIcon,
  ChatBubbleLeftRightIcon,
  EyeIcon,
  CodeBracketIcon,
  BookOpenIcon,
  LinkIcon,
  CalendarDaysIcon,
  HandRaisedIcon,
} from '@heroicons/react/24/outline';

const GITHUB_URL = 'https://github.com/etisamhaq/Montlify';

const categoryColorMap: Record<string, { bg: string; text: string }> = {
  blue: { bg: 'bg-blue-100 dark:bg-blue-900/30', text: 'text-blue-600 dark:text-blue-400' },
  purple: { bg: 'bg-purple-100 dark:bg-purple-900/30', text: 'text-purple-600 dark:text-purple-400' },
  pink: { bg: 'bg-pink-100 dark:bg-pink-900/30', text: 'text-pink-600 dark:text-pink-400' },
  green: { bg: 'bg-green-100 dark:bg-green-900/30', text: 'text-green-600 dark:text-green-400' },
  indigo: { bg: 'bg-indigo-100 dark:bg-indigo-900/30', text: 'text-indigo-600 dark:text-indigo-400' },
  orange: { bg: 'bg-orange-100 dark:bg-orange-900/30', text: 'text-orange-600 dark:text-orange-400' },
};

const HomePage: React.FC = () => {
  usePageTitle(undefined, 'Montlify — open-source AI agents that research, write, and get work done. Build an agent, give it a goal, and watch every step. Start free.');
  const { isAuthenticated } = useAuthStore();
  const [selectedCategory, setSelectedCategory] = useState('all');
  const ctaLink = isAuthenticated ? '/agents' : '/register';

  // Tool categories with their tools
  const toolCategories = [
    {
      id: 'writing',
      name: 'Writing & Content',
      icon: PencilSquareIcon,
      color: 'blue',
      tools: [
        'AI Paraphrasing Tool',
        'Grammar & Style Checker',
        'Essay Writer',
        'Writing Improver',
        'Title Generator',
        'Meta Description Generator',
        'Email Writer',
        'Social Media Post Generator',
      ],
      count: 8
    },
    {
      id: 'education',
      name: 'Education & Study',
      icon: AcademicCapIcon,
      color: 'purple',
      tools: [
        'Quiz Generator',
        'Flashcard Creator',
        'Course Outline Creator',
        'Citation Generator',
        'Research Assistant',
        'Text Summarizer',
        'Content Outline Generator',
      ],
      count: 7
    },
    {
      id: 'media',
      name: 'Media & Visual',
      icon: PhotoIcon,
      color: 'pink',
      tools: [
        'VisiSense AI Screen Analyzer',
        'Video Downloader',
        'Video Chat AI',
        'Image Comparison Tool',
      ],
      count: 4
    },
    {
      id: 'productivity',
      name: 'Productivity & Utility',
      icon: ChartBarIcon,
      color: 'green',
      tools: [
        'Language Translator',
        'Code Generator',
        'Resume Builder',
        'Tone Analyzer',
        'Plagiarism Checker',
        'Content Repurposer',
      ],
      count: 6
    },
    {
      id: 'seo',
      name: 'SEO & Marketing',
      icon: MagnifyingGlassCircleIcon,
      color: 'orange',
      tools: [
        'LinkedIn Post Optimizer',
        'Keyword Extractor',
        'Content Calendar',
        'Meta Description Generator',
      ],
      count: 4
    }
  ];

  const features = [
    {
      name: 'Agents That Use Real Tools',
      description: 'Each agent plans the steps, then calls the tools it needs: 30+ built-in tools plus live web search with sources. It works through the task instead of guessing an answer.',
      icon: CpuChipIcon,
    },
    {
      name: 'Every Step Is Visible',
      description: 'Watch the agent think, call tools, and use results in a live step-by-step view. Every run is saved with its tokens and cost, so nothing is a black box.',
      icon: EyeIcon,
    },
    {
      name: 'Open Source & Self-Hostable',
      description: 'MIT-licensed. Run Montlify on your own servers with Docker so your data stays with you, or use the hosted version and start in seconds.',
      icon: CodeBracketIcon,
    },
    {
      name: 'Secure by Design',
      description: 'Role-based access, two-factor authentication, an audit log for privileged actions, and httpOnly cookie sessions. Your data is never used to train models.',
      icon: ShieldCheckIcon,
    },
  ];

  const stats = [
    { label: 'Built-in tools agents can use', value: '30+', icon: BeakerIcon },
    { label: 'Ready-made starter agents', value: '4', icon: RocketLaunchIcon },
    { label: 'Languages supported', value: '20+', icon: GlobeAltIcon },
  ];

  const faqs = [
    {
      question: 'What is Montlify?',
      answer: 'Montlify is an open-source platform for AI agents. You create an agent with a role and a set of tools, give it a goal, and it plans the steps, searches the web, uses the tools, and delivers the result while showing every step. The 30+ built-in tools can also be used on their own.'
    },
    {
      question: 'How is an agent different from a chatbot?',
      answer: 'A chatbot answers from what it already knows. A Montlify agent takes actions to finish a task: it decides which tools to call (research, writing, summarizing, translating, and more), searches the live web with sources, uses the results, and stops when the job is done. You see each step and what it cost.'
    },
    {
      question: 'Can I build my own agents?',
      answer: 'Yes. Start from a ready-made agent (Research Analyst, SEO & Marketing Strategist, Writing Assistant, Study Buddy) or create your own: give it a name, instructions, and the tools it may use. Coming next: agents that use your company documents, connect to tools like Gmail and HubSpot, run on a schedule, and ask for approval before acting.'
    },
    {
      question: 'Can my company self-host Montlify?',
      answer: 'Yes. Montlify is open source under the MIT license. The repository includes a Docker setup that runs the full stack on your own server, so your data never has to leave your infrastructure.'
    },
    {
      question: 'How much does it cost?',
      answer: 'The hosted version is free to start, no credit card required. Pro is $12/month for more agent runs, every premium tool, and up to 2,000 tool uses per month. Self-hosting is free.'
    },
    {
      question: 'Do I need technical knowledge?',
      answer: 'No. Describe what you need in plain language and the agent picks the tools. Developers can go further: add new tools in Python, write YAML workflows, or self-host and extend the platform.'
    },
    {
      question: 'Is my data secure?',
      answer: 'Absolutely. Your data is encrypted, never sold or shared with third parties, and never used to train AI models. Privacy is the default, not an add-on.'
    }
  ];

  const filteredCategories = selectedCategory === 'all'
    ? toolCategories
    : toolCategories.filter(cat => cat.id === selectedCategory);

  return (
    <div className="relative">
      <SEOHead
        description="Montlify is an open-source agentic AI platform. Build AI agents that research the web with sources, use 30+ tools, and show every step. Start free or self-host."
        canonical="/"
        keywords="agentic AI platform, AI agents, open source AI agents, AI agent builder, self-hosted AI, AI research agent, AI automation, MCP, AI tools"
        jsonLd={{
          '@context': 'https://schema.org',
          '@type': 'WebApplication',
          name: 'Montlify',
          url: 'https://montlify.com',
          applicationCategory: 'BusinessApplication',
          operatingSystem: 'Web',
          description: 'Open-source agentic AI platform: build AI agents that research, write, and use 30+ tools, with every step visible.',
          offers: {
            '@type': 'AggregateOffer',
            lowPrice: '0',
            highPrice: '12.00',
            priceCurrency: 'USD',
          },
        }}
      />
      {/* Hero Section with Animated Background */}
      <div className="relative overflow-hidden bg-gradient-to-br from-primary-50 via-white to-purple-50 dark:from-gray-900 dark:via-gray-800 dark:to-purple-900">
        {/* Animated background elements */}
        <div className="absolute inset-0 overflow-hidden">
          <div className="absolute -top-40 -right-40 w-80 h-80 bg-primary-300 rounded-full mix-blend-multiply filter blur-xl opacity-30 animate-blob"></div>
          <div className="absolute -bottom-40 -left-40 w-80 h-80 bg-purple-300 rounded-full mix-blend-multiply filter blur-xl opacity-30 animate-blob" style={{ animationDelay: '2s' }}></div>
          <div className="absolute top-40 left-1/2 w-80 h-80 bg-pink-300 rounded-full mix-blend-multiply filter blur-xl opacity-30 animate-blob" style={{ animationDelay: '4s' }}></div>
        </div>

        <div className="relative mx-auto max-w-7xl px-4 py-24 sm:px-6 lg:px-8">
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.5 }}
            className="text-center"
          >
            {/* Badge */}
            <motion.div
              initial={{ opacity: 0, scale: 0.9 }}
              animate={{ opacity: 1, scale: 1 }}
              transition={{ delay: 0.1 }}
              className="inline-flex items-center gap-2 px-4 py-2 bg-primary-100 dark:bg-primary-900/50 rounded-full mb-6"
            >
              <SparklesIcon className="w-5 h-5 text-primary-600 dark:text-primary-400" />
              <span className="text-sm font-medium text-primary-700 dark:text-primary-300">
                Open-source agentic AI platform
              </span>
            </motion.div>

            <h1 className="text-5xl md:text-6xl lg:text-7xl font-bold tracking-tight text-gray-900 dark:text-white">
              AI agents that
              <br />
              <span className="bg-gradient-to-r from-primary-600 to-purple-600 bg-clip-text text-transparent">
                get the work done
              </span>
            </h1>

            <p className="mx-auto mt-6 max-w-3xl text-xl text-gray-600 dark:text-gray-300">
              Give an agent a role and a goal. It plans the steps, searches the web with sources,
              uses 30+ built-in tools, and shows you every step as it works. Use it here for free,
              or self-host it on your own servers.
            </p>

            <div className="mt-10 flex flex-col sm:flex-row items-center justify-center gap-4">
              <Link
                to={ctaLink}
                className="group relative px-8 py-4 bg-gradient-to-r from-primary-600 to-purple-600 text-white font-semibold rounded-xl shadow-lg hover:shadow-xl transform hover:-translate-y-0.5 transition-all duration-200"
              >
                <span className="flex items-center gap-2">
                  {isAuthenticated ? 'Open your agents' : 'Build your first agent'}
                  <ArrowRightIcon className="w-5 h-5 group-hover:translate-x-1 transition-transform" />
                </span>
              </Link>
              <a
                href="#how-it-works"
                className="px-8 py-4 bg-white dark:bg-gray-800 text-gray-900 dark:text-white font-semibold rounded-xl shadow-md hover:shadow-lg border border-gray-200 dark:border-gray-700 transform hover:-translate-y-0.5 transition-all duration-200"
              >
                See how it works
              </a>
              <a
                href={GITHUB_URL}
                target="_blank"
                rel="noopener noreferrer"
                className="inline-flex items-center gap-2 px-8 py-4 bg-transparent text-primary-700 dark:text-primary-300 font-semibold rounded-xl border border-primary-200 dark:border-primary-800 hover:bg-primary-50 dark:hover:bg-primary-900/20 transition-all duration-200"
              >
                <CodeBracketIcon className="w-5 h-5" />
                View on GitHub
              </a>
            </div>

            {/* Trust badges */}
            <div className="mt-12 flex flex-wrap items-center justify-center gap-8 text-sm text-gray-600 dark:text-gray-400">
              <div className="flex items-center gap-2">
                <CheckIcon className="w-5 h-5 text-green-500" />
                <span>Free to start, no credit card</span>
              </div>
              <div className="flex items-center gap-2">
                <CheckIcon className="w-5 h-5 text-green-500" />
                <span>Open source (MIT)</span>
              </div>
              <div className="flex items-center gap-2">
                <CheckIcon className="w-5 h-5 text-green-500" />
                <span>Self-host with Docker</span>
              </div>
            </div>
          </motion.div>
        </div>
      </div>

      {/* How it works */}
      <div id="how-it-works" className="py-24 bg-white dark:bg-gray-900 scroll-mt-16">
        <div className="mx-auto max-w-7xl px-6 lg:px-8">
          <div className="mx-auto max-w-2xl text-center">
            <h2 className="text-base font-semibold leading-7 text-primary-600">How it works</h2>
            <p className="mt-2 text-3xl font-bold tracking-tight text-gray-900 dark:text-white sm:text-4xl">
              From a goal to a finished result
            </p>
            <p className="mt-4 text-lg text-gray-600 dark:text-gray-300">
              You describe the outcome. The agent works out the steps and does them.
            </p>
          </div>
          <div className="mx-auto mt-16 grid max-w-2xl grid-cols-1 gap-8 lg:max-w-none lg:grid-cols-3">
            {[
              {
                step: '1',
                name: 'Set up an agent',
                description: 'Pick a ready-made agent or create your own: a name, instructions for how it should work, and the tools it is allowed to use.',
                icon: AdjustmentsHorizontalIcon,
              },
              {
                step: '2',
                name: 'Give it a goal',
                description: '"Research our top three competitors and write a one-page brief." The agent plans the steps, searches the web, and calls tools like research, summarize, and write.',
                icon: ChatBubbleLeftRightIcon,
              },
              {
                step: '3',
                name: 'Review the result',
                description: 'Follow every step live, check the sources it cited, and get the finished output. Each run is saved with its steps, tokens, and cost.',
                icon: EyeIcon,
              },
            ].map((item, index) => (
              <motion.div
                key={item.name}
                initial={{ opacity: 0, y: 20 }}
                whileInView={{ opacity: 1, y: 0 }}
                transition={{ delay: index * 0.1 }}
                viewport={{ once: true }}
                className="relative rounded-2xl border border-gray-200 bg-gray-50 p-8 dark:border-gray-700 dark:bg-gray-800"
              >
                <div className="flex items-center gap-3">
                  <span className="flex h-10 w-10 items-center justify-center rounded-full bg-gradient-to-br from-primary-500 to-purple-500 text-base font-bold text-white">
                    {item.step}
                  </span>
                  <item.icon className="h-6 w-6 text-primary-600 dark:text-primary-400" aria-hidden="true" />
                </div>
                <h3 className="mt-6 text-xl font-semibold text-gray-900 dark:text-white">{item.name}</h3>
                <p className="mt-2 text-gray-600 dark:text-gray-300">{item.description}</p>
              </motion.div>
            ))}
          </div>
        </div>
      </div>

      {/* Starter agents / use cases */}
      <div className="py-24 bg-gray-50 dark:bg-gray-800/50">
        <div className="mx-auto max-w-7xl px-6 lg:px-8">
          <div className="mx-auto max-w-2xl text-center">
            <h2 className="text-base font-semibold leading-7 text-primary-600">Start with a ready-made agent</h2>
            <p className="mt-2 text-3xl font-bold tracking-tight text-gray-900 dark:text-white sm:text-4xl">
              Agents for real work, available today
            </p>
            <p className="mt-4 text-lg text-gray-600 dark:text-gray-300">
              Use them as they are, or create your own with the instructions and tools your team needs.
            </p>
          </div>
          <div className="mx-auto mt-16 grid max-w-2xl grid-cols-1 gap-6 sm:grid-cols-2 lg:max-w-none lg:grid-cols-4">
            {[
              {
                name: 'Research Analyst',
                job: 'Market and competitor research',
                description: 'Searches the web, reads the sources, and returns a clear summary with citations you can check.',
                icon: MagnifyingGlassCircleIcon,
              },
              {
                name: 'SEO & Marketing Strategist',
                job: 'Content and campaigns',
                description: 'Turns a topic into content ideas, SEO copy, social posts, and a publishing calendar.',
                icon: ChartBarIcon,
              },
              {
                name: 'Writing Assistant',
                job: 'Drafts, emails, and docs',
                description: 'Drafts, rewrites, and polishes anything from a client email to a blog post, in the tone you need.',
                icon: PencilSquareIcon,
              },
              {
                name: 'Study Buddy',
                job: 'Training and onboarding',
                description: 'Explains topics and builds flashcards, quizzes, and study plans for students or new hires.',
                icon: AcademicCapIcon,
              },
            ].map((agent, index) => (
              <motion.div
                key={agent.name}
                initial={{ opacity: 0, y: 20 }}
                whileInView={{ opacity: 1, y: 0 }}
                transition={{ delay: index * 0.08 }}
                viewport={{ once: true }}
                className="flex flex-col rounded-2xl bg-white p-6 shadow-md ring-1 ring-gray-200 dark:bg-gray-900 dark:ring-gray-700"
              >
                <div className="inline-flex h-11 w-11 items-center justify-center rounded-xl bg-primary-50 dark:bg-primary-900/40">
                  <agent.icon className="h-6 w-6 text-primary-600 dark:text-primary-400" aria-hidden="true" />
                </div>
                <p className="mt-4 text-xs font-semibold uppercase tracking-wide text-primary-600 dark:text-primary-400">{agent.job}</p>
                <h3 className="mt-1 text-lg font-semibold text-gray-900 dark:text-white">{agent.name}</h3>
                <p className="mt-2 flex-1 text-sm text-gray-600 dark:text-gray-300">{agent.description}</p>
              </motion.div>
            ))}
          </div>
          <div className="mt-12 text-center">
            <Link
              to={ctaLink}
              className="inline-flex items-center gap-2 rounded-xl bg-gradient-to-r from-primary-600 to-purple-600 px-6 py-3 font-semibold text-white shadow-lg hover:shadow-xl"
            >
              {isAuthenticated ? 'Open your agents' : 'Try an agent free'}
              <ArrowRightIcon className="h-5 w-5" />
            </Link>
          </div>
        </div>
      </div>

      <PromoVideoSection ctaLink={ctaLink} />

      {/* Tool Categories Section */}
      <div className="py-24 bg-gray-50 dark:bg-gray-900">
        <div className="mx-auto max-w-7xl px-6 lg:px-8">
          <div className="text-center">
            <h2 className="text-base font-semibold leading-7 text-primary-600">The agent's toolbox</h2>
            <p className="mt-2 text-3xl font-bold tracking-tight text-gray-900 dark:text-white sm:text-4xl">
              30+ tools your agents can use
            </p>
            <p className="mt-6 text-lg leading-8 text-gray-600 dark:text-gray-300">
              Agents pick the right tool for each step. You can also open any tool and use it directly.
            </p>

            {/* New Tools Coming Soon Message */}
            <motion.div
              initial={{ opacity: 0, y: -10 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: 0.2 }}
              className="mt-6 inline-flex items-center gap-2 px-4 py-2 bg-gradient-to-r from-purple-100 to-pink-100 dark:from-purple-900/30 dark:to-pink-900/30 rounded-full"
            >
              <SparklesIcon className="w-5 h-5 text-purple-600 dark:text-purple-400" />
              <span className="text-sm font-medium text-purple-700 dark:text-purple-300">
                Developers can add new tools in Python, and agents can use them right away.
              </span>
            </motion.div>
          </div>

          {/* Category Filter */}
          <div className="mt-10 flex flex-wrap justify-center gap-2">
            <button
              onClick={() => setSelectedCategory('all')}
              className={`px-4 py-2 rounded-full text-sm font-medium transition-all ${
                selectedCategory === 'all'
                  ? 'bg-primary-600 text-white shadow-primary'
                  : 'bg-white dark:bg-gray-800 text-gray-700 dark:text-gray-300 ring-1 ring-gray-200 dark:ring-gray-700 hover:bg-gray-100 dark:hover:bg-gray-700'
              }`}
            >
              All Categories
            </button>
            {toolCategories.map((category) => (
              <button
                key={category.id}
                onClick={() => setSelectedCategory(category.id)}
                className={`px-4 py-2 rounded-full text-sm font-medium transition-all ${
                  selectedCategory === category.id
                    ? 'bg-primary-600 text-white shadow-primary'
                    : 'bg-white dark:bg-gray-800 text-gray-700 dark:text-gray-300 ring-1 ring-gray-200 dark:ring-gray-700 hover:bg-gray-100 dark:hover:bg-gray-700'
                }`}
              >
                {category.name}
              </button>
            ))}
          </div>

          {/* Tool Categories Grid */}
          <div className="mt-16 grid grid-cols-1 gap-8 sm:grid-cols-2 lg:grid-cols-3">
            {filteredCategories.map((category, index) => (
              <motion.div
                key={category.id}
                initial={{ opacity: 0, y: 20 }}
                whileInView={{ opacity: 1, y: 0 }}
                transition={{ delay: index * 0.1 }}
                viewport={{ once: true }}
                className="relative group"
              >
                <div className="relative p-8 bg-white dark:bg-gray-800 rounded-2xl shadow-lg hover:shadow-xl transition-all duration-300 transform hover:-translate-y-1">
                  {/* Icon */}
                  <div className={`inline-flex p-3 rounded-xl mb-4 ${categoryColorMap[category.color]?.bg || 'bg-gray-100 dark:bg-gray-900/30'}`}>
                    <category.icon className={`w-8 h-8 ${categoryColorMap[category.color]?.text || 'text-gray-600 dark:text-gray-400'}`} />
                  </div>

                  {/* Category Info */}
                  <h3 className="text-xl font-semibold text-gray-900 dark:text-white mb-2">
                    {category.name}
                  </h3>
                  <p className="text-sm text-primary-600 dark:text-primary-400 mb-4">
                    {category.count} Tools Available
                  </p>

                  {/* Tool List */}
                  <ul className="space-y-2 mb-6">
                    {category.tools.slice(0, 4).map((tool) => (
                      <li key={tool} className="flex items-start gap-2 text-sm text-gray-600 dark:text-gray-400">
                        <CheckIcon className="w-4 h-4 text-green-500 mt-0.5 flex-shrink-0" />
                        <span>{tool}</span>
                      </li>
                    ))}
                    {category.tools.length > 4 && (
                      <li className="text-sm text-primary-600 dark:text-primary-400 font-medium">
                        +{category.tools.length - 4} more tools
                      </li>
                    )}
                  </ul>
                </div>
              </motion.div>
            ))}
          </div>
        </div>
      </div>

      {/* Marketplace teaser */}
      <div className="py-10 bg-white dark:bg-gray-900 border-y border-gray-100 dark:border-gray-800">
        <div className="mx-auto max-w-7xl px-6 lg:px-8">
          <div className="flex flex-col sm:flex-row items-center justify-between gap-4 rounded-2xl bg-gradient-to-r from-indigo-50 to-purple-50 dark:from-indigo-900/20 dark:to-purple-900/20 p-6 border border-indigo-100 dark:border-indigo-800">
            <div>
              <h3 className="text-xl font-semibold text-gray-900 dark:text-white">New: Montlify Marketplace</h3>
              <p className="text-sm text-gray-600 dark:text-gray-300 mt-1">
                Access curated external AI tools like Prepza, Logiforge, Vixora, and Slideo.
              </p>
            </div>
            <Link
              to="/marketplace"
              className="inline-flex items-center rounded-lg bg-indigo-600 px-4 py-2.5 text-white font-semibold hover:bg-indigo-500 transition-colors"
            >
              Explore Marketplace
              <ArrowTopRightOnSquareIcon className="h-4 w-4 ml-2" />
            </Link>
          </div>
        </div>
      </div>

      {/* Interactive Stats Section */}
      <div className="py-24 bg-gradient-to-r from-primary-600 to-purple-600">
        <div className="mx-auto max-w-7xl px-6 lg:px-8">
          <div className="grid grid-cols-1 gap-8 sm:grid-cols-3">
            {stats.map((stat, index) => (
              <motion.div
                key={stat.label}
                initial={{ opacity: 0, scale: 0.5 }}
                whileInView={{ opacity: 1, scale: 1 }}
                transition={{ delay: index * 0.1, type: "spring" }}
                viewport={{ once: true }}
                className="text-center"
              >
                <stat.icon className="w-8 h-8 mx-auto mb-2 text-white/80" />
                <div className="text-4xl font-bold text-white">{stat.value}</div>
                <div className="mt-2 text-sm text-white/80">{stat.label}</div>
              </motion.div>
            ))}
          </div>
        </div>
      </div>

      {/* ── Persona Discovery Section ── */}
      <div className="py-24 bg-white dark:bg-gray-900">
        <div className="mx-auto max-w-7xl px-6 lg:px-8">
          <div className="mx-auto max-w-2xl text-center">
            <h2 className="text-base font-semibold leading-7 text-primary-600">Find Your Tools</h2>
            <p className="mt-2 text-3xl font-bold tracking-tight text-gray-900 dark:text-white sm:text-4xl">
              AI Tools Tailored to Your Workflow
            </p>
            <p className="mt-4 text-lg text-gray-600 dark:text-gray-300">
              Whether you're a student, content creator, or professional — discover the tools that matter most to you.
            </p>
          </div>

          <div className="mt-16 grid grid-cols-1 gap-6 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-5">
            {PERSONAS.map((persona, index) => {
              const colors = personaColors[persona.color] || personaColors.blue;
              const Icon = personaIcons[persona.id] || SparklesIcon;
              return (
                <motion.div
                  key={persona.id}
                  initial={{ opacity: 0, y: 20 }}
                  whileInView={{ opacity: 1, y: 0 }}
                  transition={{ delay: index * 0.08 }}
                  viewport={{ once: true }}
                >
                  <Link
                    to={`/for/${persona.id}`}
                    className={`group block relative p-6 rounded-2xl border ${colors.border} ${colors.bg} hover:shadow-lg transition-all duration-300 transform hover:-translate-y-1 h-full`}
                  >
                    <div className="mb-4 inline-flex h-12 w-12 items-center justify-center rounded-xl bg-white/80 ring-1 ring-inset ring-black/5 dark:bg-white/5 dark:ring-white/10">
                      <Icon className={`h-6 w-6 ${colors.text}`} aria-hidden="true" />
                    </div>
                    <h3 className={`text-lg font-bold ${colors.text} mb-2`}>{persona.label}</h3>
                    <p className="text-sm text-gray-600 dark:text-gray-400 mb-4 leading-relaxed">
                      {persona.tagline}
                    </p>
                    <div className="flex items-center gap-1.5">
                      <span className={`inline-flex items-center px-2.5 py-1 rounded-full text-xs font-medium ${colors.badge}`}>
                        {persona.toolSlugs.length} tools
                      </span>
                      <span className={`inline-flex items-center px-2.5 py-1 rounded-full text-xs font-medium ${colors.badge}`}>
                        {persona.workflows.length} workflows
                      </span>
                    </div>
                    <div className={`mt-4 flex items-center text-sm font-medium ${colors.text} group-hover:gap-2 transition-all`}>
                      <span>Explore</span>
                      <ArrowRightIcon className="w-4 h-4 ml-1 group-hover:translate-x-1 transition-transform" />
                    </div>
                  </Link>
                </motion.div>
              );
            })}
          </div>
        </div>
      </div>

      {/* Features Grid */}
      <div className="py-24">
        <div className="mx-auto max-w-7xl px-6 lg:px-8">
          <div className="mx-auto max-w-2xl text-center">
            <h2 className="text-base font-semibold leading-7 text-primary-600">Why Montlify</h2>
            <p className="mt-2 text-3xl font-bold tracking-tight text-gray-900 dark:text-white sm:text-4xl">
              Agents you can see, trust, and own
            </p>
            <p className="mt-4 text-lg text-gray-600 dark:text-gray-300">
              Built for people who need results they can check, and teams that need control over their data.
            </p>
          </div>
          <div className="mx-auto mt-16 max-w-2xl sm:mt-20 lg:mt-24 lg:max-w-none">
            <dl className="grid max-w-xl grid-cols-1 gap-x-8 gap-y-16 lg:max-w-none lg:grid-cols-4">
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
                    <div className="mb-6 flex h-12 w-12 items-center justify-center rounded-xl bg-gradient-to-br from-primary-500 to-purple-500">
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

      {/* Social Proof / Testimonials Section */}
      <div className="py-24 bg-white dark:bg-gray-800">
        <div className="mx-auto max-w-7xl px-6 lg:px-8">
          <div className="mx-auto max-w-2xl text-center">
            <h2 className="text-base font-semibold leading-7 text-primary-600">Loved by Creators</h2>
            <p className="mt-2 text-3xl font-bold tracking-tight text-gray-900 dark:text-white sm:text-4xl">
              What Our Users Say
            </p>
          </div>
          <div className="mx-auto mt-16 grid max-w-2xl grid-cols-1 gap-8 sm:grid-cols-2 lg:mx-0 lg:max-w-none lg:grid-cols-3">
            {[
              {
                name: 'Ahmad Hassan',
                role: 'Content Creator',
                avatar: 'AH',
                color: 'from-blue-500 to-cyan-500',
                quote: 'Montlify has completely transformed my workflow. I used to spend 4 hours writing a single blog post — now I can produce 3 high-quality articles in the same time. The paraphrasing and grammar tools are next level.',
                rating: 5,
              },
              {
                name: 'Abdullah Malik',
                role: 'University Student',
                avatar: 'AM',
                color: 'from-purple-500 to-pink-500',
                quote: "As a student, I can't afford expensive tools. Montlify gives me everything — essay help, citations, flashcards, and summaries — all for just $12. My grades have improved noticeably since I started using it.",
                rating: 5,
              },
              {
                name: 'Sara Noor',
                role: 'Freelance Writer',
                avatar: 'SN',
                color: 'from-orange-500 to-red-500',
                quote: "I've tried Jasper, Copy.ai, and Grammarly — none of them offer this many tools at this price. The Video Chat AI alone is worth it. I use it to research YouTube videos for my articles in minutes.",
                rating: 5,
              },
              {
                name: 'Omar Farooq',
                role: 'Digital Marketer',
                avatar: 'OF',
                color: 'from-green-500 to-emerald-500',
                quote: "The SEO tools and content calendar have been game-changers for my agency. We manage 12 client accounts and Montlify helps us stay on top of everything without breaking the budget.",
                rating: 5,
              },
              {
                name: 'Fatima Zahra',
                role: 'PhD Researcher',
                avatar: 'FZ',
                color: 'from-indigo-500 to-purple-500',
                quote: "The research assistant and summarizer save me hours every week. I analyze papers and lecture videos much faster now. It's the best tool for academic productivity I've found.",
                rating: 5,
              },
              {
                name: 'Bilal Ahmed',
                role: 'Small Business Owner',
                avatar: 'BA',
                color: 'from-pink-500 to-rose-500',
                quote: "I use Montlify for everything — product descriptions, social media posts, email newsletters. It replaced 4 different subscriptions I was paying $60+/month for. Incredible value.",
                rating: 5,
              },
            ].map((testimonial, index) => (
              <motion.div
                key={testimonial.name}
                initial={{ opacity: 0, y: 20 }}
                whileInView={{ opacity: 1, y: 0 }}
                transition={{ delay: index * 0.1 }}
                viewport={{ once: true }}
                className="flex flex-col bg-gray-50 dark:bg-gray-900 rounded-2xl p-6 shadow-md hover:shadow-lg transition-shadow"
              >
                {/* Stars */}
                <div className="flex gap-1 mb-4">
                  {Array.from({ length: testimonial.rating }).map((_, i) => (
                    <svg key={i} className="w-5 h-5 text-yellow-400" fill="currentColor" viewBox="0 0 20 20">
                      <path d="M9.049 2.927c.3-.921 1.603-.921 1.902 0l1.07 3.292a1 1 0 00.95.69h3.462c.969 0 1.371 1.24.588 1.81l-2.8 2.034a1 1 0 00-.364 1.118l1.07 3.292c.3.921-.755 1.688-1.54 1.118l-2.8-2.034a1 1 0 00-1.175 0l-2.8 2.034c-.784.57-1.838-.197-1.539-1.118l1.07-3.292a1 1 0 00-.364-1.118L2.98 8.72c-.783-.57-.38-1.81.588-1.81h3.461a1 1 0 00.951-.69l1.07-3.292z" />
                    </svg>
                  ))}
                </div>
                {/* Quote */}
                <p className="flex-1 text-gray-600 dark:text-gray-300 text-sm leading-relaxed italic">
                  "{testimonial.quote}"
                </p>
                {/* Author */}
                <div className="mt-6 flex items-center gap-3">
                  <div className={`flex-shrink-0 w-10 h-10 rounded-full bg-gradient-to-br ${testimonial.color} flex items-center justify-center text-white text-sm font-bold`}>
                    {testimonial.avatar}
                  </div>
                  <div>
                    <p className="text-sm font-semibold text-gray-900 dark:text-white">{testimonial.name}</p>
                    <p className="text-xs text-gray-500 dark:text-gray-400">{testimonial.role}</p>
                  </div>
                </div>
              </motion.div>
            ))}
          </div>
        </div>
      </div>

      {/* What's Coming Section */}
      <div className="py-24 bg-gradient-to-br from-purple-50 to-pink-50 dark:from-purple-900/20 dark:to-pink-900/20">
        <div className="mx-auto max-w-7xl px-6 lg:px-8">
          <div className="mx-auto max-w-2xl text-center">
            <motion.div
              initial={{ opacity: 0, scale: 0.95 }}
              whileInView={{ opacity: 1, scale: 1 }}
              viewport={{ once: true }}
              className="inline-flex items-center gap-2 px-3 py-1 bg-purple-100 dark:bg-purple-900/50 rounded-full mb-4"
            >
              <span className="text-xs font-semibold text-purple-700 dark:text-purple-300">ROADMAP</span>
            </motion.div>
            <h2 className="text-3xl font-bold tracking-tight text-gray-900 dark:text-white sm:text-4xl">
              Next: agents that work inside your company
            </h2>
            <p className="mt-4 text-lg text-gray-600 dark:text-gray-300">
              The roadmap is public and open to contributors. Each item below is a GitHub issue
              you can follow or help build.
            </p>
          </div>

          <div className="mx-auto mt-12 grid max-w-2xl grid-cols-1 gap-6 sm:grid-cols-2 lg:mx-0 lg:max-w-none lg:grid-cols-4">
            {[
              { name: 'Company Knowledge', description: 'Agents answer from your own documents and websites, with citations', icon: BookOpenIcon },
              { name: 'Connectors', description: 'Agents read and draft in tools like Gmail, Slack, and HubSpot', icon: LinkIcon },
              { name: 'Approve Before Acting', description: 'Agents pause and ask before they send, save, or spend anything', icon: HandRaisedIcon },
              { name: 'Scheduled Runs', description: 'Run an agent every morning or every Monday, with results delivered to you', icon: CalendarDaysIcon },
              { name: 'Team Workspaces', description: 'Share agents and knowledge across a team, with roles and permissions', icon: UserGroupIcon },
              { name: 'Spend Limits', description: 'Set monthly AI budgets per user and per plan', icon: CurrencyDollarIcon },
              { name: 'Memory', description: 'Agents remember your preferences across conversations', icon: SparklesIcon },
              { name: 'Quality Checks', description: 'Automatic test prompts that catch worse answers before release', icon: WrenchScrewdriverIcon },
            ].map((tool, index) => (
              <motion.div
                key={tool.name}
                initial={{ opacity: 0, y: 20 }}
                whileInView={{ opacity: 1, y: 0 }}
                transition={{ delay: index * 0.05 }}
                viewport={{ once: true }}
                className="relative bg-white dark:bg-gray-800 p-6 rounded-xl shadow-md hover:shadow-lg transition-shadow"
              >
                <div className="mb-4 inline-flex h-11 w-11 items-center justify-center rounded-xl bg-gradient-to-br from-primary-50 to-accent-50 dark:from-primary-900/40 dark:to-accent-900/30">
                  <tool.icon className="h-6 w-6 text-primary-600 dark:text-primary-400" aria-hidden="true" />
                </div>
                <h3 className="text-base font-semibold text-gray-900 dark:text-white">
                  {tool.name}
                </h3>
                <p className="mt-1 text-sm text-gray-600 dark:text-gray-400">
                  {tool.description}
                </p>
                <div className="absolute top-3 right-3">
                  <span className="inline-flex items-center px-2 py-1 text-xs font-medium text-purple-600 dark:text-purple-400 bg-purple-100 dark:bg-purple-900/50 rounded-full">
                    Planned
                  </span>
                </div>
              </motion.div>
            ))}
          </div>

          <div className="mt-12 text-center">
            <a
              href={`${GITHUB_URL}/issues`}
              target="_blank"
              rel="noopener noreferrer"
              className="inline-flex items-center gap-2 px-6 py-3 bg-white dark:bg-gray-800 rounded-lg shadow-md hover:shadow-lg transition-shadow"
            >
              <CodeBracketIcon className="w-5 h-5 text-primary-600 dark:text-primary-400" />
              <span className="text-sm font-medium text-gray-700 dark:text-gray-300">
                See the roadmap on GitHub and pick an issue to help build
              </span>
              <ArrowTopRightOnSquareIcon className="w-4 h-4 text-gray-400" />
            </a>
          </div>
        </div>
      </div>

      {/* FAQ Section */}
      <div className="py-24">
        <div className="mx-auto max-w-7xl px-6 lg:px-8">
          <div className="mx-auto max-w-2xl text-center">
            <h2 className="text-base font-semibold leading-7 text-primary-600">FAQs</h2>
            <p className="mt-2 text-3xl font-bold tracking-tight text-gray-900 dark:text-white sm:text-4xl">
              Frequently Asked Questions
            </p>
          </div>
          <div className="mx-auto mt-16 max-w-3xl">
            <dl className="space-y-8">
              {faqs.map((faq, index) => (
                <motion.div
                  key={faq.question}
                  initial={{ opacity: 0, x: -20 }}
                  whileInView={{ opacity: 1, x: 0 }}
                  transition={{ delay: index * 0.1 }}
                  viewport={{ once: true }}
                  className="bg-white dark:bg-gray-800 p-6 rounded-xl shadow-md"
                >
                  <dt className="text-lg font-semibold text-gray-900 dark:text-white">
                    {faq.question}
                  </dt>
                  <dd className="mt-2 text-gray-600 dark:text-gray-300">
                    {faq.answer}
                  </dd>
                </motion.div>
              ))}
            </dl>
          </div>
        </div>
      </div>

      {/* Final CTA Section */}
      <div className="relative isolate overflow-hidden bg-gradient-to-br from-primary-600 via-purple-600 to-pink-600 px-6 py-24 sm:px-24 xl:py-32">
        <h2 className="mx-auto max-w-2xl text-center text-3xl font-bold tracking-tight text-white sm:text-4xl">
          Put your first agent to work today
        </h2>
        <p className="mx-auto mt-2 max-w-xl text-center text-lg leading-8 text-white/90">
          Start free on the hosted version, no credit card required, or self-host the open-source code on your own servers.
        </p>
        <div className="mt-10 flex items-center justify-center gap-4">
          <Link
            to={ctaLink}
            className="rounded-xl bg-white px-8 py-4 text-base font-semibold text-primary-600 shadow-lg hover:bg-gray-100 transform hover:-translate-y-0.5 transition-all duration-200"
          >
            {isAuthenticated ? 'Open your agents' : 'Build your first agent'}
          </Link>
          <a
            href={GITHUB_URL}
            target="_blank"
            rel="noopener noreferrer"
            className="rounded-xl bg-white/10 backdrop-blur-md px-8 py-4 text-base font-semibold text-white border border-white/20 hover:bg-white/20 transform hover:-translate-y-0.5 transition-all duration-200"
          >
            View on GitHub
          </a>
        </div>

        {/* Background decoration */}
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
              <stop stopColor="#fff" />
              <stop offset={1} stopColor="#fff" stopOpacity={0} />
            </radialGradient>
          </defs>
        </svg>
      </div>
    </div>
  );
};

export default HomePage;