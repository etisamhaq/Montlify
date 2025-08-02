import React, { useState } from 'react';
import { toast } from 'react-hot-toast';
import { apiClient } from '../../services/api';
import { ClipboardDocumentIcon, ArrowPathIcon } from '@heroicons/react/24/outline';

interface ParaphraseToolProps {
  tool: any;
  isProcessing: boolean;
  setIsProcessing: (value: boolean) => void;
}

const ParaphraseTool: React.FC<ParaphraseToolProps> = ({ tool, isProcessing, setIsProcessing }) => {
  const [inputText, setInputText] = useState('');
  const [outputText, setOutputText] = useState('');
  const [mode, setMode] = useState('standard');

  const modes = [
    { value: 'standard', label: 'Standard' },
    { value: 'formal', label: 'Formal' },
    { value: 'creative', label: 'Creative' },
    { value: 'simple', label: 'Simple' },
    { value: 'expand', label: 'Expand' },
    { value: 'shorten', label: 'Shorten' },
  ];

  const handleParaphrase = async () => {
    if (!inputText.trim()) {
      toast.error('Please enter some text to paraphrase');
      return;
    }

    setIsProcessing(true);
    try {
      const response = await apiClient.post<{result: string, usage_id: string, processing_time: number}>('/tools/paraphrase/', {
        text: inputText,
        mode: mode,
      });
      
      setOutputText(response.result || '');
      toast.success('Text paraphrased successfully!');
    } catch (error: any) {
      toast.error(error.response?.data?.error || 'Failed to paraphrase text');
    } finally {
      setIsProcessing(false);
    }
  };

  const copyToClipboard = () => {
    navigator.clipboard.writeText(outputText);
    toast.success('Copied to clipboard!');
  };

  const handleReset = () => {
    setInputText('');
    setOutputText('');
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
          {/* Mode Selection */}
          <div>
            <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
              Paraphrase Mode
            </label>
            <div className="grid grid-cols-2 sm:grid-cols-3 gap-2">
              {modes.map((modeOption) => (
                <button
                  key={modeOption.value}
                  onClick={() => setMode(modeOption.value)}
                  className={`px-4 py-2 rounded-lg text-sm font-medium transition-colors ${
                    mode === modeOption.value
                      ? 'bg-primary-600 text-white'
                      : 'bg-gray-100 dark:bg-gray-700 text-gray-700 dark:text-gray-300 hover:bg-gray-200 dark:hover:bg-gray-600'
                  }`}
                >
                  {modeOption.label}
                </button>
              ))}
            </div>
          </div>

          {/* Input Text */}
          <div>
            <label htmlFor="input-text" className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
              Original Text
            </label>
            <textarea
              id="input-text"
              rows={6}
              className="input"
              placeholder="Enter your text here..."
              value={inputText}
              onChange={(e) => setInputText(e.target.value)}
              maxLength={5000}
            />
            <div className="mt-1 text-sm text-gray-500 dark:text-gray-400">
              {inputText.length}/5000 characters
            </div>
          </div>

          {/* Action Buttons */}
          <div className="flex gap-2">
            <button
              onClick={handleParaphrase}
              disabled={isProcessing || !inputText.trim()}
              className="btn btn-primary flex-1"
            >
              {isProcessing ? (
                <>
                  <ArrowPathIcon className="h-5 w-5 mr-2 animate-spin" />
                  Processing...
                </>
              ) : (
                'Paraphrase'
              )}
            </button>
            <button
              onClick={handleReset}
              className="btn btn-secondary"
            >
              Reset
            </button>
          </div>

          {/* Output Text */}
          {outputText && (
            <div className="space-y-2">
              <div className="flex justify-between items-center">
                <label className="block text-sm font-medium text-gray-700 dark:text-gray-300">
                  Paraphrased Text
                </label>
                <button
                  onClick={copyToClipboard}
                  className="text-sm text-primary-600 dark:text-primary-400 hover:text-primary-700 dark:hover:text-primary-300 flex items-center"
                >
                  <ClipboardDocumentIcon className="h-4 w-4 mr-1" />
                  Copy
                </button>
              </div>
              <div className="bg-gray-50 dark:bg-gray-800 rounded-lg p-4 border border-gray-200 dark:border-gray-700">
                <p className="text-gray-800 dark:text-gray-200 whitespace-pre-wrap">
                  {outputText}
                </p>
              </div>
            </div>
          )}
        </div>
      </div>

      {/* Tips */}
      <div className="card bg-blue-50 dark:bg-blue-900/20 border-blue-200 dark:border-blue-800">
        <h3 className="text-lg font-semibold text-blue-900 dark:text-blue-100 mb-2">
          Tips for Better Results
        </h3>
        <ul className="list-disc list-inside space-y-1 text-sm text-blue-800 dark:text-blue-200">
          <li>Use <strong>Standard</strong> mode for general paraphrasing</li>
          <li>Choose <strong>Formal</strong> for academic or professional content</li>
          <li>Try <strong>Creative</strong> for more varied vocabulary and structure</li>
          <li>Select <strong>Simple</strong> to make complex text easier to understand</li>
          <li>Use <strong>Expand</strong> to add more detail or <strong>Shorten</strong> to be more concise</li>
        </ul>
      </div>
    </div>
  );
};

export default ParaphraseTool;