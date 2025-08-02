import React, { useState } from 'react';
import { toast } from 'react-hot-toast';
import { motion } from 'framer-motion';
import { apiClient } from '../../services/api';
import { 
  ClipboardDocumentIcon, 
  ArrowPathIcon, 
  DocumentTextIcon,
  ChartBarIcon
} from '@heroicons/react/24/outline';

interface TextSummarizerProps {
  tool: any;
  isProcessing: boolean;
  setIsProcessing: (value: boolean) => void;
}

type SummaryLength = 'short' | 'medium' | 'long' | 'bullets';

interface SummaryStats {
  originalWords: number;
  summaryWords: number;
  compressionRatio: number;
}

const TextSummarizer: React.FC<TextSummarizerProps> = ({ tool, isProcessing, setIsProcessing }) => {
  const [inputText, setInputText] = useState('');
  const [summaryLength, setSummaryLength] = useState<SummaryLength>('medium');
  const [summary, setSummary] = useState('');
  const [stats, setStats] = useState<SummaryStats | null>(null);

  const lengthOptions = [
    { 
      value: 'short', 
      label: 'Short', 
      description: '2-3 sentences',
      icon: '📄'
    },
    { 
      value: 'medium', 
      label: 'Medium', 
      description: '1 paragraph',
      icon: '📑'
    },
    { 
      value: 'long', 
      label: 'Long', 
      description: 'Detailed summary',
      icon: '📚'
    },
    { 
      value: 'bullets', 
      label: 'Bullet Points', 
      description: 'Key points list',
      icon: '📋'
    },
  ];

  const calculateStats = (original: string, summarized: string): SummaryStats => {
    const originalWords = original.trim().split(/\s+/).length;
    const summaryWords = summarized.trim().split(/\s+/).length;
    const compressionRatio = Math.round((1 - summaryWords / originalWords) * 100);
    
    return {
      originalWords,
      summaryWords,
      compressionRatio: Math.max(0, compressionRatio),
    };
  };

  const handleSummarize = async () => {
    if (!inputText.trim()) {
      toast.error('Please enter some text to summarize');
      return;
    }

    if (inputText.length < 100) {
      toast.error('Please provide more text (at least 100 characters) for better summarization');
      return;
    }

    setIsProcessing(true);
    try {
      const response = await apiClient.post<{
        result: string;
        usage_id: string;
        processing_time: number;
      }>('/tools/summarizer/', {
        text: inputText,
        length: summaryLength,
      });

      setSummary(response.result);
      setStats(calculateStats(inputText, response.result));
      toast.success('Text summarized successfully!');
    } catch (error: any) {
      toast.error(error.response?.data?.error || 'Failed to summarize text');
    } finally {
      setIsProcessing(false);
    }
  };

  const copyToClipboard = () => {
    navigator.clipboard.writeText(summary);
    toast.success('Summary copied to clipboard!');
  };

  const handleReset = () => {
    setInputText('');
    setSummary('');
    setStats(null);
  };

  const handlePasteExample = () => {
    const exampleText = `Artificial Intelligence (AI) has rapidly evolved from a futuristic concept to a practical technology that permeates various aspects of our daily lives. From virtual assistants like Siri and Alexa to recommendation systems on Netflix and Amazon, AI technologies are becoming increasingly sophisticated and ubiquitous. Machine learning, a subset of AI, enables computers to learn from data without being explicitly programmed, leading to breakthroughs in areas such as natural language processing, computer vision, and predictive analytics.

The impact of AI extends far beyond consumer applications. In healthcare, AI algorithms can analyze medical images to detect diseases earlier than human doctors, potentially saving countless lives. In finance, AI systems detect fraudulent transactions in real-time, protecting consumers and businesses. Transportation is being revolutionized by autonomous vehicles, while manufacturing benefits from AI-powered quality control and predictive maintenance.

However, the rapid advancement of AI also raises important ethical and societal questions. Concerns about job displacement, privacy, algorithmic bias, and the concentration of power in tech companies have sparked debates worldwide. As AI systems become more powerful, ensuring they are developed and deployed responsibly becomes crucial. This includes addressing issues of transparency, accountability, and fairness in AI decision-making processes.

Looking ahead, the future of AI promises even more transformative changes. Researchers are working on artificial general intelligence (AGI), which would match or exceed human intelligence across all domains. While this remains a long-term goal, incremental advances continue to push the boundaries of what's possible. As we navigate this AI-driven future, balancing innovation with ethical considerations will be key to ensuring that AI benefits all of humanity.`;
    
    setInputText(exampleText);
    toast.success('Example text loaded!');
  };

  return (
    <div className="space-y-6">
      <div className="card">
        <h1 className="text-3xl font-bold text-gray-900 dark:text-white mb-4">
          {tool.name}
        </h1>
        <p className="text-gray-600 dark:text-gray-400">
          {tool.description}
        </p>
      </div>

      <div className="card">
        <div className="space-y-4">
          <div>
            <div className="flex justify-between items-center mb-2">
              <label htmlFor="input-text" className="block text-sm font-medium text-gray-700 dark:text-gray-300">
                Text to Summarize
              </label>
              <button
                onClick={handlePasteExample}
                className="text-sm text-primary-600 hover:text-primary-700 dark:text-primary-400 dark:hover:text-primary-300"
              >
                Paste example text
              </button>
            </div>
            <textarea
              id="input-text"
              rows={10}
              className="input"
              placeholder="Paste your article, document, or any long text here..."
              value={inputText}
              onChange={(e) => setInputText(e.target.value)}
              maxLength={50000}
            />
            <div className="mt-1 text-sm text-gray-500 dark:text-gray-400 flex justify-between">
              <span>{inputText.length}/50000 characters</span>
              <span>{inputText.trim().split(/\s+/).filter(word => word.length > 0).length} words</span>
            </div>
          </div>

          <div>
            <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-3">
              Summary Length
            </label>
            <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
              {lengthOptions.map((option) => (
                <button
                  key={option.value}
                  onClick={() => setSummaryLength(option.value as SummaryLength)}
                  className={`p-4 rounded-lg border-2 transition-all ${
                    summaryLength === option.value
                      ? 'border-primary-600 bg-primary-50 dark:bg-primary-900/20'
                      : 'border-gray-200 dark:border-gray-700 hover:border-gray-300 dark:hover:border-gray-600'
                  }`}
                >
                  <div className="text-2xl mb-1">{option.icon}</div>
                  <div className="font-medium text-gray-900 dark:text-white">
                    {option.label}
                  </div>
                  <div className="text-xs text-gray-500 dark:text-gray-400 mt-1">
                    {option.description}
                  </div>
                </button>
              ))}
            </div>
          </div>

          <div className="flex gap-2">
            <button
              onClick={handleSummarize}
              disabled={isProcessing || !inputText.trim() || inputText.length < 100}
              className="btn btn-primary flex-1"
            >
              {isProcessing ? (
                <>
                  <ArrowPathIcon className="h-5 w-5 mr-2 animate-spin" />
                  Summarizing...
                </>
              ) : (
                <>
                  <DocumentTextIcon className="h-5 w-5 mr-2" />
                  Summarize Text
                </>
              )}
            </button>
            <button onClick={handleReset} className="btn btn-secondary">
              Reset
            </button>
          </div>
        </div>
      </div>

      {/* Summary Result */}
      {summary && (
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          className="space-y-4"
        >
          {/* Statistics */}
          {stats && (
            <div className="card">
              <h3 className="text-lg font-semibold text-gray-900 dark:text-white mb-4 flex items-center">
                <ChartBarIcon className="h-5 w-5 mr-2" />
                Summary Statistics
              </h3>
              <div className="grid grid-cols-3 gap-4">
                <div className="text-center">
                  <p className="text-2xl font-bold text-gray-900 dark:text-white">
                    {stats.originalWords}
                  </p>
                  <p className="text-sm text-gray-500 dark:text-gray-400">Original Words</p>
                </div>
                <div className="text-center">
                  <p className="text-2xl font-bold text-primary-600 dark:text-primary-400">
                    {stats.summaryWords}
                  </p>
                  <p className="text-sm text-gray-500 dark:text-gray-400">Summary Words</p>
                </div>
                <div className="text-center">
                  <p className="text-2xl font-bold text-green-600 dark:text-green-400">
                    {stats.compressionRatio}%
                  </p>
                  <p className="text-sm text-gray-500 dark:text-gray-400">Compression</p>
                </div>
              </div>
            </div>
          )}

          {/* Summary Content */}
          <div className="card">
            <div className="flex justify-between items-center mb-4">
              <h3 className="text-lg font-semibold text-gray-900 dark:text-white">
                Summary ({lengthOptions.find(opt => opt.value === summaryLength)?.label})
              </h3>
              <button
                onClick={copyToClipboard}
                className="text-sm text-primary-600 dark:text-primary-400 hover:text-primary-700 dark:hover:text-primary-300 flex items-center"
              >
                <ClipboardDocumentIcon className="h-4 w-4 mr-1" />
                Copy
              </button>
            </div>
            <div className="bg-gray-50 dark:bg-gray-800 rounded-lg p-6 border border-gray-200 dark:border-gray-700">
              <div className="prose prose-gray dark:prose-invert max-w-none">
                {summaryLength === 'bullets' ? (
                  <div className="space-y-2">
                    {summary.split('\n').filter(line => line.trim()).map((line, index) => (
                      <div key={index} className="flex items-start">
                        <span className="text-primary-600 dark:text-primary-400 mr-2 mt-1">•</span>
                        <span className="text-gray-800 dark:text-gray-200">{line.replace(/^[•\-*]\s*/, '')}</span>
                      </div>
                    ))}
                  </div>
                ) : (
                  <p className="text-gray-800 dark:text-gray-200 whitespace-pre-wrap">
                    {summary}
                  </p>
                )}
              </div>
            </div>
          </div>

          {/* Tips */}
          <div className="bg-blue-50 dark:bg-blue-900/20 rounded-lg p-4 text-sm text-blue-800 dark:text-blue-200">
            <p className="font-medium mb-1">Pro Tips:</p>
            <ul className="list-disc list-inside space-y-1">
              <li>Use bullet points for quick scanning of key information</li>
              <li>Short summaries are great for abstracts and quick overviews</li>
              <li>Long summaries preserve more detail and context</li>
              <li>For best results, provide well-structured text with clear paragraphs</li>
            </ul>
          </div>
        </motion.div>
      )}
    </div>
  );
};

export default TextSummarizer;