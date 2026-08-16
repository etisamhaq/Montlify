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
  BoltIcon,
  GlobeAltIcon,
  ShieldCheckIcon,
  CurrencyDollarIcon,
  ClockIcon,
  ArrowTopRightOnSquareIcon,
  Squares2X2Icon,
  CpuChipIcon,
  RocketLaunchIcon,
  WrenchScrewdriverIcon,
  UserGroupIcon,
  MicrophoneIcon,
  PresentationChartBarIcon
} from '@heroicons/react/24/outline';

const categoryColorMap: Record<string, { bg: string; text: string }> = {
  blue: { bg: 'bg-blue-100 dark:bg-blue-900/30', text: 'text-blue-600 dark:text-blue-400' },
  purple: { bg: 'bg-purple-100 dark:bg-purple-900/30', text: 'text-purple-600 dark:text-purple-400' },
  pink: { bg: 'bg-pink-100 dark:bg-pink-900/30', text: 'text-pink-600 dark:text-pink-400' },
  green: { bg: 'bg-green-100 dark:bg-green-900/30', text: 'text-green-600 dark:text-green-400' },
  indigo: { bg: 'bg-indigo-100 dark:bg-indigo-900/30', text: 'text-indigo-600 dark:text-indigo-400' },
  orange: { bg: 'bg-orange-100 dark:bg-orange-900/30', text: 'text-orange-600 dark:text-orange-400' },
};

const HomePage: React.FC = () => {
  usePageTitle(undefined, 'Montlify — The all-in-one AI platform. 30+ AI tools, AI agents, and automation for writing, research, learning, and business. From $12/month.');
  const { isAuthenticated } = useAuthStore();
  const [selectedCategory, setSelectedCategory] = useState('all');
  const ctaLink = isAuthenticated ? '/dashboard' : '/register';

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
      name: 'One Platform, Every AI Tool',
      description: '30+ specialized AI tools for writing, research, learning, marketing, and media — replace a stack of subscriptions with a single workspace.',
      icon: Squares2X2Icon,
    },
    {
      name: 'Build & Chat with AI Agents',
      description: 'Create your own AI agents — give each a persona and pick its tools — then chat while the agent calls the right tools to get work done. Available now.',
      icon: CpuChipIcon,
    },
    {
      name: 'Built for Speed & Automation',
      description: 'Go from prompt to polished, production-ready output in seconds. Streamline busywork and ship more, faster.',
      icon: BoltIcon,
    },
    {
      name: 'Private & Secure by Default',
      description: 'Your data is encrypted, never sold, and never used to train models. Enterprise-grade privacy, built in from day one.',
      icon: ShieldCheckIcon,
    },
  ];

  const stats = [
    { label: 'AI Tools Available', value: '30+', icon: BeakerIcon },
    { label: 'Tools & Agents Coming', value: '100+', icon: RocketLaunchIcon },
    { label: 'Languages Supported', value: '20+', icon: GlobeAltIcon },
  ];

  const faqs = [
    {
      question: 'What is Montlify?',
      answer: 'Montlify is an all-in-one AI platform that brings 30+ AI tools, AI agents, and automation together in a single workspace — covering writing, content creation, research, learning, and business. Instead of paying for a dozen separate apps, you get everything in one place.'
    },
    {
      question: 'How is Montlify different from other AI tools?',
      answer: 'Most AI products do one thing. Montlify is a platform: 30+ specialized tools plus AI agents you build yourself that call those tools to handle multi-step work — with 100+ tools and agentic workflows on the way. One subscription replaces your entire AI stack.'
    },
    {
      question: 'What are AI Agents and can I build my own?',
      answer: 'Yes — AI Agents are available now. Create your own agent by giving it a persona and choosing which tools it can use, then chat with it: it calls the right tools for your request (or just answers) and streams the result. Automated agentic workflows are coming soon.'
    },
    {
      question: 'How much does it cost?',
      answer: 'Start free, no credit card required. Pro is just $12/month for access to all 30+ tools with up to 2,000 uses per month — a fraction of the cost of the tools it replaces. Cancel anytime.'
    },
    {
      question: 'Do I need technical knowledge?',
      answer: 'Not at all. Every tool is designed to be intuitive — describe what you need and Montlify handles the rest. No prompts to master, no setup required.'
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
        description="Montlify is the all-in-one AI platform — 30+ AI tools, AI agents, and automation for writing, content, research, learning, and business. Start free, go Pro for $12/month."
        canonical="/"
        keywords="all-in-one AI platform, AI agents, AI tools, AI agent builder, AI automation, AI writing tools, AI paraphrase tool, grammar checker, text summarizer, essay writer, research assistant, productivity tools"
        jsonLd={{
          '@context': 'https://schema.org',
          '@type': 'WebApplication',
          name: 'Montlify',
          url: 'https://montlify.com',
          applicationCategory: 'BusinessApplication',
          operatingSystem: 'Web',
          description: 'The all-in-one AI platform — 30+ AI tools, AI agents, and automation for writing, content creation, research, learning, and business.',
          offers: {
            '@type': 'AggregateOffer',
            lowPrice: '0',
            highPrice: '5.00',
            priceCurrency: 'USD',
            offerCount: '38',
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
                The all-in-one AI platform · 30+ tools, agents &amp; automation
              </span>
            </motion.div>

            <h1 className="text-5xl md:text-6xl lg:text-7xl font-bold tracking-tight text-gray-900 dark:text-white">
              Every AI tool your
              <br />
              work needs,{' '}
              <span className="bg-gradient-to-r from-primary-600 to-purple-600 bg-clip-text text-transparent">
                in one platform
              </span>
            </h1>

            <p className="mx-auto mt-6 max-w-3xl text-xl text-gray-600 dark:text-gray-300">
              Montlify unifies 30+ AI tools, AI agents, and automation into a single workspace —
              so you can write, research, learn, create, and run your business without juggling a
              dozen apps. One login. One subscription. From just $12/month.
            </p>

            <div className="mt-10 flex flex-col sm:flex-row items-center justify-center gap-4">
              <Link
                to={ctaLink}
                className="group relative px-8 py-4 bg-gradient-to-r from-primary-600 to-purple-600 text-white font-semibold rounded-xl shadow-lg hover:shadow-xl transform hover:-translate-y-0.5 transition-all duration-200"
              >
                <span className="flex items-center gap-2">
                  {isAuthenticated ? 'Go to Dashboard' : 'Start Free Trial'}
                  <ArrowRightIcon className="w-5 h-5 group-hover:translate-x-1 transition-transform" />
                </span>
              </Link>
              <Link
                to="/tools"
                className="px-8 py-4 bg-white dark:bg-gray-800 text-gray-900 dark:text-white font-semibold rounded-xl shadow-md hover:shadow-lg border border-gray-200 dark:border-gray-700 transform hover:-translate-y-0.5 transition-all duration-200"
              >
                Explore All Tools
              </Link>
              <a
                href="#product-demo"
                className="px-8 py-4 bg-transparent text-primary-700 dark:text-primary-300 font-semibold rounded-xl border border-primary-200 dark:border-primary-800 hover:bg-primary-50 dark:hover:bg-primary-900/20 transition-all duration-200"
              >
                Watch 60-sec Demo
              </a>
            </div>

            {/* Trust badges */}
            <div className="mt-12 flex flex-wrap items-center justify-center gap-8 text-sm text-gray-600 dark:text-gray-400">
              <div className="flex items-center gap-2">
                <CheckIcon className="w-5 h-5 text-green-500" />
                <span>No Credit Card Required</span>
              </div>
              <div className="flex items-center gap-2">
                <CheckIcon className="w-5 h-5 text-green-500" />
                <span>Cancel Anytime</span>
              </div>
              <div className="flex items-center gap-2">
                <CheckIcon className="w-5 h-5 text-green-500" />
                <span>Up to 2,000 Uses/Month</span>
              </div>
            </div>
          </motion.div>
        </div>
      </div>

      <PromoVideoSection ctaLink={ctaLink} />

      {/* Tool Categories Section */}
      <div className="py-24 bg-gray-50 dark:bg-gray-900">
        <div className="mx-auto max-w-7xl px-6 lg:px-8">
          <div className="text-center">
            <h2 className="text-base font-semibold leading-7 text-primary-600">One Workspace, Every Use Case</h2>
            <p className="mt-2 text-3xl font-bold tracking-tight text-gray-900 dark:text-white sm:text-4xl">
              30+ AI Tools, Organized for How You Work
            </p>
            <p className="mt-6 text-lg leading-8 text-gray-600 dark:text-gray-300">
              From content and SEO to education, media, and productivity — find the right AI for any task in seconds.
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
                🚀 Growing toward 100+ AI tools &amp; agents — new releases every week.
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
              Built to Be Your Entire AI Workspace
            </p>
            <p className="mt-4 text-lg text-gray-600 dark:text-gray-300">
              Not just another AI tool — a complete platform that scales from a single task to your whole workflow.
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
              <span className="text-xs font-semibold text-purple-700 dark:text-purple-300">COMING SOON</span>
            </motion.div>
            <h2 className="text-3xl font-bold tracking-tight text-gray-900 dark:text-white sm:text-4xl">
              Agentic Workflows, 100+ Tools &amp; More
            </h2>
            <p className="mt-4 text-lg text-gray-600 dark:text-gray-300">
              We're building Montlify into the most complete AI platform available — moving from a
              toolkit to a true automation hub. Here's what's on the roadmap:
            </p>
          </div>

          <div className="mx-auto mt-12 grid max-w-2xl grid-cols-1 gap-6 sm:grid-cols-2 lg:mx-0 lg:max-w-none lg:grid-cols-4">
            {[
              { name: 'Agentic Workflows', description: 'Chain your agents and tools into automated, multi-step pipelines', icon: CpuChipIcon },
              { name: 'Scheduled Automation', description: 'Run agents and workflows on a schedule or trigger — hands-free', icon: BoltIcon },
              { name: 'Agent Marketplace', description: 'Discover and share community-built agents', icon: WrenchScrewdriverIcon },
              { name: '100+ AI Tools', description: 'A rapidly expanding library across every category', icon: Squares2X2Icon },
              { name: 'Team Workspaces', description: 'Collaborate and manage AI across your whole team', icon: UserGroupIcon },
              { name: 'Voice & Audio AI', description: 'Transcribe, summarize, and generate from audio', icon: MicrophoneIcon },
              { name: 'Presentation Builder', description: 'Turn ideas into polished slides with AI', icon: PresentationChartBarIcon },
              { name: 'Advanced Analytics', description: 'Deeper insight into your AI usage and output', icon: ChartBarIcon },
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
                    Soon
                  </span>
                </div>
              </motion.div>
            ))}
          </div>

          <div className="mt-12 text-center">
            <div className="inline-flex items-center gap-2 px-6 py-3 bg-white dark:bg-gray-800 rounded-lg shadow-md">
              <BoltIcon className="w-5 h-5 text-primary-600 dark:text-primary-400" />
              <p className="text-sm font-medium text-gray-700 dark:text-gray-300">
                Go Pro now and get every new tool, agent &amp; feature the moment it ships.
              </p>
            </div>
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
          Your entire AI workspace, ready in seconds
        </h2>
        <p className="mx-auto mt-2 max-w-xl text-center text-lg leading-8 text-white/90">
          Join thousands using Montlify to write, research, automate, and create — all from one platform. Start free, no credit card required.
        </p>
        <div className="mt-10 flex items-center justify-center gap-4">
          <Link
            to={ctaLink}
            className="rounded-xl bg-white px-8 py-4 text-base font-semibold text-primary-600 shadow-lg hover:bg-gray-100 transform hover:-translate-y-0.5 transition-all duration-200"
          >
            {isAuthenticated ? 'Go to Dashboard' : 'Start Your Free Trial'}
          </Link>
          <Link
            to="/pricing"
            className="rounded-xl bg-white/10 backdrop-blur-md px-8 py-4 text-base font-semibold text-white border border-white/20 hover:bg-white/20 transform hover:-translate-y-0.5 transition-all duration-200"
          >
            View Pricing
          </Link>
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