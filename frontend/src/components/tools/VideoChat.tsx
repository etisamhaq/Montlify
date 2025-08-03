import React, { useState, useRef } from 'react';
import { toast } from 'react-hot-toast';
import { apiClient } from '../../services/api';
import { 
  VideoCameraIcon, 
  ChatBubbleLeftRightIcon,
  ArrowUpTrayIcon,
  ArrowPathIcon,
  DocumentTextIcon,
  ClockIcon,
  TrashIcon,
  PaperAirplaneIcon,
  XMarkIcon
} from '@heroicons/react/24/outline';
import { motion, AnimatePresence } from 'framer-motion';

interface VideoChatProps {
  tool: any;
  isProcessing: boolean;
  setIsProcessing: (value: boolean) => void;
}

interface VideoSession {
  id: string;
  video_filename: string;
  video_size: number;
  video_duration: number | null;
  transcript: string;
  language: string;
  chat_history: ChatMessage[];
  created_at: string;
  updated_at: string;
}

interface ChatMessage {
  role: 'user' | 'assistant';
  content: string;
  timestamp: string;
}

const VideoChat: React.FC<VideoChatProps> = ({ tool, isProcessing, setIsProcessing }) => {
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [whisperModel, setWhisperModel] = useState('whisper-large-v3-turbo');
  const [currentSession, setCurrentSession] = useState<VideoSession | null>(null);
  const [sessions, setSessions] = useState<VideoSession[]>([]);
  const [chatInput, setChatInput] = useState('');
  const [isUploading, setIsUploading] = useState(false);
  const [isChatting, setIsChatting] = useState(false);
  const [showTranscript, setShowTranscript] = useState(false);
  const fileInputRef = useRef<HTMLInputElement>(null);
  const chatContainerRef = useRef<HTMLDivElement>(null);

  // Load sessions on mount
  React.useEffect(() => {
    loadSessions();
  }, []);

  // Scroll to bottom when chat updates
  React.useEffect(() => {
    if (chatContainerRef.current) {
      chatContainerRef.current.scrollTop = chatContainerRef.current.scrollHeight;
    }
  }, [currentSession?.chat_history]);

  const loadSessions = async () => {
    try {
      const response = await apiClient.get<VideoSession[]>('/tools/video-chat/sessions/');
      setSessions(response);
    } catch (error) {
      console.error('Failed to load sessions:', error);
    }
  };

  const handleFileSelect = (event: React.ChangeEvent<HTMLInputElement>) => {
    const file = event.target.files?.[0];
    if (file) {
      // Validate file type
      const allowedTypes = ['video/mp4', 'video/quicktime', 'video/x-msvideo', 'video/x-matroska', 'video/webm'];
      if (!allowedTypes.includes(file.type) && !file.name.match(/\.(mp4|mov|avi|mkv|webm|m4v|flv|wmv|mpg|mpeg)$/i)) {
        toast.error('Please select a valid video file');
        return;
      }

      // Validate file size (100MB)
      if (file.size > 100 * 1024 * 1024) {
        toast.error('File size must be less than 100MB');
        return;
      }

      setSelectedFile(file);
    }
  };

  const handleUpload = async () => {
    if (!selectedFile) {
      toast.error('Please select a video file');
      return;
    }

    setIsUploading(true);
    setIsProcessing(true);

    const formData = new FormData();
    formData.append('video', selectedFile);
    formData.append('whisper_model', whisperModel);

    try {
      const response = await apiClient.post<{
        result: VideoSession;
        usage_id: string;
        processing_time: number;
      }>('/tools/video-chat/upload/', formData, {
        headers: {
          'Content-Type': 'multipart/form-data',
        },
      });

      if (response.result) {
        setCurrentSession(response.result);
        setSessions([response.result, ...sessions]);
        setSelectedFile(null);
        if (fileInputRef.current) {
          fileInputRef.current.value = '';
        }
        toast.success('Video transcribed successfully! You can now chat about it.');
      }
    } catch (error: any) {
      toast.error(error.response?.data?.error || 'Failed to upload and transcribe video');
    } finally {
      setIsUploading(false);
      setIsProcessing(false);
    }
  };

  const handleSendMessage = async () => {
    if (!chatInput.trim() || !currentSession) {
      return;
    }

    const message = chatInput.trim();
    setChatInput('');
    setIsChatting(true);

    try {
      const response = await apiClient.post<{
        result: {
          response: string;
          session_id: string;
          chat_history: ChatMessage[];
        };
        processing_time: number;
      }>('/tools/video-chat/chat/', {
        session_id: currentSession.id,
        question: message,
      });

      if (response.result) {
        // Update current session with new chat history
        setCurrentSession({
          ...currentSession,
          chat_history: response.result.chat_history,
        });
      }
    } catch (error: any) {
      toast.error(error.response?.data?.error || 'Failed to send message');
      // Add the user message back to input if failed
      setChatInput(message);
    } finally {
      setIsChatting(false);
    }
  };

  const handleKeyPress = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSendMessage();
    }
  };

  const formatFileSize = (bytes: number) => {
    if (bytes < 1024) return bytes + ' B';
    if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + ' KB';
    return (bytes / (1024 * 1024)).toFixed(1) + ' MB';
  };

  const formatDuration = (seconds: number | null) => {
    if (!seconds) return 'N/A';
    const mins = Math.floor(seconds / 60);
    const secs = Math.floor(seconds % 60);
    return `${mins}:${secs.toString().padStart(2, '0')}`;
  };

  const formatDate = (dateString: string) => {
    return new Date(dateString).toLocaleString();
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

      {/* Upload Section */}
      {!currentSession && (
        <div className="card">
          <h2 className="text-xl font-semibold text-gray-900 dark:text-white mb-4">
            Upload Video
          </h2>
          
          <div className="space-y-4">
            <div>
              <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
                Select Video File
              </label>
              <div className="flex items-center justify-center w-full">
                <label className="flex flex-col items-center justify-center w-full h-64 border-2 border-gray-300 border-dashed rounded-lg cursor-pointer bg-gray-50 dark:hover:bg-gray-800 dark:bg-gray-900 hover:bg-gray-100 dark:border-gray-600 dark:hover:border-gray-500">
                  <div className="flex flex-col items-center justify-center pt-5 pb-6">
                    <ArrowUpTrayIcon className="w-10 h-10 mb-3 text-gray-400" />
                    <p className="mb-2 text-sm text-gray-500 dark:text-gray-400">
                      <span className="font-semibold">Click to upload</span> or drag and drop
                    </p>
                    <p className="text-xs text-gray-500 dark:text-gray-400">
                      MP4, MOV, AVI, MKV, WebM (MAX. 100MB)
                    </p>
                  </div>
                  <input
                    ref={fileInputRef}
                    type="file"
                    className="hidden"
                    accept="video/*,.mp4,.mov,.avi,.mkv,.webm,.m4v,.flv,.wmv,.mpg,.mpeg"
                    onChange={handleFileSelect}
                  />
                </label>
              </div>
              
              {selectedFile && (
                <div className="mt-4 p-4 bg-gray-50 dark:bg-gray-800 rounded-lg">
                  <div className="flex items-center justify-between">
                    <div className="flex items-center space-x-3">
                      <VideoCameraIcon className="h-8 w-8 text-gray-400" />
                      <div>
                        <p className="text-sm font-medium text-gray-900 dark:text-white">
                          {selectedFile.name}
                        </p>
                        <p className="text-sm text-gray-500 dark:text-gray-400">
                          {formatFileSize(selectedFile.size)}
                        </p>
                      </div>
                    </div>
                    <button
                      onClick={() => {
                        setSelectedFile(null);
                        if (fileInputRef.current) {
                          fileInputRef.current.value = '';
                        }
                      }}
                      className="text-gray-400 hover:text-gray-500"
                    >
                      <XMarkIcon className="h-5 w-5" />
                    </button>
                  </div>
                </div>
              )}
            </div>

            <div>
              <label htmlFor="whisper-model" className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
                Transcription Model
              </label>
              <select
                id="whisper-model"
                className="input"
                value={whisperModel}
                onChange={(e) => setWhisperModel(e.target.value)}
              >
                <option value="whisper-large-v3-turbo">Whisper Large v3 Turbo (Faster)</option>
                <option value="whisper-large-v3">Whisper Large v3 (More Accurate)</option>
              </select>
            </div>

            <button
              onClick={handleUpload}
              disabled={!selectedFile || isUploading}
              className="btn btn-primary w-full"
            >
              {isUploading ? (
                <>
                  <ArrowPathIcon className="h-5 w-5 mr-2 animate-spin" />
                  Transcribing Video...
                </>
              ) : (
                <>
                  <VideoCameraIcon className="h-5 w-5 mr-2" />
                  Upload and Transcribe
                </>
              )}
            </button>
          </div>
        </div>
      )}

      {/* Current Session */}
      {currentSession && (
        <div className="space-y-4">
          {/* Video Info */}
          <div className="card">
            <div className="flex items-start justify-between">
              <div className="flex items-start space-x-4">
                <VideoCameraIcon className="h-8 w-8 text-gray-400 flex-shrink-0" />
                <div>
                  <h3 className="text-lg font-semibold text-gray-900 dark:text-white">
                    {currentSession.video_filename}
                  </h3>
                  <div className="mt-1 flex items-center space-x-4 text-sm text-gray-500 dark:text-gray-400">
                    <span>{formatFileSize(currentSession.video_size)}</span>
                    <span>•</span>
                    <span>{formatDuration(currentSession.video_duration)}</span>
                    <span>•</span>
                    <span>Language: {currentSession.language.toUpperCase()}</span>
                  </div>
                </div>
              </div>
              <button
                onClick={() => setCurrentSession(null)}
                className="text-gray-400 hover:text-gray-500"
              >
                <XMarkIcon className="h-5 w-5" />
              </button>
            </div>

            {/* Transcript Toggle */}
            <div className="mt-4">
              <button
                onClick={() => setShowTranscript(!showTranscript)}
                className="text-sm text-primary-600 hover:text-primary-700 dark:text-primary-400 dark:hover:text-primary-300 flex items-center"
              >
                <DocumentTextIcon className="h-4 w-4 mr-1" />
                {showTranscript ? 'Hide' : 'Show'} Transcript
              </button>
              
              {showTranscript && (
                <div className="mt-2 p-4 bg-gray-50 dark:bg-gray-800 rounded-lg max-h-48 overflow-y-auto">
                  <p className="text-sm text-gray-700 dark:text-gray-300 whitespace-pre-wrap">
                    {currentSession.transcript}
                  </p>
                </div>
              )}
            </div>
          </div>

          {/* Chat Interface */}
          <div className="card">
            <h3 className="text-lg font-semibold text-gray-900 dark:text-white mb-4 flex items-center">
              <ChatBubbleLeftRightIcon className="h-5 w-5 mr-2" />
              Chat about this video
            </h3>

            {/* Chat Messages */}
            <div
              ref={chatContainerRef}
              className="h-96 overflow-y-auto mb-4 space-y-4 p-4 bg-gray-50 dark:bg-gray-800 rounded-lg"
            >
              {currentSession.chat_history.length === 0 ? (
                <div className="text-center text-gray-500 dark:text-gray-400">
                  <ChatBubbleLeftRightIcon className="h-12 w-12 mx-auto mb-2 opacity-50" />
                  <p>Ask any question about the video content!</p>
                </div>
              ) : (
                <AnimatePresence>
                  {currentSession.chat_history.map((message, index) => (
                    <motion.div
                      key={index}
                      initial={{ opacity: 0, y: 20 }}
                      animate={{ opacity: 1, y: 0 }}
                      exit={{ opacity: 0, y: -20 }}
                      className={`flex ${message.role === 'user' ? 'justify-end' : 'justify-start'}`}
                    >
                      <div
                        className={`max-w-xs lg:max-w-md px-4 py-2 rounded-lg ${
                          message.role === 'user'
                            ? 'bg-primary-600 text-white'
                            : 'bg-white dark:bg-gray-700 text-gray-900 dark:text-white'
                        }`}
                      >
                        <p className="text-sm">{message.content}</p>
                        <p className={`text-xs mt-1 ${
                          message.role === 'user' ? 'text-primary-200' : 'text-gray-500 dark:text-gray-400'
                        }`}>
                          {new Date(message.timestamp).toLocaleTimeString()}
                        </p>
                      </div>
                    </motion.div>
                  ))}
                </AnimatePresence>
              )}
              
              {isChatting && (
                <div className="flex justify-start">
                  <div className="bg-white dark:bg-gray-700 px-4 py-2 rounded-lg">
                    <div className="flex space-x-2">
                      <div className="w-2 h-2 bg-gray-400 rounded-full animate-bounce" style={{ animationDelay: '0ms' }}></div>
                      <div className="w-2 h-2 bg-gray-400 rounded-full animate-bounce" style={{ animationDelay: '150ms' }}></div>
                      <div className="w-2 h-2 bg-gray-400 rounded-full animate-bounce" style={{ animationDelay: '300ms' }}></div>
                    </div>
                  </div>
                </div>
              )}
            </div>

            {/* Chat Input */}
            <div className="flex space-x-2">
              <input
                type="text"
                className="input flex-1"
                placeholder="Ask about the video..."
                value={chatInput}
                onChange={(e) => setChatInput(e.target.value)}
                onKeyPress={handleKeyPress}
                disabled={isChatting}
              />
              <button
                onClick={handleSendMessage}
                disabled={!chatInput.trim() || isChatting}
                className="btn btn-primary"
              >
                <PaperAirplaneIcon className="h-5 w-5" />
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Previous Sessions */}
      {sessions.length > 0 && !currentSession && (
        <div className="card">
          <h3 className="text-lg font-semibold text-gray-900 dark:text-white mb-4">
            Previous Sessions
          </h3>
          <div className="space-y-3">
            {sessions.map((session) => (
              <div
                key={session.id}
                className="p-4 bg-gray-50 dark:bg-gray-800 rounded-lg hover:bg-gray-100 dark:hover:bg-gray-700 cursor-pointer transition-colors"
                onClick={() => setCurrentSession(session)}
              >
                <div className="flex items-start justify-between">
                  <div className="flex items-start space-x-3">
                    <VideoCameraIcon className="h-6 w-6 text-gray-400 flex-shrink-0" />
                    <div>
                      <p className="text-sm font-medium text-gray-900 dark:text-white">
                        {session.video_filename}
                      </p>
                      <div className="mt-1 flex items-center space-x-3 text-xs text-gray-500 dark:text-gray-400">
                        <span>{formatFileSize(session.video_size)}</span>
                        <span>•</span>
                        <span>{session.chat_history.length} messages</span>
                        <span>•</span>
                        <span>{formatDate(session.created_at)}</span>
                      </div>
                    </div>
                  </div>
                  <ClockIcon className="h-5 w-5 text-gray-400" />
                </div>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
};

export default VideoChat;