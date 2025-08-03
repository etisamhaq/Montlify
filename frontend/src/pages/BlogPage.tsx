import React from 'react';
import { motion } from 'framer-motion';
import { CalendarIcon, UserIcon, ClockIcon } from '@heroicons/react/24/outline';

const BlogPage: React.FC = () => {
  const blogPosts = [
    {
      id: 1,
      title: '10 AI Writing Tips to Boost Your Productivity',
      excerpt: 'Discover how to leverage AI tools effectively to write better content in less time. From prompt engineering to editing workflows.',
      author: 'Sarah Johnson',
      date: '2024-03-15',
      readTime: '5 min read',
      category: 'Productivity',
      image: 'https://images.unsplash.com/photo-1499750310107-5fef28a66643?w=800'
    },
    {
      id: 2,
      title: 'The Future of Content Creation with AI',
      excerpt: 'Explore how artificial intelligence is reshaping the content creation landscape and what it means for writers and creators.',
      author: 'Michael Chen',
      date: '2024-03-12',
      readTime: '8 min read',
      category: 'AI Technology',
      image: 'https://images.unsplash.com/photo-1488590528505-98d2b5aba04b?w=800'
    },
    {
      id: 3,
      title: 'From Student to Published Author: A Montlify Success Story',
      excerpt: 'How one student used our AI tools to overcome writer\'s block and publish their first novel in just 6 months.',
      author: 'Emily Rodriguez',
      date: '2024-03-10',
      readTime: '6 min read',
      category: 'Success Stories',
      image: 'https://images.unsplash.com/photo-1471107340929-a87cd0f5b5f3?w=800'
    },
    {
      id: 4,
      title: 'SEO Writing in 2024: Best Practices',
      excerpt: 'Learn the latest SEO writing techniques and how to use AI to optimize your content for search engines.',
      author: 'David Kim',
      date: '2024-03-08',
      readTime: '7 min read',
      category: 'SEO',
      image: 'https://images.unsplash.com/photo-1460925895917-afdab827c52f?w=800'
    },
    {
      id: 5,
      title: 'Academic Writing Made Easy with AI',
      excerpt: 'Tips and tricks for using AI tools to improve your academic writing while maintaining integrity and originality.',
      author: 'Sarah Johnson',
      date: '2024-03-05',
      readTime: '10 min read',
      category: 'Education',
      image: 'https://images.unsplash.com/photo-1456513080510-7bf3a84b82f8?w=800'
    },
    {
      id: 6,
      title: 'Building Your Content Strategy with Montlify',
      excerpt: 'A comprehensive guide to developing a content strategy that leverages AI tools for maximum impact.',
      author: 'Emily Rodriguez',
      date: '2024-03-01',
      readTime: '12 min read',
      category: 'Strategy',
      image: 'https://images.unsplash.com/photo-1552664730-d307ca884978?w=800'
    }
  ];

  const categories = ['All', 'Productivity', 'AI Technology', 'Success Stories', 'SEO', 'Education', 'Strategy'];

  return (
    <div className="bg-white dark:bg-gray-900">
      <div className="mx-auto max-w-7xl px-6 lg:px-8 py-16 sm:py-24">
        {/* Header */}
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.5 }}
          className="mx-auto max-w-2xl text-center"
        >
          <h1 className="text-3xl font-bold tracking-tight text-gray-900 dark:text-white sm:text-4xl">
            Montlify Blog
          </h1>
          <p className="mt-2 text-lg leading-8 text-gray-600 dark:text-gray-300">
            Insights, tips, and stories from the world of AI-powered content creation
          </p>
        </motion.div>

        {/* Category Filter */}
        <motion.div
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          transition={{ delay: 0.2 }}
          className="mt-12 flex flex-wrap justify-center gap-2"
        >
          {categories.map((category) => (
            <button
              key={category}
              className={`px-4 py-2 rounded-full text-sm font-medium transition-colors ${
                category === 'All'
                  ? 'bg-primary-600 text-white'
                  : 'bg-gray-100 text-gray-700 hover:bg-gray-200 dark:bg-gray-800 dark:text-gray-300 dark:hover:bg-gray-700'
              }`}
            >
              {category}
            </button>
          ))}
        </motion.div>

        {/* Blog Grid */}
        <div className="mx-auto mt-16 grid max-w-2xl grid-cols-1 gap-x-8 gap-y-12 lg:mx-0 lg:max-w-none lg:grid-cols-3">
          {blogPosts.map((post, index) => (
            <motion.article
              key={post.id}
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: 0.3 + index * 0.1 }}
              className="flex flex-col"
            >
              <div className="relative w-full">
                <img
                  src={post.image}
                  alt={post.title}
                  className="aspect-[16/9] w-full rounded-2xl bg-gray-100 object-cover sm:aspect-[2/1] lg:aspect-[3/2]"
                />
                <div className="absolute inset-0 rounded-2xl ring-1 ring-inset ring-gray-900/10" />
              </div>
              <div className="max-w-xl">
                <div className="mt-8 flex items-center gap-x-4 text-xs">
                  <span className="text-gray-500 dark:text-gray-400">
                    {post.category}
                  </span>
                  <span className="text-gray-500 dark:text-gray-400">
                    {post.readTime}
                  </span>
                </div>
                <div className="group relative">
                  <h3 className="mt-3 text-lg font-semibold leading-6 text-gray-900 dark:text-white group-hover:text-primary-600">
                    <a href="#">
                      <span className="absolute inset-0" />
                      {post.title}
                    </a>
                  </h3>
                  <p className="mt-5 line-clamp-3 text-sm leading-6 text-gray-600 dark:text-gray-300">
                    {post.excerpt}
                  </p>
                </div>
                <div className="relative mt-8 flex items-center gap-x-4">
                  <div className="text-sm leading-6">
                    <p className="font-semibold text-gray-900 dark:text-white">
                      <span className="absolute inset-0" />
                      {post.author}
                    </p>
                    <p className="text-gray-600 dark:text-gray-400">{post.date}</p>
                  </div>
                </div>
              </div>
            </motion.article>
          ))}
        </div>

        {/* Newsletter Section */}
        <motion.div
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          transition={{ delay: 0.8 }}
          className="mx-auto mt-32 max-w-2xl"
        >
          <div className="rounded-2xl bg-primary-600 px-6 py-10 sm:px-10 sm:py-16 lg:px-12">
            <div className="mx-auto max-w-2xl text-center">
              <h2 className="text-3xl font-bold tracking-tight text-white sm:text-4xl">
                Stay Updated
              </h2>
              <p className="mx-auto mt-4 max-w-xl text-lg leading-8 text-primary-100">
                Get the latest AI writing tips and Montlify updates delivered to your inbox.
              </p>
              <form className="mx-auto mt-10 flex max-w-md gap-x-4">
                <label htmlFor="email-address" className="sr-only">
                  Email address
                </label>
                <input
                  id="email-address"
                  name="email"
                  type="email"
                  autoComplete="email"
                  required
                  className="min-w-0 flex-auto rounded-md border-0 bg-white/10 px-3.5 py-2 text-white shadow-sm ring-1 ring-inset ring-white/10 placeholder:text-white/75 focus:ring-2 focus:ring-inset focus:ring-white sm:text-sm sm:leading-6"
                  placeholder="Enter your email"
                />
                <button
                  type="submit"
                  className="flex-none rounded-md bg-white px-3.5 py-2.5 text-sm font-semibold text-primary-600 shadow-sm hover:bg-primary-50 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-white"
                >
                  Subscribe
                </button>
              </form>
            </div>
          </div>
        </motion.div>
      </div>
    </div>
  );
};

export default BlogPage;