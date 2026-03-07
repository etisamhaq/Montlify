import React, { useState } from 'react';
import { toast } from 'react-hot-toast';
import { apiClient } from '../../services/api';
import {
  ClipboardDocumentIcon,
  ArrowPathIcon,
  DocumentTextIcon,
  HashtagIcon,
  ShareIcon,
} from '@heroicons/react/24/outline';

interface BlogPostGeneratorProps {
  tool: any;
  isProcessing: boolean;
  setIsProcessing: (value: boolean) => void;
}

const tones = [
  { value: 'informative', label: '📚 Informative' },
  { value: 'conversational', label: '💬 Conversational' },
  { value: 'professional', label: '💼 Professional' },
  { value: 'witty', label: '😄 Witty' },
  { value: 'inspirational', label: '✨ Inspirational' },
  { value: 'technical', label: '⚙️ Technical' },
];

const lengths = [
  { value: 'short', label: 'Short (800-1K words)' },
  { value: 'medium', label: 'Medium (1.2-1.8K words)' },
  { value: 'long', label: 'Long (2-3K words)' },
];

interface BlogResult {
  title: string;
  meta_description: string;
  slug_suggestion: string;
  sections: { heading: string; content: string }[];
  tags: string[];
  social_snippet: string;
  estimated_read_time: string;
  word_count: number;
}

const BlogPostGenerator: React.FC<BlogPostGeneratorProps> = ({ tool, isProcessing, setIsProcessing }) => {
  const [topic, setTopic] = useState('');
  const [tone, setTone] = useState('informative');
  const [length, setLength] = useState('medium');
  const [targetAudience, setTargetAudience] = useState('');
  const [keywords, setKeywords] = useState('');
  const [result, setResult] = useState<BlogResult | null>(null);

  const handleGenerate = async () => {
    if (!topic.trim()) return toast.error('Please enter a blog topic');
    setIsProcessing(true);
    try {
      const response = await apiClient.post<{ result: BlogResult; processing_time: number }>(
        '/tools/blog-post-generator/',
        { topic, tone, length, target_audience: targetAudience, keywords }
      );
      setResult(response.result);
      toast.success(`Blog post generated in ${response.processing_time?.toFixed(1)}s!`);
    } catch (error: any) {
      toast.error(error.response?.data?.error || 'Failed to generate blog post');
    } finally {
      setIsProcessing(false);
    }
  };

  const copyFullPost = () => {
    if (!result) return;
    const text = `# ${result.title}\n\n${result.sections.map(s => `## ${s.heading}\n\n${s.content}`).join('\n\n')}`;
    navigator.clipboard.writeText(text);
    toast.success('Blog post copied to clipboard!');
  };

  const copySection = (section: { heading: string; content: string }) => {
    navigator.clipboard.writeText(`## ${section.heading}\n\n${section.content}`);
    toast.success('Section copied!');
  };

  return (
    <div className="space-y-6">
      {/* Input */}
      <div className="space-y-4">
        <div>
          <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
            Blog Topic *
          </label>
          <input
            type="text"
            value={topic}
            onChange={(e) => setTopic(e.target.value)}
            placeholder="e.g., 10 Proven Ways to Boost Your Morning Productivity"
            className="input w-full"
            maxLength={500}
          />
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          <div>
            <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">Tone</label>
            <select value={tone} onChange={(e) => setTone(e.target.value)} className="input w-full">
              {tones.map(t => <option key={t.value} value={t.value}>{t.label}</option>)}
            </select>
          </div>
          <div>
            <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">Length</label>
            <select value={length} onChange={(e) => setLength(e.target.value)} className="input w-full">
              {lengths.map(l => <option key={l.value} value={l.value}>{l.label}</option>)}
            </select>
          </div>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          <div>
            <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
              Target Audience <span className="text-gray-400">(optional)</span>
            </label>
            <input
              type="text"
              value={targetAudience}
              onChange={(e) => setTargetAudience(e.target.value)}
              placeholder="e.g., small business owners"
              className="input w-full"
            />
          </div>
          <div>
            <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
              SEO Keywords <span className="text-gray-400">(optional)</span>
            </label>
            <input
              type="text"
              value={keywords}
              onChange={(e) => setKeywords(e.target.value)}
              placeholder="e.g., productivity, morning routine, habits"
              className="input w-full"
            />
          </div>
        </div>

        <button
          onClick={handleGenerate}
          disabled={isProcessing || !topic.trim()}
          className="btn btn-primary w-full flex items-center justify-center gap-2"
        >
          {isProcessing ? (
            <><ArrowPathIcon className="h-5 w-5 animate-spin" /> Generating Blog Post...</>
          ) : (
            <><DocumentTextIcon className="h-5 w-5" /> Generate Blog Post</>
          )}
        </button>
      </div>

      {/* Output */}
      {result && (
        <div className="space-y-6 border-t border-gray-200 dark:border-gray-700 pt-6">
          {/* Header */}
          <div className="flex items-start justify-between">
            <div>
              <h2 className="text-2xl font-bold text-gray-900 dark:text-white">{result.title}</h2>
              {result.estimated_read_time && (
                <p className="text-sm text-gray-500 mt-1">📖 {result.estimated_read_time} · ~{result.word_count} words</p>
              )}
            </div>
            <button onClick={copyFullPost} className="btn btn-outline flex items-center gap-1 text-sm">
              <ClipboardDocumentIcon className="h-4 w-4" /> Copy All
            </button>
          </div>

          {/* Meta Description */}
          {result.meta_description && (
            <div className="bg-blue-50 dark:bg-blue-900/20 rounded-lg p-4">
              <h4 className="text-xs font-semibold text-blue-700 dark:text-blue-300 uppercase mb-1">SEO Meta Description</h4>
              <p className="text-sm text-blue-800 dark:text-blue-200">{result.meta_description}</p>
              <p className="text-xs text-blue-500 mt-1">{result.meta_description.length} / 160 characters</p>
            </div>
          )}

          {/* Sections */}
          <div className="space-y-4">
            {result.sections.map((section, idx) => (
              <div key={idx} className="bg-white dark:bg-gray-800 border border-gray-200 dark:border-gray-700 rounded-lg p-5">
                <div className="flex items-start justify-between mb-2">
                  <h3 className="text-lg font-semibold text-gray-900 dark:text-white">{section.heading}</h3>
                  <button onClick={() => copySection(section)} className="text-gray-400 hover:text-gray-600 dark:hover:text-gray-300" title="Copy section">
                    <ClipboardDocumentIcon className="h-4 w-4" />
                  </button>
                </div>
                <p className="text-gray-700 dark:text-gray-300 whitespace-pre-line leading-relaxed">{section.content}</p>
              </div>
            ))}
          </div>

          {/* Tags & Social */}
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {result.tags.length > 0 && (
              <div className="bg-gray-50 dark:bg-gray-800 rounded-lg p-4">
                <h4 className="text-sm font-semibold text-gray-700 dark:text-gray-300 mb-2 flex items-center gap-1">
                  <HashtagIcon className="h-4 w-4" /> Tags
                </h4>
                <div className="flex flex-wrap gap-2">
                  {result.tags.map((tag, i) => (
                    <span key={i} className="px-2 py-1 bg-indigo-100 dark:bg-indigo-900/30 text-indigo-700 dark:text-indigo-300 rounded-full text-xs">{tag}</span>
                  ))}
                </div>
              </div>
            )}
            {result.social_snippet && (
              <div className="bg-gray-50 dark:bg-gray-800 rounded-lg p-4">
                <h4 className="text-sm font-semibold text-gray-700 dark:text-gray-300 mb-2 flex items-center gap-1">
                  <ShareIcon className="h-4 w-4" /> Social Snippet
                </h4>
                <p className="text-sm text-gray-600 dark:text-gray-400">{result.social_snippet}</p>
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
};

export default BlogPostGenerator;
