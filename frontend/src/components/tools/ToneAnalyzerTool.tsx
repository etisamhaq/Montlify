import React, { useState, useCallback } from 'react';
import { toast } from 'react-hot-toast';
import { apiClient } from '../../services/api';
import { ToolHeader, ToolTextArea, ToolActions, ToolTips } from './ToolInput';
import ToolOutput from './ToolOutput';

interface ToneAnalyzerToolProps {
  tool: any;
  isProcessing: boolean;
  setIsProcessing: (value: boolean) => void;
}

interface ToneResult {
  result: string;
  processing_time?: number;
}

const ToneAnalyzerTool: React.FC<ToneAnalyzerToolProps> = ({ tool, isProcessing, setIsProcessing }) => {
  const [text, setText] = useState('');
  const [result, setResult] = useState('');
  const [processingTime, setProcessingTime] = useState<number | undefined>();

  const handleAnalyze = useCallback(async () => {
    if (!text.trim()) {
      toast.error('Please enter text to analyze');
      return;
    }
    if (text.trim().split(/\s+/).length < 10) {
      toast.error('Please enter at least 10 words for accurate analysis');
      return;
    }

    setIsProcessing(true);
    try {
      const response = await apiClient.post<ToneResult>(
        '/tools/tone-analyzer/',
        { text }
      );
      setResult(response.result || '');
      setProcessingTime(response.processing_time);
      toast.success('Tone analysis complete!');
    } catch (error: any) {
      toast.error(error.response?.data?.error || 'Tone analysis failed');
    } finally {
      setIsProcessing(false);
    }
  }, [text, setIsProcessing]);

  const handleReset = () => {
    setText('');
    setResult('');
    setProcessingTime(undefined);
  };

  // Try to extract tone scores from the result for visual display
  const parseToneScores = (content: string) => {
    const toneMap: { label: string; value: number; color: string }[] = [];
    const patterns = [
      { regex: /formal(?:ity)?[:\s]*(\d+)/i, label: 'Formal', color: 'bg-blue-500' },
      { regex: /casual[:\s]*(\d+)/i, label: 'Casual', color: 'bg-green-500' },
      { regex: /confident[:\s]*(\d+)/i, label: 'Confident', color: 'bg-purple-500' },
      { regex: /friendly[:\s]*(\d+)/i, label: 'Friendly', color: 'bg-yellow-500' },
      { regex: /professional[:\s]*(\d+)/i, label: 'Professional', color: 'bg-indigo-500' },
      { regex: /emotional[:\s]*(\d+)/i, label: 'Emotional', color: 'bg-red-500' },
      { regex: /neutral[:\s]*(\d+)/i, label: 'Neutral', color: 'bg-gray-500' },
      { regex: /persuasive[:\s]*(\d+)/i, label: 'Persuasive', color: 'bg-orange-500' },
      { regex: /positive[:\s]*(\d+)/i, label: 'Positive', color: 'bg-emerald-500' },
      { regex: /negative[:\s]*(\d+)/i, label: 'Negative', color: 'bg-rose-500' },
    ];
    patterns.forEach(({ regex, label, color }) => {
      const match = content.match(regex);
      if (match) {
        const val = parseInt(match[1], 10);
        if (val >= 0 && val <= 100) {
          toneMap.push({ label, value: val, color });
        }
      }
    });
    return toneMap;
  };

  const toneScores = result ? parseToneScores(result) : [];

  return (
    <div className="space-y-6">
      <ToolHeader name={tool.name} description={tool.description} />

      <div className="card">
        <div className="space-y-4">
          <ToolTextArea
            id="tone-text"
            label="Text to Analyze"
            value={text}
            onChange={setText}
            placeholder="Paste your text here to analyze its tone, emotion, and style..."
            rows={8}
            maxLength={10000}
            minLength={50}
          />

          <ToolActions
            onSubmit={handleAnalyze}
            onReset={handleReset}
            isProcessing={isProcessing}
            disabled={!text.trim() || text.trim().split(/\s+/).length < 10}
            submitLabel="Analyze Tone"
            processingLabel="Analyzing..."
          />
        </div>
      </div>

      {/* Tone Score Bars (if detected) */}
      {toneScores.length > 0 && (
        <div className="card">
          <h3 className="text-lg font-semibold text-gray-900 dark:text-white mb-4">Tone Breakdown</h3>
          <div className="space-y-3">
            {toneScores.map((tone) => (
              <div key={tone.label}>
                <div className="flex justify-between text-sm mb-1">
                  <span className="font-medium text-gray-700 dark:text-gray-300">{tone.label}</span>
                  <span className="text-gray-500 dark:text-gray-400">{tone.value}%</span>
                </div>
                <div className="w-full bg-gray-200 dark:bg-gray-700 rounded-full h-2.5">
                  <div
                    className={`${tone.color} h-2.5 rounded-full transition-all duration-500`}
                    style={{ width: `${tone.value}%` }}
                  />
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {result && (
        <ToolOutput
          content={result}
          title="Tone Analysis"
          isMarkdown
          processingTime={processingTime}
          onRegenerate={handleAnalyze}
          isRegenerating={isProcessing}
        />
      )}

      <ToolTips
        tips={[
          'Provide at least 10 words for accurate tone detection',
          'Longer texts give more reliable and nuanced analysis',
          'The analyzer detects formality, emotion, confidence, and more',
          'Great for reviewing emails, essays, or marketing copy before sending',
          'Use the regenerate button for a fresh perspective on the same text',
        ]}
      />
    </div>
  );
};

export default ToneAnalyzerTool;
