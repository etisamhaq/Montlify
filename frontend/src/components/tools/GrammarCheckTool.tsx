import React, { useState } from 'react';
import { toast } from 'react-hot-toast';
import { apiClient } from '../../services/api';
import { ClipboardDocumentIcon, ArrowPathIcon } from '@heroicons/react/24/outline';

interface GrammarCheckToolProps {
  tool: any;
  isProcessing: boolean;
  setIsProcessing: (value: boolean) => void;
}

const GrammarCheckTool: React.FC<GrammarCheckToolProps> = ({ tool, isProcessing, setIsProcessing }) => {
  const [inputText, setInputText] = useState('');
  const [corrections, setCorrections] = useState<any[]>([]);
  const [correctedText, setCorrectedText] = useState('');
  const [suggestions, setSuggestions] = useState<string[]>([]);

  const handleCheck = async () => {
    if (!inputText.trim()) {
      toast.error('Please enter some text to check');
      return;
    }

    setIsProcessing(true);
    try {
      const response = await apiClient.post<{result: {corrected_text: string, errors: any[], suggestions: string[]}, usage_id: string, processing_time: number}>('/tools/grammar-check/', {
        text: inputText,
      });
      
      const result = response.result || {};
      console.log('Grammar check response:', response);
      console.log('Result object:', result);
      setCorrections(result.errors || []);
      setCorrectedText(result.corrected_text || '');
      setSuggestions(result.suggestions || []);
      
      if (!result.errors || result.errors.length === 0) {
        toast.success('No grammar issues found!');
      } else {
        toast.success('Grammar check completed!');
      }
    } catch (error: any) {
      toast.error(error.response?.data?.error || 'Failed to check grammar');
    } finally {
      setIsProcessing(false);
    }
  };

  const copyToClipboard = () => {
    navigator.clipboard.writeText(correctedText);
    toast.success('Copied to clipboard!');
  };

  const handleReset = () => {
    setInputText('');
    setCorrections([]);
    setCorrectedText('');
    setSuggestions([]);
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
            <label htmlFor="input-text" className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
              Enter Your Text
            </label>
            <textarea
              id="input-text"
              rows={8}
              className="input"
              placeholder="Paste or type your text here..."
              value={inputText}
              onChange={(e) => setInputText(e.target.value)}
              maxLength={5000}
            />
            <div className="mt-1 text-sm text-gray-500 dark:text-gray-400">
              {inputText.length}/5000 characters
            </div>
          </div>

          <div className="flex gap-2">
            <button
              onClick={handleCheck}
              disabled={isProcessing || !inputText.trim()}
              className="btn btn-primary flex-1"
            >
              {isProcessing ? (
                <>
                  <ArrowPathIcon className="h-5 w-5 mr-2 animate-spin" />
                  Checking...
                </>
              ) : (
                'Check Grammar'
              )}
            </button>
            <button
              onClick={handleReset}
              className="btn btn-secondary"
            >
              Reset
            </button>
          </div>

          {(corrections.length > 0 || correctedText) && (
            <div className="space-y-4">
              {corrections.length > 0 && (
                <>
                  <h3 className="text-lg font-semibold text-gray-900 dark:text-white">
                    Found {corrections.length} issue{corrections.length !== 1 ? 's' : ''}
                  </h3>
                  
                  <div className="space-y-2">
                    {corrections.map((error, index) => (
                      <div key={index} className="bg-red-50 dark:bg-red-900/20 border border-red-200 dark:border-red-800 rounded-lg p-3">
                        <div className="flex items-start">
                          <span className="text-red-600 dark:text-red-400 font-medium mr-2">Error {index + 1}:</span>
                          <div className="flex-1">
                            <p className="text-sm text-gray-800 dark:text-gray-200">
                              {error}
                            </p>
                          </div>
                        </div>
                      </div>
                    ))}
                  </div>
                </>
              )}

              <div className="space-y-2">
                <div className="flex justify-between items-center">
                  <label className="block text-sm font-medium text-gray-700 dark:text-gray-300">
                    Corrected Text
                  </label>
                  <button
                    onClick={copyToClipboard}
                    className="text-sm text-primary-600 dark:text-primary-400 hover:text-primary-700 dark:hover:text-primary-300 flex items-center"
                  >
                    <ClipboardDocumentIcon className="h-4 w-4 mr-1" />
                    Copy
                  </button>
                </div>
                <div className="bg-green-50 dark:bg-green-900/20 rounded-lg p-4 border border-green-200 dark:border-green-800">
                  <p className="text-gray-800 dark:text-gray-200 whitespace-pre-wrap">
                    {correctedText}
                  </p>
                </div>
              </div>

              {suggestions.length > 0 && (
                <div className="space-y-2">
                  <h4 className="text-md font-semibold text-gray-900 dark:text-white">
                    Style Suggestions
                  </h4>
                  <div className="bg-blue-50 dark:bg-blue-900/20 rounded-lg p-4 border border-blue-200 dark:border-blue-800">
                    <ul className="list-disc list-inside space-y-1">
                      {suggestions.map((suggestion, index) => (
                        <li key={index} className="text-sm text-blue-800 dark:text-blue-200">
                          {suggestion}
                        </li>
                      ))}
                    </ul>
                  </div>
                </div>
              )}
            </div>
          )}
        </div>
      </div>
    </div>
  );
};

export default GrammarCheckTool;