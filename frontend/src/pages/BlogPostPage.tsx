import React from 'react';
import { useParams, Link } from 'react-router-dom';
import { motion } from 'framer-motion';
import { ArrowLeftIcon, CalendarIcon, ClockIcon, UserIcon } from '@heroicons/react/24/outline';

// Blog data with full content
export const blogPostsData = [
  {
    id: 1,
    slug: 'transform-your-writing-with-montlify-ai-tools',
    title: "Transform Your Writing with Montlify's AI-Powered Tools",
    excerpt: "Discover how Montlify's suite of 33+ AI tools can revolutionize your content creation workflow.",
    author: 'Montlify Team',
    date: '2026-02-15',
    readTime: '6 min read',
    category: 'Features',
    image: 'https://images.unsplash.com/photo-1516321318423-f06f85e504b3?w=1200',
    content: `
## Introduction

In today's fast-paced digital world, content creation has become more demanding than ever. Whether you're a blogger, marketer, student, or business professional, the pressure to produce high-quality content consistently can be overwhelming. That's where Montlify comes in – your all-in-one AI-powered writing companion.

## The Power of 33+ AI Tools at Your Fingertips

Montlify isn't just another writing tool; it's a comprehensive platform that brings together over 33 specialized AI tools designed to cover every aspect of content creation. Here's what makes our platform stand out:

### 1. Article Writer
Our flagship tool that helps you generate well-structured, engaging articles on any topic. Simply provide a title or topic, and watch as our AI creates compelling content that maintains your unique voice and style.

**Key Features:**
- Customizable tone and style
- SEO-optimized content generation
- Multiple language support
- Built-in plagiarism avoidance

### 2. Research Assistant
Stop spending hours gathering information. Our Research Assistant tool compiles relevant data, statistics, and insights from trusted sources, giving you a solid foundation for your content.

**How it helps:**
- Saves 70% of research time
- Provides credible source suggestions
- Summarizes complex topics
- Generates citation-ready references

### 3. Grammar Checker
Beyond basic spell-checking, our Grammar Checker analyzes your writing for:
- Grammatical errors
- Style inconsistencies
- Readability improvements
- Tone adjustments

## Real Results from Real Users

Since launching Montlify, we've seen incredible results from our users:

- **89% reduction** in content creation time
- **3x increase** in content output
- **95% user satisfaction** rate
- **50,000+ articles** generated monthly

## Getting Started is Easy

1. **Sign up** for a free account
2. **Choose your tool** from our comprehensive library
3. **Input your requirements** and let AI do the heavy lifting
4. **Review and refine** the generated content
5. **Publish** with confidence

## Affordable Pricing for Everyone

We believe powerful AI tools should be accessible to everyone. That's why we offer:

- **Free Tier**: 50 tool uses per month
- **Pro Plan**: 2,000 uses per month for just $5/month
- **Team Plans**: Custom pricing for businesses

## Conclusion

The future of content creation is here, and it's powered by AI. With Montlify, you're not just getting a tool – you're getting a partner that understands your content needs and helps you achieve more in less time.

Ready to transform your writing? [Get started with Montlify today](/register) and experience the difference AI can make.
    `
  },
  {
    id: 2,
    slug: 'introducing-video-chat-ai-research-companion',
    title: 'Introducing Video Chat AI: Your Personal Research Companion',
    excerpt: "Say goodbye to hours of manual video analysis! Montlify's Video Chat AI uses advanced speech recognition.",
    author: 'Montlify Team',
    date: '2026-02-10',
    readTime: '5 min read',
    category: 'New Feature',
    image: 'https://images.unsplash.com/photo-1611162617474-5b21e879e113?w=1200',
    content: `
## The Challenge of Video Content

Video content has exploded in popularity. YouTube alone hosts over 800 million videos, with countless hours of educational content, tutorials, lectures, and interviews. But here's the problem: extracting specific information from videos is painfully time-consuming.

Think about it – to find a specific piece of information in a 2-hour lecture, you might need to:
- Watch the entire video
- Take manual notes
- Rewind multiple times
- Still miss important details

**There had to be a better way. And now there is.**

## Introducing Video Chat AI

Video Chat AI is Montlify's revolutionary tool that lets you have natural conversations with any YouTube video. It's like having a personal assistant who has watched and memorized every second of the video for you.

### How It Works

1. **Paste the YouTube URL** – Simply copy and paste any YouTube video link
2. **AI Transcription** – Our advanced Groq Whisper API transcribes the entire video with remarkable accuracy
3. **Ask Questions** – Chat naturally with the AI about the video content
4. **Get Instant Answers** – Receive accurate, contextual responses in seconds

### Powered by Advanced Technology

Video Chat AI leverages cutting-edge technology:

- **Groq Whisper API**: Industry-leading speech recognition with 98%+ accuracy
- **Llama 3.3 70B**: One of the most powerful language models for understanding context
- **Real-time Processing**: Get answers in seconds, not minutes

## Use Cases That Transform Workflows

### For Students
- Extract key points from lecture recordings
- Create study guides from educational videos
- Find specific timestamps for citations
- Understand complex topics through Q&A

### For Researchers
- Analyze interview content efficiently
- Cross-reference information across multiple videos
- Generate summaries of research presentations
- Extract quotes with accurate timestamps

### For Content Creators
- Research competitor content quickly
- Find inspiration from existing videos
- Fact-check information in videos
- Create content briefs from video sources

### For Professionals
- Summarize webinars and training videos
- Extract action items from recorded meetings
- Review conference presentations efficiently
- Learn from industry expert videos

## Real-World Example

Let's say you're a marketing student researching a 45-minute interview with a successful entrepreneur. Without Video Chat AI:

- ⏰ Watch entire video: 45 minutes
- 📝 Take notes: Additional 30 minutes
- 🔄 Review and organize: 20 minutes
- **Total time: ~95 minutes**

With Video Chat AI:

- 🔗 Paste URL: 5 seconds
- ⏳ Wait for transcription: 2-3 minutes
- 💬 Ask specific questions: 5-10 minutes
- **Total time: ~15 minutes**

**That's an 84% reduction in time spent!**

## Privacy and Security

We take your privacy seriously:
- Videos are processed securely
- Transcriptions are not stored permanently
- No data is shared with third parties
- Compliant with data protection regulations

## Getting Started

Video Chat AI is available to all Montlify users:

1. Log in to your Montlify account
2. Navigate to Tools > Video Chat AI
3. Paste any YouTube URL
4. Start asking questions!

## What's Next?

We're constantly improving Video Chat AI. Coming soon:
- Support for uploaded video files
- Multi-video comparison
- Automatic summary generation
- Export to various formats

## Conclusion

Video Chat AI represents a paradigm shift in how we interact with video content. No more passive watching – now you can actively engage with videos, extracting exactly the information you need in a fraction of the time.

[Try Video Chat AI today](/tools/video-chat) and experience the future of video research.
    `
  },
  {
    id: 3,
    slug: 'why-montlify-all-in-one-platform-content-creators',
    title: 'Why Montlify is the All-in-One Platform for Content Creators',
    excerpt: 'Stop juggling multiple tools and subscriptions. Montlify brings everything you need under one roof.',
    author: 'Montlify Team',
    date: '2026-02-05',
    readTime: '7 min read',
    category: 'Platform',
    image: 'https://images.unsplash.com/photo-1552664730-d307ca884978?w=1200',
    content: `
## The Tool Overload Problem

If you're a content creator, you know the struggle. Your browser probably has tabs open for:
- A grammar checker
- An AI writing assistant
- A plagiarism detector
- An image editor
- A video downloader
- Research tools
- And countless others...

Each tool comes with:
- Separate subscriptions ($10-50/month each)
- Different interfaces to learn
- Multiple logins to remember
- Scattered workflows

**The result? You spend more time managing tools than creating content.**

## The Montlify Solution

We built Montlify with one mission: **bring every content creation tool you need into a single, affordable platform.**

### 33+ Tools, One Platform

Here's what you get with Montlify:

#### Writing Tools
- **Article Writer** - Generate complete articles
- **Blog Post Generator** - Create engaging blog content
- **Email Writer** - Craft professional emails
- **Social Media Post Creator** - Platform-optimized posts
- **Product Description Writer** - Compelling e-commerce copy
- **Story Generator** - Creative fiction and narratives

#### Research & Analysis
- **Research Assistant** - Comprehensive topic research
- **Video Chat AI** - Interact with YouTube videos
- **Text Summarizer** - Condense long content
- **Paraphraser** - Rewrite content uniquely

#### Academic Tools
- **Essay Writer** - Academic essay assistance
- **Citation Generator** - Proper reference formatting
- **Thesis Statement Generator** - Strong academic arguments
- **Study Guide Creator** - Learning material compilation

#### SEO & Marketing
- **SEO Content Optimizer** - Search-optimized writing
- **Meta Description Generator** - Click-worthy snippets
- **Keyword Analyzer** - Strategic keyword insights
- **Ad Copy Writer** - Converting advertisement text

#### Utility Tools
- **Grammar Checker** - Error-free writing
- **Plagiarism Checker** - Originality verification
- **Image Comparison** - Visual content analysis
- **YouTube Downloader** - Video content access
- **Text to Speech** - Audio content creation
- **Translator** - Multi-language support

### Why Choose an All-in-One Platform?

#### 1. Massive Cost Savings

Let's do the math on individual tool subscriptions:

| Tool Type | Typical Cost |
|-----------|--------------|
| AI Writing Assistant | $20-40/month |
| Grammar Checker | $12-30/month |
| Plagiarism Checker | $10-20/month |
| SEO Tools | $29-99/month |
| Video Tools | $10-20/month |
| **Total** | **$81-209/month** |

**Montlify Pro: Just $5/month for ALL of these and more.**

That's up to **97% savings** compared to individual subscriptions!

#### 2. Unified Workflow

Everything in one place means:
- Single login
- Consistent interface
- Seamless tool switching
- Integrated outputs
- Centralized history

#### 3. Time Efficiency

- No context switching between apps
- Copy-paste outputs between tools instantly
- Access everything from one dashboard
- Mobile-friendly for on-the-go creation

## Who Benefits from Montlify?

### Students
- Write better essays with AI assistance
- Research topics efficiently
- Check for plagiarism before submission
- Generate citations automatically
- Create study materials

### Bloggers & Content Creators
- Generate content ideas
- Write drafts faster
- Optimize for SEO
- Create social media versions
- Download reference videos

### Business Professionals
- Craft professional emails
- Create marketing copy
- Generate reports
- Prepare presentations
- Communicate across languages

### Small Businesses
- Write product descriptions
- Create ad copy
- Manage social media
- Generate blog content
- Handle customer communications

## The Montlify Difference

### Quality AI Models

We don't cut corners on AI. Montlify is powered by:
- **Groq Llama 3.3 70B** - State-of-the-art language understanding
- **Groq Whisper** - Industry-leading speech recognition
- **Custom fine-tuned models** - Specialized for each tool type

### User-Centric Design

Every tool is designed with you in mind:
- Clean, intuitive interfaces
- Clear instructions
- Helpful examples
- Quick results
- Easy exports

### Continuous Improvement

We're constantly:
- Adding new tools (monthly updates)
- Improving existing features
- Listening to user feedback
- Staying current with AI advancements

## Pricing That Makes Sense

### Free Tier
- 50 tool uses per month
- Access to all free tools
- Basic features
- Perfect for trying out

### Pro Plan - $5/month
- **2,000** tool uses per month
- Priority processing
- Advanced features
- Email support
- Full access to all current and future tools

### Why So Affordable?

We believe AI tools should be accessible to everyone, not just those with big budgets. Our efficient infrastructure and focused approach allow us to offer premium features at a fraction of competitors' prices.

## Getting Started

Ready to simplify your content creation workflow?

1. **[Sign up for free](/register)** - No credit card required
2. **Explore the tools** - Try any of our 33+ tools
3. **Upgrade when ready** - Go Pro for unlimited access

## Conclusion

The days of juggling multiple tools and subscriptions are over. Montlify brings together everything you need for content creation in one powerful, affordable platform.

Whether you're a student working on essays, a blogger building your audience, or a business professional managing communications, Montlify has the tools you need to succeed.

**Join thousands of content creators who have already made the switch.**

[Start your Montlify journey today →](/register)
    `
  }
];

const BlogPostPage: React.FC = () => {
  const { slug } = useParams<{ slug: string }>();
  const post = blogPostsData.find(p => p.slug === slug);

  if (!post) {
    return (
      <div className="bg-white dark:bg-gray-900 min-h-screen">
        <div className="mx-auto max-w-3xl px-6 py-16">
          <h1 className="text-2xl font-bold text-gray-900 dark:text-white">Blog post not found</h1>
          <Link to="/blog" className="mt-4 inline-flex items-center text-primary-600 hover:text-primary-500">
            <ArrowLeftIcon className="h-4 w-4 mr-2" />
            Back to Blog
          </Link>
        </div>
      </div>
    );
  }

  // Simple markdown-like rendering
  const renderContent = (content: string) => {
    const lines = content.trim().split('\n');
    const elements: React.ReactElement[] = [];
    let inList = false;
    let listItems: string[] = [];
    let inTable = false;
    let tableRows: string[][] = [];

    const flushList = () => {
      if (listItems.length > 0) {
        elements.push(
          <ul key={`list-${elements.length}`} className="list-disc list-inside space-y-2 my-4 text-gray-600 dark:text-gray-300">
            {listItems.map((item, i) => (
              <li key={i}>{item}</li>
            ))}
          </ul>
        );
        listItems = [];
        inList = false;
      }
    };

    const flushTable = () => {
      if (tableRows.length > 0) {
        const [header, ...body] = tableRows;
        elements.push(
          <div key={`table-${elements.length}`} className="overflow-x-auto my-6">
            <table className="min-w-full divide-y divide-gray-200 dark:divide-gray-700">
              <thead className="bg-gray-50 dark:bg-gray-800">
                <tr>
                  {header.map((cell, i) => (
                    <th key={i} className="px-4 py-2 text-left text-sm font-semibold text-gray-900 dark:text-white">
                      {cell}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody className="divide-y divide-gray-200 dark:divide-gray-700">
                {body.filter(row => !row[0].startsWith('--')).map((row, i) => (
                  <tr key={i}>
                    {row.map((cell, j) => (
                      <td key={j} className="px-4 py-2 text-sm text-gray-600 dark:text-gray-300">
                        {cell}
                      </td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        );
        tableRows = [];
        inTable = false;
      }
    };

    lines.forEach((line, index) => {
      const trimmedLine = line.trim();

      // Table detection
      if (trimmedLine.startsWith('|') && trimmedLine.endsWith('|')) {
        flushList();
        inTable = true;
        const cells = trimmedLine.slice(1, -1).split('|').map(c => c.trim());
        tableRows.push(cells);
        return;
      } else if (inTable) {
        flushTable();
      }

      // Headers
      if (trimmedLine.startsWith('## ')) {
        flushList();
        elements.push(
          <h2 key={index} className="text-2xl font-bold text-gray-900 dark:text-white mt-8 mb-4">
            {trimmedLine.slice(3)}
          </h2>
        );
      } else if (trimmedLine.startsWith('### ')) {
        flushList();
        elements.push(
          <h3 key={index} className="text-xl font-semibold text-gray-900 dark:text-white mt-6 mb-3">
            {trimmedLine.slice(4)}
          </h3>
        );
      } else if (trimmedLine.startsWith('#### ')) {
        flushList();
        elements.push(
          <h4 key={index} className="text-lg font-semibold text-gray-900 dark:text-white mt-4 mb-2">
            {trimmedLine.slice(5)}
          </h4>
        );
      }
      // List items
      else if (trimmedLine.startsWith('- ')) {
        inList = true;
        // Handle bold text in list items
        let text = trimmedLine.slice(2);
        text = text.replace(/\*\*([^*]+)\*\*/g, '<strong>$1</strong>');
        listItems.push(text);
      }
      // Bold paragraphs
      else if (trimmedLine.startsWith('**') && trimmedLine.endsWith('**')) {
        flushList();
        elements.push(
          <p key={index} className="font-bold text-gray-900 dark:text-white my-4">
            {trimmedLine.slice(2, -2)}
          </p>
        );
      }
      // Regular paragraphs
      else if (trimmedLine.length > 0) {
        flushList();
        // Handle inline formatting
        let text = trimmedLine;
        // Convert markdown links to JSX - simplified version
        if (text.includes('[') && text.includes('](/')) {
          const linkMatch = text.match(/\[([^\]]+)\]\(([^)]+)\)/);
          if (linkMatch) {
            const [fullMatch, linkText, linkUrl] = linkMatch;
            const parts = text.split(fullMatch);
            elements.push(
              <p key={index} className="text-gray-600 dark:text-gray-300 my-4 leading-relaxed">
                {parts[0]}
                <Link to={linkUrl} className="text-primary-600 hover:text-primary-500 font-medium">
                  {linkText}
                </Link>
                {parts[1]}
              </p>
            );
            return;
          }
        }
        // Handle bold text
        text = text.replace(/\*\*([^*]+)\*\*/g, '###BOLD###$1###/BOLD###');
        if (text.includes('###BOLD###')) {
          const parts = text.split(/###\/?BOLD###/);
          elements.push(
            <p key={index} className="text-gray-600 dark:text-gray-300 my-4 leading-relaxed">
              {parts.map((part, i) =>
                i % 2 === 1 ? <strong key={i} className="text-gray-900 dark:text-white">{part}</strong> : part
              )}
            </p>
          );
        } else {
          elements.push(
            <p key={index} className="text-gray-600 dark:text-gray-300 my-4 leading-relaxed">
              {text}
            </p>
          );
        }
      }
    });

    flushList();
    flushTable();

    return elements;
  };

  return (
    <div className="bg-white dark:bg-gray-900 min-h-screen">
      <article className="mx-auto max-w-3xl px-6 py-16">
        {/* Back link */}
        <motion.div
          initial={{ opacity: 0, x: -20 }}
          animate={{ opacity: 1, x: 0 }}
          transition={{ duration: 0.3 }}
        >
          <Link
            to="/blog"
            className="inline-flex items-center text-primary-600 hover:text-primary-500 mb-8"
          >
            <ArrowLeftIcon className="h-4 w-4 mr-2" />
            Back to Blog
          </Link>
        </motion.div>

        {/* Header */}
        <motion.header
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.5 }}
        >
          <span className="inline-flex items-center rounded-full bg-primary-100 dark:bg-primary-900 px-3 py-1 text-sm font-medium text-primary-700 dark:text-primary-300">
            {post.category}
          </span>

          <h1 className="mt-4 text-3xl font-bold tracking-tight text-gray-900 dark:text-white sm:text-4xl">
            {post.title}
          </h1>

          <div className="mt-6 flex flex-wrap items-center gap-x-6 gap-y-2 text-sm text-gray-500 dark:text-gray-400">
            <div className="flex items-center">
              <UserIcon className="h-5 w-5 mr-2" />
              {post.author}
            </div>
            <div className="flex items-center">
              <CalendarIcon className="h-5 w-5 mr-2" />
              {post.date}
            </div>
            <div className="flex items-center">
              <ClockIcon className="h-5 w-5 mr-2" />
              {post.readTime}
            </div>
          </div>
        </motion.header>

        {/* Featured Image */}
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.5, delay: 0.2 }}
          className="mt-8"
        >
          <img
            src={post.image}
            alt={post.title}
            className="w-full rounded-2xl object-cover aspect-[16/9]"
          />
        </motion.div>

        {/* Content */}
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.5, delay: 0.4 }}
          className="mt-10 prose prose-lg dark:prose-invert max-w-none"
        >
          {renderContent(post.content)}
        </motion.div>

        {/* Share & CTA */}
        <motion.div
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          transition={{ duration: 0.5, delay: 0.6 }}
          className="mt-16 border-t border-gray-200 dark:border-gray-700 pt-8"
        >
          <div className="rounded-2xl bg-primary-50 dark:bg-primary-900/20 p-8 text-center">
            <h3 className="text-xl font-semibold text-gray-900 dark:text-white">
              Ready to try Montlify?
            </h3>
            <p className="mt-2 text-gray-600 dark:text-gray-300">
              Start creating amazing content with our AI-powered tools today.
            </p>
            <Link
              to="/register"
              className="mt-4 inline-flex items-center rounded-md bg-primary-600 px-4 py-2 text-sm font-semibold text-white shadow-sm hover:bg-primary-500"
            >
              Get Started Free
            </Link>
          </div>
        </motion.div>
      </article>
    </div>
  );
};

export default BlogPostPage;
