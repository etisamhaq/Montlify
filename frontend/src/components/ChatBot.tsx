import React, { useState, useRef, useEffect, useCallback } from 'react';
import { useNavigate } from 'react-router-dom';
import { motion, AnimatePresence } from 'framer-motion';
import {
  ChatBubbleLeftRightIcon,
  XMarkIcon,
  PaperAirplaneIcon,
  SparklesIcon,
  ArrowTopRightOnSquareIcon,
  LockClosedIcon,
} from '@heroicons/react/24/outline';
import {
  ChatBubbleLeftRightIcon as ChatBubbleLeftRightSolidIcon,
} from '@heroicons/react/24/solid';
import { useAuthStore } from '../store/authStore';
import { chatbotService, ChatMessage, RecommendedTool } from '../services/chatbot';

const WELCOME_MESSAGE: ChatMessage = {
  id: 'welcome',
  role: 'assistant',
  content: "Hi! 👋 I'm the Montlify Assistant. Tell me what you'd like to create or accomplish, and I'll find the perfect AI tool for you!",
  recommended_tools: [],
  timestamp: new Date(),
};

const QUICK_SUGGESTIONS = [
  '✍️ Write a blog post',
  '📧 Create an email',
  '📝 Paraphrase text',
  '🎓 Help with essay',
  '🔍 Check grammar',
  '📱 Social media post',
];

let messageIdCounter = 0;
const generateId = () => `msg-${Date.now()}-${++messageIdCounter}`;

const ChatBot: React.FC = () => {
  const { isAuthenticated, user } = useAuthStore();
  const navigate = useNavigate();

  const [isOpen, setIsOpen] = useState(false);
  const [messages, setMessages] = useState<ChatMessage[]>([WELCOME_MESSAGE]);
  const [inputValue, setInputValue] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [hasUnread, setHasUnread] = useState(false);

  const messagesEndRef = useRef<HTMLDivElement>(null);
  const inputRef = useRef<HTMLInputElement>(null);

  // Don't render if not authenticated
  if (!isAuthenticated) return null;

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  const getConversationHistory = () => {
    return messages
      .filter((m) => m.id !== 'welcome')
      .map((m) => ({ role: m.role, content: m.content }));
  };

  const sendMessage = async (text: string) => {
    if (!text.trim() || isLoading) return;

    const userMessage: ChatMessage = {
      id: generateId(),
      role: 'user',
      content: text.trim(),
      timestamp: new Date(),
    };

    setMessages((prev) => [...prev, userMessage]);
    setInputValue('');
    setIsLoading(true);

    try {
      const history = getConversationHistory();
      const response = await chatbotService.sendMessage(text.trim(), history);

      const botMessage: ChatMessage = {
        id: generateId(),
        role: 'assistant',
        content: response.message,
        recommended_tools: response.recommended_tools,
        timestamp: new Date(),
      };

      setMessages((prev) => [...prev, botMessage]);

      if (!isOpen) {
        setHasUnread(true);
      }
    } catch (error) {
      const errorMessage: ChatMessage = {
        id: generateId(),
        role: 'assistant',
        content: "Sorry, I'm having trouble right now. Please try again in a moment!",
        timestamp: new Date(),
      };
      setMessages((prev) => [...prev, errorMessage]);
    } finally {
      setIsLoading(false);
    }
  };

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    sendMessage(inputValue);
  };

  const handleToolClick = (tool: RecommendedTool) => {
    navigate(tool.url);
    setIsOpen(false);
  };

  const handleSuggestionClick = (suggestion: string) => {
    // Remove emoji prefix
    const text = suggestion.replace(/^[^\w]*/, '').trim();
    sendMessage(text);
  };

  const toggleChat = () => {
    setIsOpen((prev) => !prev);
    if (!isOpen) {
      setHasUnread(false);
    }
  };

  return (
    <>
      {/* Chat Window */}
      <AnimatePresence>
        {isOpen && (
          <motion.div
            initial={{ opacity: 0, y: 20, scale: 0.95 }}
            animate={{ opacity: 1, y: 0, scale: 1 }}
            exit={{ opacity: 0, y: 20, scale: 0.95 }}
            transition={{ duration: 0.2 }}
            className="fixed bottom-24 right-6 z-50 w-[380px] max-h-[560px] bg-white dark:bg-gray-900 rounded-2xl shadow-2xl border border-gray-200 dark:border-gray-700 flex flex-col overflow-hidden"
          >
            {/* Header */}
            <div className="bg-gradient-to-r from-primary-600 to-primary-700 px-4 py-3 flex items-center justify-between flex-shrink-0">
              <div className="flex items-center gap-2">
                <div className="w-8 h-8 rounded-full bg-white/20 flex items-center justify-center">
                  <SparklesIcon className="w-5 h-5 text-white" />
                </div>
                <div>
                  <h3 className="text-white font-semibold text-sm">Montlify Assistant</h3>
                  <p className="text-primary-100 text-xs">AI Tool Finder</p>
                </div>
              </div>
              <button
                onClick={toggleChat}
                className="text-white/80 hover:text-white transition-colors p-1 rounded-lg hover:bg-white/10"
              >
                <XMarkIcon className="w-5 h-5" />
              </button>
            </div>

            {/* Messages */}
            <div className="flex-1 overflow-y-auto px-4 py-3 space-y-3 min-h-0">
              <MessageList
                messages={messages}
                isLoading={isLoading}
                onToolClick={handleToolClick}
                isPro={user?.is_pro || false}
              />

              {/* Quick Suggestions - show only when just welcome message */}
              {messages.length === 1 && (
                <div className="pt-2">
                  <p className="text-xs text-gray-500 dark:text-gray-400 mb-2">Quick suggestions:</p>
                  <div className="flex flex-wrap gap-1.5">
                    {QUICK_SUGGESTIONS.map((suggestion) => (
                      <button
                        key={suggestion}
                        onClick={() => handleSuggestionClick(suggestion)}
                        className="text-xs px-2.5 py-1.5 rounded-full bg-primary-50 dark:bg-primary-900/30 text-primary-700 dark:text-primary-300 hover:bg-primary-100 dark:hover:bg-primary-900/50 transition-colors border border-primary-200 dark:border-primary-800"
                      >
                        {suggestion}
                      </button>
                    ))}
                  </div>
                </div>
              )}

              <div ref={messagesEndRef} />
            </div>

            {/* Input */}
            <div className="border-t border-gray-200 dark:border-gray-700 px-4 py-3 flex-shrink-0">
              <form onSubmit={handleSubmit} className="flex gap-2">
                <input
                  ref={inputRef}
                  type="text"
                  value={inputValue}
                  onChange={(e) => setInputValue(e.target.value)}
                  placeholder="What do you want to create?"
                  disabled={isLoading}
                  className="flex-1 text-sm rounded-xl border border-gray-300 dark:border-gray-600 bg-gray-50 dark:bg-gray-800 px-3.5 py-2.5 text-gray-900 dark:text-white placeholder-gray-400 dark:placeholder-gray-500 focus:outline-none focus:ring-2 focus:ring-primary-500 focus:border-transparent disabled:opacity-50"
                  maxLength={500}
                />
                <button
                  type="submit"
                  disabled={!inputValue.trim() || isLoading}
                  className="p-2.5 rounded-xl bg-primary-600 text-white hover:bg-primary-700 disabled:opacity-40 disabled:cursor-not-allowed transition-colors flex-shrink-0"
                >
                  <PaperAirplaneIcon className="w-4 h-4" />
                </button>
              </form>
            </div>
          </motion.div>
        )}
      </AnimatePresence>

      {/* Floating Button */}
      <motion.button
        onClick={toggleChat}
        className="fixed bottom-6 right-6 z-50 w-14 h-14 rounded-full bg-gradient-to-r from-primary-600 to-primary-700 text-white shadow-lg hover:shadow-xl transition-all flex items-center justify-center group"
        whileHover={{ scale: 1.05 }}
        whileTap={{ scale: 0.95 }}
      >
        <AnimatePresence mode="wait">
          {isOpen ? (
            <motion.div
              key="close"
              initial={{ rotate: -90, opacity: 0 }}
              animate={{ rotate: 0, opacity: 1 }}
              exit={{ rotate: 90, opacity: 0 }}
              transition={{ duration: 0.15 }}
            >
              <XMarkIcon className="w-6 h-6" />
            </motion.div>
          ) : (
            <motion.div
              key="chat"
              initial={{ rotate: 90, opacity: 0 }}
              animate={{ rotate: 0, opacity: 1 }}
              exit={{ rotate: -90, opacity: 0 }}
              transition={{ duration: 0.15 }}
            >
              <ChatBubbleLeftRightSolidIcon className="w-6 h-6" />
            </motion.div>
          )}
        </AnimatePresence>

        {/* Unread Badge */}
        {hasUnread && !isOpen && (
          <motion.span
            initial={{ scale: 0 }}
            animate={{ scale: 1 }}
            className="absolute -top-1 -right-1 w-4 h-4 bg-red-500 rounded-full border-2 border-white dark:border-gray-900"
          />
        )}

        {/* Pulse ring when closed */}
        {!isOpen && (
          <span className="absolute inset-0 rounded-full bg-primary-400 animate-ping opacity-20" />
        )}
      </motion.button>
    </>
  );
};


/* ─── Message List Sub-component ─── */

interface MessageListProps {
  messages: ChatMessage[];
  isLoading: boolean;
  onToolClick: (tool: RecommendedTool) => void;
  isPro: boolean;
}

const MessageList: React.FC<MessageListProps> = ({ messages, isLoading, onToolClick, isPro }) => {
  const messagesEndRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, isLoading]);

  return (
    <>
      {messages.map((msg) => (
        <MessageBubble
          key={msg.id}
          message={msg}
          onToolClick={onToolClick}
          isPro={isPro}
        />
      ))}

      {/* Typing indicator */}
      {isLoading && (
        <div className="flex items-start gap-2">
          <div className="w-7 h-7 rounded-full bg-primary-100 dark:bg-primary-900 flex items-center justify-center flex-shrink-0">
            <SparklesIcon className="w-4 h-4 text-primary-600 dark:text-primary-400" />
          </div>
          <div className="bg-gray-100 dark:bg-gray-800 rounded-2xl rounded-tl-md px-4 py-3">
            <div className="flex gap-1">
              <span className="w-2 h-2 bg-gray-400 dark:bg-gray-500 rounded-full animate-bounce" style={{ animationDelay: '0ms' }} />
              <span className="w-2 h-2 bg-gray-400 dark:bg-gray-500 rounded-full animate-bounce" style={{ animationDelay: '150ms' }} />
              <span className="w-2 h-2 bg-gray-400 dark:bg-gray-500 rounded-full animate-bounce" style={{ animationDelay: '300ms' }} />
            </div>
          </div>
        </div>
      )}

      <div ref={messagesEndRef} />
    </>
  );
};


/* ─── Message Bubble Sub-component ─── */

interface MessageBubbleProps {
  message: ChatMessage;
  onToolClick: (tool: RecommendedTool) => void;
  isPro: boolean;
}

const MessageBubble: React.FC<MessageBubbleProps> = ({ message, onToolClick, isPro }) => {
  const isUser = message.role === 'user';

  return (
    <div className={`flex items-start gap-2 ${isUser ? 'flex-row-reverse' : ''}`}>
      {/* Avatar */}
      {!isUser && (
        <div className="w-7 h-7 rounded-full bg-primary-100 dark:bg-primary-900 flex items-center justify-center flex-shrink-0">
          <SparklesIcon className="w-4 h-4 text-primary-600 dark:text-primary-400" />
        </div>
      )}

      <div className={`max-w-[85%] ${isUser ? 'ml-auto' : ''}`}>
        {/* Text bubble */}
        <div
          className={`rounded-2xl px-3.5 py-2.5 text-sm leading-relaxed ${
            isUser
              ? 'bg-primary-600 text-white rounded-tr-md'
              : 'bg-gray-100 dark:bg-gray-800 text-gray-900 dark:text-gray-100 rounded-tl-md'
          }`}
        >
          {message.content}
        </div>

        {/* Tool Cards */}
        {message.recommended_tools && message.recommended_tools.length > 0 && (
          <div className="mt-2 space-y-1.5">
            {message.recommended_tools.map((tool) => (
              <ToolRecommendationCard
                key={tool.slug}
                tool={tool}
                onClick={() => onToolClick(tool)}
                isPro={isPro}
              />
            ))}
          </div>
        )}
      </div>
    </div>
  );
};


/* ─── Tool Recommendation Card Sub-component ─── */

interface ToolRecommendationCardProps {
  tool: RecommendedTool;
  onClick: () => void;
  isPro: boolean;
}

const categoryColors: Record<string, string> = {
  writing: 'bg-blue-50 dark:bg-blue-900/20 border-blue-200 dark:border-blue-800',
  education: 'bg-purple-50 dark:bg-purple-900/20 border-purple-200 dark:border-purple-800',
  seo: 'bg-green-50 dark:bg-green-900/20 border-green-200 dark:border-green-800',
  utility: 'bg-orange-50 dark:bg-orange-900/20 border-orange-200 dark:border-orange-800',
};

const categoryIconColors: Record<string, string> = {
  writing: 'text-blue-600 dark:text-blue-400',
  education: 'text-purple-600 dark:text-purple-400',
  seo: 'text-green-600 dark:text-green-400',
  utility: 'text-orange-600 dark:text-orange-400',
};

const ToolRecommendationCard: React.FC<ToolRecommendationCardProps> = ({ tool, onClick, isPro }) => {
  const cardColor = categoryColors[tool.category] || categoryColors.writing;
  const iconColor = categoryIconColors[tool.category] || categoryIconColors.writing;
  const isLocked = tool.is_premium && !isPro;

  return (
    <button
      onClick={onClick}
      className={`w-full text-left rounded-xl border p-3 transition-all hover:shadow-md hover:-translate-y-0.5 ${cardColor}`}
    >
      <div className="flex items-start justify-between gap-2">
        <div className="flex-1 min-w-0">
          <div className="flex items-center gap-1.5">
            <SparklesIcon className={`w-4 h-4 flex-shrink-0 ${iconColor}`} />
            <span className="text-sm font-semibold text-gray-900 dark:text-white truncate">
              {tool.name}
            </span>
            {tool.is_premium && (
              <span className="text-[10px] font-medium px-1.5 py-0.5 rounded-full bg-yellow-100 dark:bg-yellow-900/50 text-yellow-700 dark:text-yellow-300 flex-shrink-0">
                PRO
              </span>
            )}
          </div>
          <p className="text-xs text-gray-600 dark:text-gray-400 mt-0.5 line-clamp-2">
            {tool.description}
          </p>
        </div>
        <div className="flex-shrink-0 mt-0.5">
          {isLocked ? (
            <LockClosedIcon className="w-4 h-4 text-gray-400" />
          ) : (
            <ArrowTopRightOnSquareIcon className={`w-4 h-4 ${iconColor}`} />
          )}
        </div>
      </div>
    </button>
  );
};

export default ChatBot;
