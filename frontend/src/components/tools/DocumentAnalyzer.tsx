import React, { useState } from 'react';
import { toast } from 'react-hot-toast';
import { apiClient } from '../../services/api';
import {
  ClipboardDocumentIcon,
  ArrowPathIcon,
  DocumentMagnifyingGlassIcon,
  ChevronDownIcon,
  ChevronUpIcon,
  TagIcon,
  CheckCircleIcon,
  QuestionMarkCircleIcon,
} from '@heroicons/react/24/outline';

interface DocumentAnalyzerProps {
  tool: any;
  isProcessing: boolean;
  setIsProcessing: (value: boolean) => void;
}

const analysisTypes = [
  { value: 'comprehensive', label: 'Comprehensive', desc: 'Full analysis: summary, themes, entities, action items' },
  { value: 'summary', label: 'Summary Only', desc: 'Quick summary with key findings' },
  { value: 'qa', label: 'Q&A', desc: 'Ask specific questions about the text' },
  { value: 'entities', label: 'Entity Extraction', desc: 'People, orgs, dates, locations' },
  { value: 'action_items', label: 'Action Items', desc: 'Extract tasks and action items' },
];

interface AnalysisResult {
  summary: string;
  key_findings: { finding: string; evidence: string }[];
  themes: string[];
  entities: { people: string[]; organizations: string[]; dates: string[]; locations: string[] };
  statistics: { word_count: number; sentence_count: number; reading_level: string; estimated_read_time: string };
  action_items: { action: string; priority: string }[];
  sentiment: string;
  qa_answers: { question: string; answer: string }[];
}

const DocumentAnalyzer: React.FC<DocumentAnalyzerProps> = ({ tool, isProcessing, setIsProcessing }) => {
  const [text, setText] = useState('');
  const [analysisType, setAnalysisType] = useState('comprehensive');
  const [questions, setQuestions] = useState('');
  const [result, setResult] = useState<AnalysisResult | null>(null);
  const [expandedSections, setExpandedSections] = useState<Set<string>>(new Set(['summary', 'key_findings']));

  const toggleSection = (section: string) => {
    setExpandedSections(prev => {
      const next = new Set(prev);
      next.has(section) ? next.delete(section) : next.add(section);
      return next;
    });
  };

  const handleAnalyze = async () => {
    if (!text.trim()) return toast.error('Please paste your document text');
    if (text.trim().length < 50) return toast.error('Please provide at least 50 characters of text');
    if (analysisType === 'qa' && !questions.trim()) return toast.error('Please enter at least one question for Q&A mode');
    setIsProcessing(true);
    try {
      const response = await apiClient.post<{ result: AnalysisResult; processing_time: number }>(
        '/tools/document-analyzer/',
        { text, analysis_type: analysisType, questions: questions || undefined }
      );
      setResult(response.result);
      setExpandedSections(new Set(['summary', 'key_findings']));
      toast.success(`Analysis complete in ${response.processing_time?.toFixed(1)}s!`);
    } catch (error: any) {
      toast.error(error.response?.data?.error || 'Failed to analyze document');
    } finally {
      setIsProcessing(false);
    }
  };

  const copyResult = () => {
    if (!result) return;
    const parts = [
      result.summary ? `SUMMARY\n${result.summary}` : '',
      result.key_findings?.length ? `\nKEY FINDINGS\n${result.key_findings.map((f, i) => `${i+1}. ${f.finding}\n   Evidence: ${f.evidence}`).join('\n')}` : '',
      result.themes?.length ? `\nTHEMES: ${result.themes.join(', ')}` : '',
      result.action_items?.length ? `\nACTION ITEMS\n${result.action_items.map(a => `• [${a.priority}] ${a.action}`).join('\n')}` : '',
      result.qa_answers?.length ? `\nQ&A\n${result.qa_answers.map(qa => `Q: ${qa.question}\nA: ${qa.answer}`).join('\n\n')}` : '',
    ].filter(Boolean).join('\n');
    navigator.clipboard.writeText(parts);
    toast.success('Analysis copied!');
  };

  const wordCount = text.trim().split(/\s+/).filter(Boolean).length;
  const priorityColor = (p: string) => {
    switch (p?.toLowerCase()) {
      case 'high': return 'text-red-600 dark:text-red-400 bg-red-50 dark:bg-red-900/20';
      case 'medium': return 'text-yellow-600 dark:text-yellow-400 bg-yellow-50 dark:bg-yellow-900/20';
      default: return 'text-green-600 dark:text-green-400 bg-green-50 dark:bg-green-900/20';
    }
  };

  const SectionHeader: React.FC<{ id: string; title: string; count?: number; icon: React.ReactNode }> = ({ id, title, count, icon }) => (
    <button
      onClick={() => toggleSection(id)}
      className="w-full flex items-center justify-between py-3 px-4 bg-gray-50 dark:bg-gray-800 rounded-lg hover:bg-gray-100 dark:hover:bg-gray-700 transition"
    >
      <span className="flex items-center gap-2 text-sm font-semibold text-gray-900 dark:text-white">
        {icon} {title} {count !== undefined && <span className="text-gray-400 font-normal">({count})</span>}
      </span>
      {expandedSections.has(id) ? <ChevronUpIcon className="h-4 w-4 text-gray-400" /> : <ChevronDownIcon className="h-4 w-4 text-gray-400" />}
    </button>
  );

  return (
    <div className="space-y-6">
      {/* Input */}
      <div className="space-y-4">
        <div>
          <div className="flex items-center justify-between mb-1">
            <label className="block text-sm font-medium text-gray-700 dark:text-gray-300">Paste Your Document Text *</label>
            <span className={`text-xs ${wordCount > 0 ? 'text-gray-500' : 'text-gray-400'}`}>{wordCount.toLocaleString()} words</span>
          </div>
          <textarea
            value={text}
            onChange={(e) => setText(e.target.value)}
            placeholder="Paste your document, article, report, contract, or any text you want to analyze..."
            className="input w-full h-48 resize-y font-mono text-sm"
            maxLength={50000}
          />
        </div>

        <div>
          <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">Analysis Type</label>
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-2">
            {analysisTypes.map(at => (
              <button
                key={at.value}
                onClick={() => setAnalysisType(at.value)}
                className={`p-3 rounded-lg border text-left transition ${
                  analysisType === at.value
                    ? 'border-indigo-500 bg-indigo-50 dark:bg-indigo-900/20 ring-2 ring-indigo-500'
                    : 'border-gray-200 dark:border-gray-700 hover:border-gray-300 dark:hover:border-gray-600'
                }`}
              >
                <p className="font-medium text-sm text-gray-900 dark:text-white">{at.label}</p>
                <p className="text-xs text-gray-500 mt-0.5">{at.desc}</p>
              </button>
            ))}
          </div>
        </div>

        {(analysisType === 'qa' || analysisType === 'comprehensive') && (
          <div>
            <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
              Questions {analysisType === 'qa' ? '*' : <span className="text-gray-400">(optional)</span>}
            </label>
            <textarea
              value={questions}
              onChange={(e) => setQuestions(e.target.value)}
              placeholder="Enter questions about the text, one per line:&#10;What is the main argument?&#10;Who are the key stakeholders?&#10;What risks are mentioned?"
              className="input w-full h-24 resize-none"
            />
          </div>
        )}

        <button
          onClick={handleAnalyze}
          disabled={isProcessing || !text.trim() || text.trim().length < 50}
          className="btn btn-primary w-full flex items-center justify-center gap-2"
        >
          {isProcessing ? (
            <><ArrowPathIcon className="h-5 w-5 animate-spin" /> Analyzing Document...</>
          ) : (
            <><DocumentMagnifyingGlassIcon className="h-5 w-5" /> Analyze Document</>
          )}
        </button>
      </div>

      {/* Output */}
      {result && (
        <div className="space-y-4 border-t border-gray-200 dark:border-gray-700 pt-6">
          <div className="flex items-center justify-between">
            <h3 className="text-lg font-semibold text-gray-900 dark:text-white">Analysis Results</h3>
            <button onClick={copyResult} className="btn btn-secondary text-sm flex items-center gap-1">
              <ClipboardDocumentIcon className="h-4 w-4" /> Copy All
            </button>
          </div>

          {/* Statistics Bar */}
          {result.statistics && (
            <div className="flex flex-wrap gap-3 text-xs">
              {result.statistics.word_count && (
                <span className="px-2 py-1 rounded-full bg-gray-100 dark:bg-gray-800 text-gray-600 dark:text-gray-300">
                  📝 {result.statistics.word_count.toLocaleString()} words
                </span>
              )}
              {result.statistics.reading_level && (
                <span className="px-2 py-1 rounded-full bg-gray-100 dark:bg-gray-800 text-gray-600 dark:text-gray-300">
                  📊 {result.statistics.reading_level}
                </span>
              )}
              {result.statistics.estimated_read_time && (
                <span className="px-2 py-1 rounded-full bg-gray-100 dark:bg-gray-800 text-gray-600 dark:text-gray-300">
                  ⏱️ {result.statistics.estimated_read_time}
                </span>
              )}
              {result.sentiment && (
                <span className="px-2 py-1 rounded-full bg-gray-100 dark:bg-gray-800 text-gray-600 dark:text-gray-300">
                  💬 {result.sentiment}
                </span>
              )}
            </div>
          )}

          {/* Summary */}
          {result.summary && (
            <div>
              <SectionHeader id="summary" title="Summary" icon="📋" />
              {expandedSections.has('summary') && (
                <div className="mt-2 p-4 bg-blue-50 dark:bg-blue-900/20 rounded-lg">
                  <p className="text-sm text-gray-700 dark:text-gray-300 whitespace-pre-line leading-relaxed">{result.summary}</p>
                </div>
              )}
            </div>
          )}

          {/* Key Findings */}
          {result.key_findings?.length > 0 && (
            <div>
              <SectionHeader id="key_findings" title="Key Findings" count={result.key_findings.length} icon="🔍" />
              {expandedSections.has('key_findings') && (
                <div className="mt-2 space-y-2">
                  {result.key_findings.map((f, i) => (
                    <div key={i} className="p-3 bg-white dark:bg-gray-800 border border-gray-200 dark:border-gray-700 rounded-lg">
                      <p className="text-sm font-medium text-gray-900 dark:text-white">{f.finding}</p>
                      {f.evidence && <p className="text-xs text-gray-500 mt-1 italic">"{f.evidence}"</p>}
                    </div>
                  ))}
                </div>
              )}
            </div>
          )}

          {/* Themes */}
          {result.themes?.length > 0 && (
            <div>
              <SectionHeader id="themes" title="Themes" count={result.themes.length} icon={<TagIcon className="h-4 w-4" />} />
              {expandedSections.has('themes') && (
                <div className="mt-2 flex flex-wrap gap-2">
                  {result.themes.map((t, i) => (
                    <span key={i} className="px-3 py-1 text-sm bg-indigo-100 text-indigo-700 dark:bg-indigo-900/30 dark:text-indigo-300 rounded-full">{t}</span>
                  ))}
                </div>
              )}
            </div>
          )}

          {/* Entities */}
          {result.entities && Object.values(result.entities).some(arr => arr?.length > 0) && (
            <div>
              <SectionHeader id="entities" title="Entities" icon="🏷️" />
              {expandedSections.has('entities') && (
                <div className="mt-2 grid grid-cols-1 sm:grid-cols-2 gap-3">
                  {result.entities.people?.length > 0 && (
                    <div className="p-3 bg-orange-50 dark:bg-orange-900/20 rounded-lg">
                      <p className="text-xs font-semibold text-orange-700 dark:text-orange-300 mb-1">👤 People</p>
                      <p className="text-sm text-gray-700 dark:text-gray-300">{result.entities.people.join(', ')}</p>
                    </div>
                  )}
                  {result.entities.organizations?.length > 0 && (
                    <div className="p-3 bg-green-50 dark:bg-green-900/20 rounded-lg">
                      <p className="text-xs font-semibold text-green-700 dark:text-green-300 mb-1">🏢 Organizations</p>
                      <p className="text-sm text-gray-700 dark:text-gray-300">{result.entities.organizations.join(', ')}</p>
                    </div>
                  )}
                  {result.entities.dates?.length > 0 && (
                    <div className="p-3 bg-blue-50 dark:bg-blue-900/20 rounded-lg">
                      <p className="text-xs font-semibold text-blue-700 dark:text-blue-300 mb-1">📅 Dates</p>
                      <p className="text-sm text-gray-700 dark:text-gray-300">{result.entities.dates.join(', ')}</p>
                    </div>
                  )}
                  {result.entities.locations?.length > 0 && (
                    <div className="p-3 bg-purple-50 dark:bg-purple-900/20 rounded-lg">
                      <p className="text-xs font-semibold text-purple-700 dark:text-purple-300 mb-1">📍 Locations</p>
                      <p className="text-sm text-gray-700 dark:text-gray-300">{result.entities.locations.join(', ')}</p>
                    </div>
                  )}
                </div>
              )}
            </div>
          )}

          {/* Action Items */}
          {result.action_items?.length > 0 && (
            <div>
              <SectionHeader id="action_items" title="Action Items" count={result.action_items.length} icon={<CheckCircleIcon className="h-4 w-4" />} />
              {expandedSections.has('action_items') && (
                <div className="mt-2 space-y-2">
                  {result.action_items.map((a, i) => (
                    <div key={i} className="flex items-start gap-2 p-3 bg-white dark:bg-gray-800 border border-gray-200 dark:border-gray-700 rounded-lg">
                      <span className={`text-xs font-bold px-2 py-0.5 rounded ${priorityColor(a.priority)}`}>{a.priority?.toUpperCase()}</span>
                      <p className="text-sm text-gray-700 dark:text-gray-300">{a.action}</p>
                    </div>
                  ))}
                </div>
              )}
            </div>
          )}

          {/* Q&A Answers */}
          {result.qa_answers?.length > 0 && (
            <div>
              <SectionHeader id="qa" title="Q&A Answers" count={result.qa_answers.length} icon={<QuestionMarkCircleIcon className="h-4 w-4" />} />
              {expandedSections.has('qa') && (
                <div className="mt-2 space-y-3">
                  {result.qa_answers.map((qa, i) => (
                    <div key={i} className="p-4 bg-white dark:bg-gray-800 border border-gray-200 dark:border-gray-700 rounded-lg">
                      <p className="text-sm font-medium text-indigo-700 dark:text-indigo-300 mb-2">Q: {qa.question}</p>
                      <p className="text-sm text-gray-700 dark:text-gray-300 whitespace-pre-line">{qa.answer}</p>
                    </div>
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

export default DocumentAnalyzer;
