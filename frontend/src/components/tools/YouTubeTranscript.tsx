import React, { useState, useRef, useEffect } from 'react';
import { toast } from 'react-hot-toast';
import { apiClient } from '../../services/api';
import { 
  PlayCircleIcon,
  LinkIcon,
  DocumentTextIcon,
  SparklesIcon,
  ChatBubbleLeftRightIcon,
  ClockIcon,
  LanguageIcon,
  PaperAirplaneIcon,
  ArrowPathIcon,
  CheckCircleIcon,
  XMarkIcon,
  ChevronDownIcon,
  ChevronUpIcon
} from '@heroicons/react/24/outline';
import { motion, AnimatePresence } from 'framer-motion';

interface YouTubeTranscriptProps {
  tool: any;
  isProcessing: boolean;
  setIsProcessing: (value: boolean) => void;
}

interface YouTubeSession {
  id: string;
  youtube_url: string;
  video_id: string;
  title: string;
  channel: string;
  duration: number | null;
  formatted_duration: string;
  transcript: string;
  language: string;
  is_generated: boolean;
  summary: string;
  key_points: string[];
  chat_history: ChatMessage[];
  created_at: string;
  updated_at: string;
}

interface ChatMessage {
  role: 'user' | 'assistant';
  content: string;
  timestamp: string;
}

const YouTubeTranscript: React.FC<YouTubeTranscriptProps> = ({ tool, isProcessing, setIsProcessing }) => {
  const [youtubeUrl, setYoutubeUrl] = useState('');
  const [activeTab, setActiveTab] = useState<'summary' | 'keypoints' | 'chat'>('summary');
  const [currentSession, setCurrentSession] = useState<YouTubeSession | null>(null);
  const [sessions, setSessions] = useState<YouTubeSession[]>([]);
  const [chatInput, setChatInput] = useState('');
  const [isChatting, setIsChatting] = useState(false);
  const [showTranscript, setShowTranscript] = useState(false);
  const [isLoading, setIsLoading] = useState(false);
  const chatContainerRef = useRef<HTMLDivElement>(null);

  // Load sessions on mount (only if user is authenticated)
  useEffect(() => {
    // Only load sessions if user might be authenticated
    // The API will return empty array or error if not authenticated
    loadSessions();
  }, []);

  // Scroll to bottom when chat updates
  useEffect(() => {
    if (chatContainerRef.current && activeTab === 'chat') {
      chatContainerRef.current.scrollTop = chatContainerRef.current.scrollHeight;
    }
  }, [currentSession?.chat_history, activeTab]);

  const loadSessions = async () => {
    try {
      const response = await apiClient.get<any>('/tools/youtube-transcript/sessions/');
      // Handle paginated response from Django REST Framework
      if (response && response.results !== undefined) {
        // It's a paginated response
        setSessions(Array.isArray(response.results) ? response.results : []);
      } else if (Array.isArray(response)) {
        // Direct array response
        setSessions(response);
      } else {
        console.warn('Unexpected response format:', response);
        setSessions([]);
      }
    } catch (error) {
      console.error('Failed to load sessions:', error);
      setSessions([]); // Set empty array on error
    }
  };

  const isValidYouTubeUrl = (url: string): boolean => {
    const patterns = [
      /^(https?:\/\/)?(www\.)?(youtube\.com\/watch\?v=|youtu\.be\/|youtube\.com\/embed\/|youtube\.com\/v\/|youtube\.com\/shorts\/)[\w-]+/,
      /^[\w-]{11}$/ // Just video ID
    ];
    return patterns.some(pattern => pattern.test(url));
  };

  const handleProcessVideo = async () => {
    if (!youtubeUrl.trim()) {
      toast.error('Please enter a YouTube URL');
      return;
    }

    if (!isValidYouTubeUrl(youtubeUrl)) {
      toast.error('Please enter a valid YouTube URL');
      return;
    }

    setIsLoading(true);
    setIsProcessing(true);

    try {
      const response = await apiClient.post<{ result: YouTubeSession }>('/tools/youtube-transcript/', {
        youtube_url: youtubeUrl
      });

      if (response.result) {
        setCurrentSession(response.result);
        setSessions(prev => {
          // Ensure prev is an array
          const prevArray = Array.isArray(prev) ? prev : [];
          return [response.result, ...prevArray];
        });
        setYoutubeUrl('');
        toast.success('Video transcript extracted successfully!');
      }
    } catch (error: any) {
      console.error('Error processing video:', error);
      const errorMessage = error.response?.data?.error || 'Failed to process video';
      toast.error(errorMessage);
    } finally {
      setIsLoading(false);
      setIsProcessing(false);
    }
  };

  const handleChat = async () => {
    if (!currentSession || !chatInput.trim()) {
      return;
    }

    setIsChatting(true);
    const question = chatInput.trim();
    setChatInput('');

    try {
      const response = await apiClient.post<{ result: any }>('/tools/youtube-transcript/chat/', {
        session_id: currentSession.id,
        question: question
      });

      if (response.result) {
        // Update the current session with new chat history
        setCurrentSession(prev => ({
          ...prev!,
          chat_history: response.result.chat_history
        }));
      }
    } catch (error: any) {
      console.error('Chat error:', error);
      toast.error('Failed to send message');
      setChatInput(question); // Restore the input
    } finally {
      setIsChatting(false);
    }
  };

  const handleKeyPress = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      if (activeTab === 'chat') {
        handleChat();
      } else {
        handleProcessVideo();
      }
    }
  };

  const selectSession = (session: YouTubeSession) => {
    setCurrentSession(session);
    setActiveTab('summary');
  };

  const formatDuration = (seconds: number | null): string => {
    if (!seconds) return 'Unknown';
    const hours = Math.floor(seconds / 3600);
    const minutes = Math.floor((seconds % 3600) / 60);
    const secs = Math.floor(seconds % 60);
    
    if (hours > 0) {
      return `${hours}:${minutes.toString().padStart(2, '0')}:${secs.toString().padStart(2, '0')}`;
    }
    return `${minutes}:${secs.toString().padStart(2, '0')}`;
  };

  return (
    <div className="max-w-6xl mx-auto p-6">
      {/* Header */}
      <div className="text-center mb-8">
        <div className="inline-flex items-center justify-center w-16 h-16 bg-gradient-to-br from-red-500 to-pink-600 rounded-2xl mb-4">
          <PlayCircleIcon className="w-8 h-8 text-white" />
        </div>
        <h1 className="text-3xl font-bold text-gray-900 dark:text-white mb-2">
          YouTube Transcript & Summary
        </h1>
        <p className="text-gray-600 dark:text-gray-300 max-w-2xl mx-auto">
          Extract transcripts from YouTube videos and get AI-powered summaries, key points, and chat about the content
        </p>
      </div>

      {/* Input Section */}
      <div className="bg-white dark:bg-gray-800 rounded-xl shadow-lg p-6 mb-6">
        <div className="flex flex-col sm:flex-row gap-4">
          <div className="flex-1">
            <div className="relative">
              <LinkIcon className="absolute left-3 top-1/2 transform -translate-y-1/2 w-5 h-5 text-gray-400" />
              <input
                type="text"
                value={youtubeUrl}
                onChange={(e) => setYoutubeUrl(e.target.value)}
                onKeyPress={handleKeyPress}
                placeholder="Enter YouTube URL or Video ID (e.g., https://youtube.com/watch?v=...)"
                className="w-full pl-10 pr-4 py-3 border border-gray-300 dark:border-gray-600 rounded-lg focus:ring-2 focus:ring-red-500 focus:border-transparent dark:bg-gray-700 dark:text-white"
                disabled={isLoading}
              />
            </div>
          </div>
          <button
            onClick={handleProcessVideo}
            disabled={isLoading || !youtubeUrl.trim()}
            className="px-6 py-3 bg-gradient-to-r from-red-500 to-pink-600 text-white rounded-lg hover:from-red-600 hover:to-pink-700 disabled:opacity-50 disabled:cursor-not-allowed transition-all duration-200 flex items-center gap-2"
          >
            {isLoading ? (
              <>
                <ArrowPathIcon className="w-5 h-5 animate-spin" />
                Processing...
              </>
            ) : (
              <>
                <PlayCircleIcon className="w-5 h-5" />
                Extract Transcript
              </>
            )}
          </button>
        </div>
      </div>

      {/* Main Content Area */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Sessions List */}
        <div className="lg:col-span-1">
          <div className="bg-white dark:bg-gray-800 rounded-xl shadow-lg p-4">
            <h3 className="text-lg font-semibold text-gray-900 dark:text-white mb-4">
              Recent Videos
            </h3>
            <div className="space-y-2 max-h-96 overflow-y-auto">
              {!sessions || sessions.length === 0 ? (
                <p className="text-gray-500 dark:text-gray-400 text-center py-4">
                  No videos processed yet
                </p>
              ) : (
                Array.isArray(sessions) && sessions.map((session) => (
                  <motion.div
                    key={session.id}
                    whileHover={{ scale: 1.02 }}
                    onClick={() => selectSession(session)}
                    className={`p-3 rounded-lg cursor-pointer transition-colors ${
                      currentSession?.id === session.id
                        ? 'bg-red-50 dark:bg-red-900/20 border border-red-200 dark:border-red-800'
                        : 'hover:bg-gray-50 dark:hover:bg-gray-700'
                    }`}
                  >
                    <h4 className="font-medium text-gray-900 dark:text-white text-sm line-clamp-2">
                      {session.title}
                    </h4>
                    <div className="flex items-center gap-2 mt-1 text-xs text-gray-500 dark:text-gray-400">
                      <ClockIcon className="w-3 h-3" />
                      {session.formatted_duration}
                      {session.is_generated && (
                        <span className="px-1.5 py-0.5 bg-yellow-100 dark:bg-yellow-900/30 text-yellow-700 dark:text-yellow-400 rounded text-xs">
                          Auto
                        </span>
                      )}
                    </div>
                  </motion.div>
                ))
              )}
            </div>
          </div>
        </div>

        {/* Content Area */}
        <div className="lg:col-span-2">
          {currentSession ? (
            <div className="bg-white dark:bg-gray-800 rounded-xl shadow-lg overflow-hidden">
              {/* Video Info */}
              <div className="p-6 border-b border-gray-200 dark:border-gray-700">
                <h2 className="text-xl font-bold text-gray-900 dark:text-white mb-2">
                  {currentSession.title}
                </h2>
                <div className="flex flex-wrap items-center gap-4 text-sm text-gray-600 dark:text-gray-400">
                  <div className="flex items-center gap-1">
                    <ClockIcon className="w-4 h-4" />
                    {currentSession.formatted_duration}
                  </div>
                  <div className="flex items-center gap-1">
                    <LanguageIcon className="w-4 h-4" />
                    {currentSession.language.toUpperCase()}
                  </div>
                  {currentSession.is_generated && (
                    <span className="px-2 py-1 bg-yellow-100 dark:bg-yellow-900/30 text-yellow-700 dark:text-yellow-400 rounded text-xs">
                      Auto-generated transcript
                    </span>
                  )}
                  <a
                    href={currentSession.youtube_url}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="text-red-500 hover:text-red-600 flex items-center gap-1"
                  >
                    <LinkIcon className="w-4 h-4" />
                    Watch on YouTube
                  </a>
                </div>
              </div>

              {/* Tabs */}
              <div className="flex border-b border-gray-200 dark:border-gray-700">
                <button
                  onClick={() => setActiveTab('summary')}
                  className={`flex-1 px-4 py-3 text-sm font-medium transition-colors ${
                    activeTab === 'summary'
                      ? 'text-red-600 border-b-2 border-red-600 bg-red-50 dark:bg-red-900/20'
                      : 'text-gray-600 dark:text-gray-400 hover:text-gray-900 dark:hover:text-white'
                  }`}
                >
                  <div className="flex items-center justify-center gap-2">
                    <DocumentTextIcon className="w-4 h-4" />
                    Summary
                  </div>
                </button>
                <button
                  onClick={() => setActiveTab('keypoints')}
                  className={`flex-1 px-4 py-3 text-sm font-medium transition-colors ${
                    activeTab === 'keypoints'
                      ? 'text-red-600 border-b-2 border-red-600 bg-red-50 dark:bg-red-900/20'
                      : 'text-gray-600 dark:text-gray-400 hover:text-gray-900 dark:hover:text-white'
                  }`}
                >
                  <div className="flex items-center justify-center gap-2">
                    <SparklesIcon className="w-4 h-4" />
                    Key Points
                  </div>
                </button>
                <button
                  onClick={() => setActiveTab('chat')}
                  className={`flex-1 px-4 py-3 text-sm font-medium transition-colors ${
                    activeTab === 'chat'
                      ? 'text-red-600 border-b-2 border-red-600 bg-red-50 dark:bg-red-900/20'
                      : 'text-gray-600 dark:text-gray-400 hover:text-gray-900 dark:hover:text-white'
                  }`}
                >
                  <div className="flex items-center justify-center gap-2">
                    <ChatBubbleLeftRightIcon className="w-4 h-4" />
                    Chat
                  </div>
                </button>
              </div>

              {/* Tab Content */}
              <div className="p-6">
                <AnimatePresence mode="wait">
                  {activeTab === 'summary' && (
                    <motion.div
                      key="summary"
                      initial={{ opacity: 0, y: 10 }}
                      animate={{ opacity: 1, y: 0 }}
                      exit={{ opacity: 0, y: -10 }}
                      className="space-y-4"
                    >
                      <div className="prose prose-gray dark:prose-invert max-w-none">
                        <p className="whitespace-pre-wrap">{currentSession.summary}</p>
                      </div>
                      
                      {/* Show/Hide Transcript */}
                      <div className="mt-6 pt-6 border-t border-gray-200 dark:border-gray-700">
                        <button
                          onClick={() => setShowTranscript(!showTranscript)}
                          className="flex items-center gap-2 text-sm text-gray-600 dark:text-gray-400 hover:text-gray-900 dark:hover:text-white"
                        >
                          {showTranscript ? (
                            <ChevronUpIcon className="w-4 h-4" />
                          ) : (
                            <ChevronDownIcon className="w-4 h-4" />
                          )}
                          {showTranscript ? 'Hide' : 'Show'} Full Transcript
                        </button>
                        {showTranscript && (
                          <div className="mt-4 p-4 bg-gray-50 dark:bg-gray-900 rounded-lg max-h-96 overflow-y-auto">
                            <pre className="text-sm text-gray-700 dark:text-gray-300 whitespace-pre-wrap">
                              {currentSession.transcript}
                            </pre>
                          </div>
                        )}
                      </div>
                    </motion.div>
                  )}

                  {activeTab === 'keypoints' && (
                    <motion.div
                      key="keypoints"
                      initial={{ opacity: 0, y: 10 }}
                      animate={{ opacity: 1, y: 0 }}
                      exit={{ opacity: 0, y: -10 }}
                      className="space-y-3"
                    >
                      {currentSession.key_points.map((point, index) => (
                        <div
                          key={index}
                          className="flex items-start gap-3 p-3 bg-gray-50 dark:bg-gray-900 rounded-lg"
                        >
                          <CheckCircleIcon className="w-5 h-5 text-green-500 flex-shrink-0 mt-0.5" />
                          <p className="text-gray-700 dark:text-gray-300">{point}</p>
                        </div>
                      ))}
                    </motion.div>
                  )}

                  {activeTab === 'chat' && (
                    <motion.div
                      key="chat"
                      initial={{ opacity: 0, y: 10 }}
                      animate={{ opacity: 1, y: 0 }}
                      exit={{ opacity: 0, y: -10 }}
                      className="flex flex-col h-[500px]"
                    >
                      {/* Chat Messages */}
                      <div
                        ref={chatContainerRef}
                        className="flex-1 overflow-y-auto space-y-4 mb-4 pr-2"
                      >
                        {currentSession.chat_history.length === 0 ? (
                          <div className="text-center py-8 text-gray-500 dark:text-gray-400">
                            <ChatBubbleLeftRightIcon className="w-12 h-12 mx-auto mb-3 opacity-50" />
                            <p>Ask questions about the video content</p>
                          </div>
                        ) : (
                          currentSession.chat_history.map((message, index) => (
                            <div
                              key={index}
                              className={`flex ${
                                message.role === 'user' ? 'justify-end' : 'justify-start'
                              }`}
                            >
                              <div
                                className={`max-w-[80%] p-3 rounded-lg ${
                                  message.role === 'user'
                                    ? 'bg-red-500 text-white'
                                    : 'bg-gray-100 dark:bg-gray-700 text-gray-900 dark:text-white'
                                }`}
                              >
                                <p className="whitespace-pre-wrap">{message.content}</p>
                              </div>
                            </div>
                          ))
                        )}
                      </div>

                      {/* Chat Input */}
                      <div className="flex gap-2 pt-4 border-t border-gray-200 dark:border-gray-700">
                        <input
                          type="text"
                          value={chatInput}
                          onChange={(e) => setChatInput(e.target.value)}
                          onKeyPress={handleKeyPress}
                          placeholder="Ask about the video..."
                          className="flex-1 px-4 py-2 border border-gray-300 dark:border-gray-600 rounded-lg focus:ring-2 focus:ring-red-500 focus:border-transparent dark:bg-gray-700 dark:text-white"
                          disabled={isChatting}
                        />
                        <button
                          onClick={handleChat}
                          disabled={isChatting || !chatInput.trim()}
                          className="px-4 py-2 bg-red-500 text-white rounded-lg hover:bg-red-600 disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
                        >
                          {isChatting ? (
                            <ArrowPathIcon className="w-5 h-5 animate-spin" />
                          ) : (
                            <PaperAirplaneIcon className="w-5 h-5" />
                          )}
                        </button>
                      </div>
                    </motion.div>
                  )}
                </AnimatePresence>
              </div>
            </div>
          ) : (
            <div className="bg-white dark:bg-gray-800 rounded-xl shadow-lg p-12 text-center">
              <PlayCircleIcon className="w-16 h-16 text-gray-400 mx-auto mb-4" />
              <h3 className="text-xl font-semibold text-gray-900 dark:text-white mb-2">
                No Video Selected
              </h3>
              <p className="text-gray-600 dark:text-gray-400">
                Enter a YouTube URL above to extract the transcript and start analyzing
              </p>
            </div>
          )}
        </div>
      </div>
    </div>
  );
};

export default YouTubeTranscript;