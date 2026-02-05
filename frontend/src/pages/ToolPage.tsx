import React, { useState } from 'react';
import { useParams, Navigate } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import { motion } from 'framer-motion';
import { apiClient } from '../services/api';
import LoadingScreen from '../components/LoadingScreen';
import { ArrowLeftIcon } from '@heroicons/react/24/outline';
import { Link } from 'react-router-dom';

// Tool-specific components
import ParaphraseTool from '../components/tools/ParaphraseTool';
import GrammarCheckTool from '../components/tools/GrammarCheckTool';
import EssayGeneratorTool from '../components/tools/EssayGeneratorTool';
import TextSummarizer from '../components/tools/TextSummarizer';
import PlagiarismCheckTool from '../components/tools/PlagiarismCheckTool';
import WritingImproverTool from '../components/tools/WritingImproverTool';
import OutlineGeneratorTool from '../components/tools/OutlineGeneratorTool';
import TranslatorTool from '../components/tools/TranslatorTool';
import TitleGeneratorTool from '../components/tools/TitleGeneratorTool';
import ToneAnalyzerTool from '../components/tools/ToneAnalyzerTool';
import CitationGenerator from '../components/tools/CitationGenerator';
import FlashcardCreator from '../components/tools/FlashcardCreator';
import QuizGeneratorTool from '../components/tools/QuizGeneratorTool';
import ResearchAssistant from '../components/tools/ResearchAssistant';
import MetaDescriptionGenerator from '../components/tools/MetaDescriptionGenerator';
import ContentCalendarTool from '../components/tools/ContentCalendarTool';
import CourseOutlineCreator from '../components/tools/CourseOutlineCreator';
import VisiSenseAI from '../components/tools/VisiSenseAI';
import VideoDownloader from '../components/tools/VideoDownloader';
import VideoChat from '../components/tools/VideoChat';
import ImageComparison from '../components/tools/ImageComparison';
import LinkedInPostOptimizer from '../components/tools/LinkedInPostOptimizer';
import ExternalToolRedirect from '../components/tools/ExternalToolRedirect';

interface Tool {
  id: string;
  name: string;
  slug: string;
  description: string;
  category: string;
  icon: string;
  is_premium: boolean;
  is_implemented: boolean;
  usage_count: number;
}

const toolComponents: { [key: string]: React.ComponentType<any> } = {
  'paraphrase': ParaphraseTool,
  'grammar-check': GrammarCheckTool,
  'essay-generator': EssayGeneratorTool,
  'summarizer': TextSummarizer,
  'plagiarism-check': PlagiarismCheckTool,
  'writing-improver': WritingImproverTool,
  'outline-generator': OutlineGeneratorTool,
  'translator': TranslatorTool,
  'title-generator': TitleGeneratorTool,
  'tone-analyzer': ToneAnalyzerTool,
  'citation-generator': CitationGenerator,
  'flashcard-creator': FlashcardCreator,
  'quiz-generator': QuizGeneratorTool,
  'research-assistant': ResearchAssistant,
  'meta-description-generator': MetaDescriptionGenerator,
  'content-calendar': ContentCalendarTool,
  'course-outline-creator': CourseOutlineCreator,
  'visisense-ai': VisiSenseAI,
  'video-downloader': VideoDownloader,
  'video-chat': VideoChat,
  'image-comparison': ImageComparison,
  'linkedin-post-optimizer': LinkedInPostOptimizer,
  'prepza': () => <ExternalToolRedirect externalUrl="https://prepza.onrender.com/" />,
  'logiforge': () => <ExternalToolRedirect externalUrl="https://logiforge-frontend.onrender.com/" />,
};

const ToolPage: React.FC = () => {
  const { slug } = useParams<{ slug: string }>();
  const [isProcessing, setIsProcessing] = useState(false);

  const { data: tool, isLoading, error } = useQuery<Tool>({
    queryKey: ['tool', slug],
    queryFn: async () => {
      // First try to get from the tools list (since detail endpoint has issues)
      const toolsResponse = await apiClient.get('/tools/');
      const foundTool = (toolsResponse as any).results?.find((t: any) => t.slug === slug);
      if (foundTool) {
        return foundTool as Tool;
      }
      throw new Error('Tool not found');
    },
    enabled: !!slug,
  });

  if (isLoading) {
    return <LoadingScreen />;
  }

  if (error || !tool) {
    return <Navigate to="/tools" replace />;
  }

  const ToolComponent = toolComponents[tool.slug];

  if (!ToolComponent || !tool.is_implemented) {
    // Show coming soon for unimplemented tools
    return (
      <div className="mx-auto max-w-4xl px-4 sm:px-6 lg:px-8 py-8">
        <Link
          to="/tools"
          className="inline-flex items-center text-sm text-gray-500 hover:text-gray-700 dark:text-gray-400 dark:hover:text-gray-200 mb-6"
        >
          <ArrowLeftIcon className="h-4 w-4 mr-1" />
          Back to Tools
        </Link>

        <div className="card">
          <h1 className="text-3xl font-bold text-gray-900 dark:text-white mb-4">
            {tool.name}
          </h1>
          <p className="text-gray-600 dark:text-gray-400 mb-8">
            {tool.description}
          </p>

          <div className="bg-yellow-50 dark:bg-yellow-900/20 border border-yellow-200 dark:border-yellow-800 rounded-lg p-4">
            <p className="text-yellow-800 dark:text-yellow-200">
              This tool is currently being implemented. Please check back soon!
            </p>
          </div>
        </div>
      </div>
    );
  }

  return (
    <motion.div
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.5 }}
      className="mx-auto max-w-4xl px-4 sm:px-6 lg:px-8 py-8"
    >
      <Link
        to="/tools"
        className="inline-flex items-center text-sm text-gray-500 hover:text-gray-700 dark:text-gray-400 dark:hover:text-gray-200 mb-6"
      >
        <ArrowLeftIcon className="h-4 w-4 mr-1" />
        Back to Tools
      </Link>

      <ToolComponent tool={tool} isProcessing={isProcessing} setIsProcessing={setIsProcessing} />
    </motion.div>
  );
};

export default ToolPage;