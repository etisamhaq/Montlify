import React, { useState } from 'react';
import { toast } from 'react-hot-toast';
import { apiClient } from '../../services/api';
import {
  ClipboardDocumentIcon,
  ArrowPathIcon,
  VideoCameraIcon,
  ClockIcon,
  PlayIcon,
} from '@heroicons/react/24/outline';

interface YouTubeScriptWriterProps {
  tool: any;
  isProcessing: boolean;
  setIsProcessing: (value: boolean) => void;
}

const styles = [
  { value: 'educational', label: '📚 Educational' },
  { value: 'entertainment', label: '🎭 Entertainment' },
  { value: 'tutorial', label: '🛠️ Tutorial / How-To' },
  { value: 'vlog', label: '📹 Vlog' },
  { value: 'review', label: '⭐ Review' },
  { value: 'storytelling', label: '📖 Storytelling' },
  { value: 'listicle', label: '📋 Listicle (Top 10...)' },
];

const durations = [
  { value: '5', label: '5 min (Short)' },
  { value: '10', label: '10 min (Standard)' },
  { value: '15', label: '15 min (In-depth)' },
  { value: '20', label: '20 min (Deep Dive)' },
  { value: '30', label: '30 min (Long-form)' },
];

interface Segment {
  title: string;
  timestamp: string;
  script: string;
  visual_notes: string;
  duration_estimate: string;
}

interface ScriptResult {
  title: string;
  thumbnail_text: string;
  description: string;
  tags: string[];
  hook: string;
  intro: string;
  segments: Segment[];
  outro: string;
  total_duration: string;
  style_notes: string;
}

const YouTubeScriptWriter: React.FC<YouTubeScriptWriterProps> = ({ tool, isProcessing, setIsProcessing }) => {
  const [topic, setTopic] = useState('');
  const [duration, setDuration] = useState('10');
  const [style, setStyle] = useState('educational');
  const [targetAudience, setTargetAudience] = useState('');
  const [includeHooks, setIncludeHooks] = useState(true);
  const [result, setResult] = useState<ScriptResult | null>(null);
  const [expandedSegment, setExpandedSegment] = useState<number | null>(null);

  const handleGenerate = async () => {
    if (!topic.trim()) return toast.error('Please enter a video topic');
    setIsProcessing(true);
    try {
      const response = await apiClient.post<{ result: ScriptResult; processing_time: number }>(
        '/tools/youtube-script-writer/',
        { topic, duration, style, target_audience: targetAudience, include_hooks: includeHooks }
      );
      setResult(response.result);
      setExpandedSegment(0);
      toast.success(`Script generated in ${response.processing_time?.toFixed(1)}s!`);
    } catch (error: any) {
      toast.error(error.response?.data?.error || 'Failed to generate script');
    } finally {
      setIsProcessing(false);
    }
  };

  const copyFullScript = () => {
    if (!result) return;
    const parts = [
      `# ${result.title}`,
      `\n## HOOK\n${result.hook}`,
      `\n## INTRO\n${result.intro}`,
      ...result.segments.map(s => `\n## [${s.timestamp}] ${s.title}\n${s.script}\n\n📹 Visual: ${s.visual_notes}`),
      `\n## OUTRO\n${result.outro}`,
      `\n---\n## YouTube Description\n${result.description}`,
    ];
    navigator.clipboard.writeText(parts.join('\n'));
    toast.success('Full script copied!');
  };

  return (
    <div className="space-y-6">
      {/* Input */}
      <div className="space-y-4">
        <div>
          <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">Video Topic *</label>
          <input
            type="text"
            value={topic}
            onChange={(e) => setTopic(e.target.value)}
            placeholder="e.g., How I Learned Python in 30 Days (as a complete beginner)"
            className="input w-full"
            maxLength={500}
          />
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          <div>
            <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">Duration</label>
            <select value={duration} onChange={(e) => setDuration(e.target.value)} className="input w-full">
              {durations.map(d => <option key={d.value} value={d.value}>{d.label}</option>)}
            </select>
          </div>
          <div>
            <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">Style</label>
            <select value={style} onChange={(e) => setStyle(e.target.value)} className="input w-full">
              {styles.map(s => <option key={s.value} value={s.value}>{s.label}</option>)}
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
              placeholder="e.g., aspiring developers, age 18-30"
              className="input w-full"
            />
          </div>
          <div className="flex items-end">
            <label className="flex items-center gap-2 cursor-pointer">
              <input
                type="checkbox"
                checked={includeHooks}
                onChange={(e) => setIncludeHooks(e.target.checked)}
                className="rounded border-gray-300 text-indigo-600 focus:ring-indigo-500"
              />
              <span className="text-sm text-gray-700 dark:text-gray-300">Include attention hooks & pattern interrupts</span>
            </label>
          </div>
        </div>

        <button
          onClick={handleGenerate}
          disabled={isProcessing || !topic.trim()}
          className="btn btn-primary w-full flex items-center justify-center gap-2"
        >
          {isProcessing ? (
            <><ArrowPathIcon className="h-5 w-5 animate-spin" /> Writing Script...</>
          ) : (
            <><VideoCameraIcon className="h-5 w-5" /> Generate YouTube Script</>
          )}
        </button>
      </div>

      {/* Output */}
      {result && (
        <div className="space-y-5 border-t border-gray-200 dark:border-gray-700 pt-6">
          {/* Title & Meta */}
          <div className="flex items-start justify-between gap-4">
            <div>
              <h2 className="text-xl font-bold text-gray-900 dark:text-white">{result.title}</h2>
              <div className="flex items-center gap-3 mt-1 text-sm text-gray-500">
                <span className="flex items-center gap-1"><ClockIcon className="h-4 w-4" />{result.total_duration}</span>
                {result.thumbnail_text && <span className="bg-red-100 dark:bg-red-900/30 text-red-700 dark:text-red-300 px-2 py-0.5 rounded text-xs font-semibold">Thumbnail: {result.thumbnail_text}</span>}
              </div>
            </div>
            <button onClick={copyFullScript} className="btn btn-outline flex items-center gap-1 text-sm shrink-0">
              <ClipboardDocumentIcon className="h-4 w-4" /> Copy All
            </button>
          </div>

          {/* Hook */}
          {result.hook && (
            <div className="bg-red-50 dark:bg-red-900/20 border border-red-200 dark:border-red-800 rounded-lg p-4">
              <h4 className="text-xs font-bold text-red-600 dark:text-red-400 uppercase mb-1">🎣 Hook (First 5 Seconds)</h4>
              <p className="text-gray-800 dark:text-gray-200 font-medium">{result.hook}</p>
            </div>
          )}

          {/* Intro */}
          {result.intro && (
            <div className="bg-yellow-50 dark:bg-yellow-900/20 border border-yellow-200 dark:border-yellow-800 rounded-lg p-4">
              <h4 className="text-xs font-bold text-yellow-700 dark:text-yellow-400 uppercase mb-1">🎬 Intro (30 sec)</h4>
              <p className="text-gray-700 dark:text-gray-300">{result.intro}</p>
            </div>
          )}

          {/* Segments */}
          <div className="space-y-3">
            <h3 className="text-sm font-semibold text-gray-700 dark:text-gray-300 uppercase">Script Segments</h3>
            {result.segments.map((seg, idx) => (
              <div key={idx} className="bg-white dark:bg-gray-800 border border-gray-200 dark:border-gray-700 rounded-lg overflow-hidden">
                <button
                  onClick={() => setExpandedSegment(expandedSegment === idx ? null : idx)}
                  className="w-full flex items-center justify-between p-4 hover:bg-gray-50 dark:hover:bg-gray-750 transition"
                >
                  <div className="flex items-center gap-3">
                    <span className="flex items-center justify-center w-8 h-8 rounded-full bg-indigo-100 dark:bg-indigo-900/30 text-indigo-600 dark:text-indigo-400 text-sm font-bold">{idx + 1}</span>
                    <div className="text-left">
                      <p className="font-medium text-gray-900 dark:text-white">{seg.title}</p>
                      <p className="text-xs text-gray-500">{seg.timestamp} · ~{seg.duration_estimate}</p>
                    </div>
                  </div>
                  <PlayIcon className={`h-5 w-5 text-gray-400 transition-transform ${expandedSegment === idx ? 'rotate-90' : ''}`} />
                </button>
                {expandedSegment === idx && (
                  <div className="px-4 pb-4 space-y-3 border-t border-gray-100 dark:border-gray-700 pt-3">
                    <div>
                      <h5 className="text-xs font-semibold text-gray-500 uppercase mb-1">Script</h5>
                      <p className="text-gray-700 dark:text-gray-300 whitespace-pre-line leading-relaxed">{seg.script}</p>
                    </div>
                    {seg.visual_notes && (
                      <div className="bg-purple-50 dark:bg-purple-900/20 rounded-md p-3">
                        <h5 className="text-xs font-semibold text-purple-600 dark:text-purple-400 uppercase mb-1">📹 Visual Notes</h5>
                        <p className="text-sm text-purple-700 dark:text-purple-300">{seg.visual_notes}</p>
                      </div>
                    )}
                    <button
                      onClick={() => { navigator.clipboard.writeText(seg.script); toast.success('Segment copied!'); }}
                      className="text-xs text-indigo-600 hover:text-indigo-700 flex items-center gap-1"
                    >
                      <ClipboardDocumentIcon className="h-3 w-3" /> Copy segment
                    </button>
                  </div>
                )}
              </div>
            ))}
          </div>

          {/* Outro */}
          {result.outro && (
            <div className="bg-green-50 dark:bg-green-900/20 border border-green-200 dark:border-green-800 rounded-lg p-4">
              <h4 className="text-xs font-bold text-green-700 dark:text-green-400 uppercase mb-1">🎯 Outro & CTA</h4>
              <p className="text-gray-700 dark:text-gray-300">{result.outro}</p>
            </div>
          )}

          {/* Description & Tags */}
          {result.description && (
            <div className="bg-gray-50 dark:bg-gray-800 rounded-lg p-4">
              <div className="flex items-center justify-between mb-2">
                <h4 className="text-sm font-semibold text-gray-700 dark:text-gray-300">YouTube Description</h4>
                <button
                  onClick={() => { navigator.clipboard.writeText(result.description); toast.success('Description copied!'); }}
                  className="text-xs text-indigo-600 hover:text-indigo-700 flex items-center gap-1"
                >
                  <ClipboardDocumentIcon className="h-3 w-3" /> Copy
                </button>
              </div>
              <p className="text-sm text-gray-600 dark:text-gray-400 whitespace-pre-line">{result.description}</p>
              {result.tags?.length > 0 && (
                <div className="flex flex-wrap gap-1 mt-3">
                  {result.tags.map((tag, i) => (
                    <span key={i} className="px-2 py-0.5 bg-gray-200 dark:bg-gray-700 text-gray-600 dark:text-gray-300 rounded text-xs">{tag}</span>
                  ))}
                </div>
              )}
            </div>
          )}
        </div>
      )}
    </div>
  );
};

export default YouTubeScriptWriter;
