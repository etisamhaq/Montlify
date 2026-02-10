import React, { useState } from 'react';
import { toast } from 'react-hot-toast';
import { apiClient } from '../../services/api';
import { ClipboardDocumentIcon, ArrowPathIcon } from '@heroicons/react/24/outline';

interface EssayWriterToolProps {
  tool: any;
  isProcessing: boolean;
  setIsProcessing: (value: boolean) => void;
}

const EssayWriterTool: React.FC<EssayWriterToolProps> = ({ tool, isProcessing, setIsProcessing }) => {
  const [topic, setTopic] = useState('');
  const [essayType, setEssayType] = useState('argumentative');
  const [length, setLength] = useState(500);
  const [result, setResult] = useState('');

  const essayTypes = [
    { value: 'argumentative', label: 'Argumentative' },
    { value: 'descriptive', label: 'Descriptive' },
    { value: 'narrative', label: 'Narrative' },
    { value: 'expository', label: 'Expository' },
    { value: 'persuasive', label: 'Persuasive' },
  ];

  const lengthOptions = [
    { value: 200, label: 'Short (~200 words)' },
    { value: 500, label: 'Medium (~500 words)' },
    { value: 1000, label: 'Long (~1000 words)' },
    { value: 1500, label: 'Extended (~1500 words)' },
  ];

  const handleGenerate = async () => {
    if (!topic.trim()) {
      toast.error('Please enter a topic for the essay');
      return;
    }

    setIsProcessing(true);
    try {
      const response = await apiClient.post<{ result: string; usage_id: string; processing_time: number }>(
        '/tools/essay-writer/',
        { topic, essay_type: essayType, length }
      );

      setResult(response.result || '');
      toast.success(`Essay generated in ${response.processing_time?.toFixed(1)}s!`);
    } catch (error: any) {
      toast.error(error.response?.data?.error || 'Failed to generate essay');
    } finally {
      setIsProcessing(false);
    }
  };

  const copyToClipboard = () => {
    navigator.clipboard.writeText(result);
    toast.success('Copied to clipboard!');
  };

  const handleReset = () => {
    setTopic('');
    setResult('');
  };

  const wordCount = result ? result.split(/\s+/).filter(Boolean).length : 0;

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
          {/* Essay Type Selection */}
          <div>
            <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
              Essay Type
            </label>
            <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-5 gap-2">
              {essayTypes.map((type) => (
                <button
                  key={type.value}
                  onClick={() => setEssayType(type.value)}
                  className={`px-4 py-2 rounded-lg text-sm font-medium transition-colors ${
                    essayType === type.value
                      ? 'bg-primary-600 text-white'
                      : 'bg-gray-100 dark:bg-gray-700 text-gray-700 dark:text-gray-300 hover:bg-gray-200 dark:hover:bg-gray-600'
                  }`}
                >
                  {type.label}
                </button>
              ))}
            </div>
          </div>

          {/* Length Selection */}
          <div>
            <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
              Essay Length
            </label>
            <div className="grid grid-cols-2 sm:grid-cols-4 gap-2">
              {lengthOptions.map((opt) => (
                <button
                  key={opt.value}
                  onClick={() => setLength(opt.value)}
                  className={`px-4 py-2 rounded-lg text-sm font-medium transition-colors ${
                    length === opt.value
                      ? 'bg-primary-600 text-white'
                      : 'bg-gray-100 dark:bg-gray-700 text-gray-700 dark:text-gray-300 hover:bg-gray-200 dark:hover:bg-gray-600'
                  }`}
                >
                  {opt.label}
                </button>
              ))}
            </div>
          </div>

          {/* Topic Input */}
          <div>
            <label htmlFor="topic" className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
              Essay Topic
            </label>
            <textarea
              id="topic"
              rows={3}
              className="input"
              placeholder="Enter the topic or prompt for your essay..."
              value={topic}
              onChange={(e) => setTopic(e.target.value)}
              maxLength={500}
            />
            <div className="mt-1 text-sm text-gray-500 dark:text-gray-400">
              {topic.length}/500 characters
            </div>
          </div>

          {/* Action Buttons */}
          <div className="flex gap-2">
            <button
              onClick={handleGenerate}
              disabled={isProcessing || !topic.trim()}
              className="btn btn-primary flex-1"
            >
              {isProcessing ? (
                <>
                  <ArrowPathIcon className="h-5 w-5 mr-2 animate-spin" />
                  Generating Essay...
                </>
              ) : (
                'Generate Essay'
              )}
            </button>
            <button onClick={handleReset} className="btn btn-secondary">
              Reset
            </button>
          </div>

          {/* Result */}
          {result && (
            <div className="space-y-2">
              <div className="flex justify-between items-center">
                <label className="block text-sm font-medium text-gray-700 dark:text-gray-300">
                  Generated Essay ({wordCount} words)
                </label>
                <button
                  onClick={copyToClipboard}
                  className="text-sm text-primary-600 dark:text-primary-400 hover:text-primary-700 dark:hover:text-primary-300 flex items-center"
                >
                  <ClipboardDocumentIcon className="h-4 w-4 mr-1" />
                  Copy
                </button>
              </div>
              <div className="bg-gray-50 dark:bg-gray-800 rounded-lg p-4 border border-gray-200 dark:border-gray-700 max-h-[600px] overflow-y-auto">
                <div className="text-gray-800 dark:text-gray-200 whitespace-pre-wrap leading-relaxed">
                  {result}
                </div>
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
};

export default EssayWriterTool;
