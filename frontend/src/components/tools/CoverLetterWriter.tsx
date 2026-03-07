import React, { useState } from 'react';
import { toast } from 'react-hot-toast';
import { apiClient } from '../../services/api';
import {
  ClipboardDocumentIcon,
  ArrowPathIcon,
  DocumentTextIcon,
  LightBulbIcon,
  CheckCircleIcon,
} from '@heroicons/react/24/outline';

interface CoverLetterWriterProps {
  tool: any;
  isProcessing: boolean;
  setIsProcessing: (value: boolean) => void;
}

const tones = [
  { value: 'professional', label: '💼 Professional' },
  { value: 'enthusiastic', label: '🔥 Enthusiastic' },
  { value: 'confident', label: '💪 Confident' },
  { value: 'humble', label: '🙏 Humble' },
  { value: 'creative', label: '🎨 Creative' },
];

interface CoverLetterResult {
  cover_letter: string;
  subject_line: string;
  key_strengths_highlighted: string[];
  customization_tips: string[];
  word_count: number;
}

const CoverLetterWriter: React.FC<CoverLetterWriterProps> = ({ tool, isProcessing, setIsProcessing }) => {
  const [jobTitle, setJobTitle] = useState('');
  const [companyName, setCompanyName] = useState('');
  const [experience, setExperience] = useState('');
  const [skills, setSkills] = useState('');
  const [jobDescription, setJobDescription] = useState('');
  const [tone, setTone] = useState('professional');
  const [result, setResult] = useState<CoverLetterResult | null>(null);

  const handleGenerate = async () => {
    if (!jobTitle.trim()) return toast.error('Please enter the job title');
    if (!companyName.trim()) return toast.error('Please enter the company name');
    if (!experience.trim()) return toast.error('Please describe your experience');
    setIsProcessing(true);
    try {
      const response = await apiClient.post<{ result: CoverLetterResult; processing_time: number }>(
        '/tools/cover-letter-writer/',
        { job_title: jobTitle, company_name: companyName, experience, skills, job_description: jobDescription, tone }
      );
      setResult(response.result);
      toast.success(`Cover letter generated in ${response.processing_time?.toFixed(1)}s!`);
    } catch (error: any) {
      toast.error(error.response?.data?.error || 'Failed to generate cover letter');
    } finally {
      setIsProcessing(false);
    }
  };

  const copyCoverLetter = () => {
    if (!result) return;
    navigator.clipboard.writeText(result.cover_letter);
    toast.success('Cover letter copied!');
  };

  return (
    <div className="space-y-6">
      {/* Input */}
      <div className="space-y-4">
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          <div>
            <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">Job Title *</label>
            <input
              type="text"
              value={jobTitle}
              onChange={(e) => setJobTitle(e.target.value)}
              placeholder="e.g., Senior Frontend Developer"
              className="input w-full"
            />
          </div>
          <div>
            <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">Company Name *</label>
            <input
              type="text"
              value={companyName}
              onChange={(e) => setCompanyName(e.target.value)}
              placeholder="e.g., Google"
              className="input w-full"
            />
          </div>
        </div>

        <div>
          <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">Your Experience *</label>
          <textarea
            value={experience}
            onChange={(e) => setExperience(e.target.value)}
            placeholder="Describe your relevant work experience (rough notes are fine)..."
            className="input w-full h-28 resize-none"
            maxLength={5000}
          />
        </div>

        <div>
          <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
            Key Skills <span className="text-gray-400">(optional)</span>
          </label>
          <input
            type="text"
            value={skills}
            onChange={(e) => setSkills(e.target.value)}
            placeholder="e.g., React, TypeScript, Team Leadership, Agile"
            className="input w-full"
          />
        </div>

        <div>
          <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
            Job Description <span className="text-gray-400">(optional — paste for tailored results)</span>
          </label>
          <textarea
            value={jobDescription}
            onChange={(e) => setJobDescription(e.target.value)}
            placeholder="Paste the job posting here to get a highly tailored cover letter..."
            className="input w-full h-24 resize-none"
            maxLength={5000}
          />
        </div>

        <div>
          <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">Tone</label>
          <div className="flex flex-wrap gap-2">
            {tones.map(t => (
              <button
                key={t.value}
                onClick={() => setTone(t.value)}
                className={`px-3 py-1.5 rounded-full text-sm font-medium transition ${
                  tone === t.value
                    ? 'bg-indigo-100 dark:bg-indigo-900/40 text-indigo-700 dark:text-indigo-300 ring-2 ring-indigo-500'
                    : 'bg-gray-100 dark:bg-gray-700 text-gray-600 dark:text-gray-400 hover:bg-gray-200 dark:hover:bg-gray-600'
                }`}
              >
                {t.label}
              </button>
            ))}
          </div>
        </div>

        <button
          onClick={handleGenerate}
          disabled={isProcessing || !jobTitle.trim() || !companyName.trim() || !experience.trim()}
          className="btn btn-primary w-full flex items-center justify-center gap-2"
        >
          {isProcessing ? (
            <><ArrowPathIcon className="h-5 w-5 animate-spin" /> Generating Cover Letter...</>
          ) : (
            <><DocumentTextIcon className="h-5 w-5" /> Generate Cover Letter</>
          )}
        </button>
      </div>

      {/* Output */}
      {result && (
        <div className="space-y-5 border-t border-gray-200 dark:border-gray-700 pt-6">
          {/* Subject Line */}
          {result.subject_line && (
            <div className="bg-blue-50 dark:bg-blue-900/20 rounded-lg p-4">
              <h4 className="text-xs font-semibold text-blue-700 dark:text-blue-300 uppercase mb-1">📧 Email Subject Line</h4>
              <p className="text-blue-800 dark:text-blue-200 font-medium">{result.subject_line}</p>
            </div>
          )}

          {/* Cover Letter */}
          <div className="bg-white dark:bg-gray-800 border border-gray-200 dark:border-gray-700 rounded-lg p-6">
            <div className="flex items-center justify-between mb-4">
              <h3 className="text-lg font-semibold text-gray-900 dark:text-white">Your Cover Letter</h3>
              <button onClick={copyCoverLetter} className="btn btn-outline flex items-center gap-1 text-sm">
                <ClipboardDocumentIcon className="h-4 w-4" /> Copy
              </button>
            </div>
            <div className="text-gray-700 dark:text-gray-300 whitespace-pre-line leading-relaxed">
              {result.cover_letter}
            </div>
            {result.word_count && (
              <p className="text-xs text-gray-400 mt-3">{result.word_count} words</p>
            )}
          </div>

          {/* Strengths & Tips */}
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {result.key_strengths_highlighted?.length > 0 && (
              <div className="bg-green-50 dark:bg-green-900/20 rounded-lg p-4">
                <h4 className="text-sm font-semibold text-green-700 dark:text-green-300 mb-2 flex items-center gap-1">
                  <CheckCircleIcon className="h-4 w-4" /> Key Strengths Highlighted
                </h4>
                <ul className="space-y-1">
                  {result.key_strengths_highlighted.map((s, i) => (
                    <li key={i} className="text-sm text-green-800 dark:text-green-200 flex items-start gap-1.5">
                      <span className="text-green-500 mt-0.5">✓</span> {s}
                    </li>
                  ))}
                </ul>
              </div>
            )}
            {result.customization_tips?.length > 0 && (
              <div className="bg-amber-50 dark:bg-amber-900/20 rounded-lg p-4">
                <h4 className="text-sm font-semibold text-amber-700 dark:text-amber-300 mb-2 flex items-center gap-1">
                  <LightBulbIcon className="h-4 w-4" /> Customization Tips
                </h4>
                <ul className="space-y-1">
                  {result.customization_tips.map((t, i) => (
                    <li key={i} className="text-sm text-amber-800 dark:text-amber-200">💡 {t}</li>
                  ))}
                </ul>
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
};

export default CoverLetterWriter;
