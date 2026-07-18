/**
 * AssistantPane — the simple, non-agentic help chatbot inside the floating
 * widget. It answers questions about *using* Montlify (what it does, which tool
 * fits a task, how to create agents, etc.) and recommends the right tools via
 * the existing `/api/chatbot/` endpoint. Unlike the Montlify Agent, it does not
 * execute tools — it points the user to them.
 */

import React, { useEffect, useRef, useState } from 'react';
import { Link } from 'react-router-dom';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import { PaperAirplaneIcon, SparklesIcon, ArrowRightIcon } from '@heroicons/react/24/outline';
import { chatbotService, RecommendedTool } from '../services/chatbot';

interface Msg {
  role: 'user' | 'assistant';
  content: string;
  tools?: RecommendedTool[];
}

const SUGGESTIONS = [
  'What can Montlify do?',
  'I want to write a blog post',
  'How do I create an agent?',
  'Which tool helps with SEO?',
];

const AssistantPane: React.FC = () => {
  const [messages, setMessages] = useState<Msg[]>([]);
  const [draft, setDraft] = useState('');
  const [loading, setLoading] = useState(false);
  const endRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages.length, loading]);

  const send = async (text: string) => {
    const t = text.trim();
    if (!t || loading) return;
    const history = messages.map((m) => ({ role: m.role, content: m.content }));
    setMessages((m) => [...m, { role: 'user', content: t }]);
    setDraft('');
    setLoading(true);
    try {
      const res = await chatbotService.sendMessage(t, history);
      setMessages((m) => [
        ...m,
        { role: 'assistant', content: res.message, tools: res.recommended_tools || [] },
      ]);
    } catch {
      setMessages((m) => [
        ...m,
        { role: 'assistant', content: "Sorry, I couldn't reach the assistant right now. Please try again." },
      ]);
    } finally {
      setLoading(false);
    }
  };

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    send(draft);
  };

  return (
    <>
      <div className="flex-1 overflow-y-auto px-4 py-3 space-y-3 min-h-0">
        {messages.length === 0 && (
          <div className="text-center py-6">
            <div className="inline-flex items-center justify-center w-12 h-12 rounded-2xl bg-primary-100 dark:bg-primary-900 mb-3">
              <SparklesIcon className="w-6 h-6 text-primary-600 dark:text-primary-400" />
            </div>
            <h4 className="font-semibold text-gray-900 dark:text-white">Montlify Assistant</h4>
            <p className="mt-1 text-sm text-gray-500 dark:text-gray-400 px-2">
              Ask me anything about Montlify — I'll explain features and point you to the right tool or agent.
            </p>
            <div className="mt-4 grid grid-cols-1 gap-1.5 text-left">
              {SUGGESTIONS.map((s) => (
                <button
                  key={s}
                  type="button"
                  onClick={() => send(s)}
                  className="text-sm px-3 py-2 rounded-xl border border-gray-200 dark:border-gray-700 hover:border-primary-300 dark:hover:border-primary-700 hover:bg-primary-50/40 dark:hover:bg-primary-900/20 text-gray-700 dark:text-gray-300 transition-colors"
                >
                  {s}
                </button>
              ))}
            </div>
          </div>
        )}

        {messages.map((m, i) => {
          const isUser = m.role === 'user';
          return (
            <div key={i} className={`flex items-start gap-2 ${isUser ? 'flex-row-reverse' : ''}`}>
              {!isUser && (
                <div className="w-7 h-7 rounded-full bg-primary-100 dark:bg-primary-900 flex items-center justify-center flex-shrink-0">
                  <SparklesIcon className="w-4 h-4 text-primary-600 dark:text-primary-400" />
                </div>
              )}
              <div className={`min-w-0 max-w-[85%] ${isUser ? 'items-end' : ''}`}>
                <div
                  className={`rounded-2xl px-3.5 py-2 text-sm ${
                    isUser
                      ? 'bg-primary-600 text-white'
                      : 'bg-gray-100 dark:bg-gray-800 text-gray-900 dark:text-gray-100'
                  }`}
                >
                  <div className="prose prose-sm dark:prose-invert max-w-none prose-p:my-1 prose-headings:my-1 break-words">
                    <ReactMarkdown remarkPlugins={[remarkGfm]}>{m.content}</ReactMarkdown>
                  </div>
                </div>

                {m.tools && m.tools.length > 0 && (
                  <div className="mt-1.5 space-y-1.5">
                    {m.tools.map((t) => (
                      <Link
                        key={t.slug}
                        to={t.url || `/tools/${t.slug}`}
                        className="group flex items-center justify-between gap-2 rounded-xl border border-gray-200 dark:border-gray-700 bg-white dark:bg-gray-900 px-3 py-2 hover:border-primary-300 dark:hover:border-primary-700 transition-colors"
                      >
                        <div className="min-w-0">
                          <div className="text-sm font-medium text-gray-900 dark:text-white truncate">
                            {t.name}
                            {t.is_premium && (
                              <span className="ml-1 text-[10px] font-semibold text-amber-600">PRO</span>
                            )}
                          </div>
                          <div className="text-xs text-gray-500 dark:text-gray-400 truncate">{t.description}</div>
                        </div>
                        <ArrowRightIcon className="w-4 h-4 text-gray-400 group-hover:text-primary-600 flex-shrink-0" />
                      </Link>
                    ))}
                  </div>
                )}
              </div>
            </div>
          );
        })}

        {loading && (
          <div className="flex items-center gap-2 text-sm text-gray-500 dark:text-gray-400">
            <div className="w-7 h-7 rounded-full bg-primary-100 dark:bg-primary-900 flex items-center justify-center">
              <SparklesIcon className="w-4 h-4 text-primary-600 dark:text-primary-400" />
            </div>
            <span className="inline-flex gap-1">
              <span className="w-1.5 h-1.5 bg-gray-400 rounded-full animate-bounce" style={{ animationDelay: '0ms' }} />
              <span className="w-1.5 h-1.5 bg-gray-400 rounded-full animate-bounce" style={{ animationDelay: '120ms' }} />
              <span className="w-1.5 h-1.5 bg-gray-400 rounded-full animate-bounce" style={{ animationDelay: '240ms' }} />
            </span>
          </div>
        )}
        <div ref={endRef} />
      </div>

      <div className="border-t border-gray-200 dark:border-gray-700 px-4 py-3 flex-shrink-0">
        <form onSubmit={handleSubmit} className="flex gap-2 items-end">
          <textarea
            value={draft}
            onChange={(e) => setDraft(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === 'Enter' && !e.shiftKey) {
                e.preventDefault();
                handleSubmit(e);
              }
            }}
            placeholder="Ask about Montlify…"
            rows={1}
            className="flex-1 resize-none text-sm rounded-xl border border-gray-300 dark:border-gray-600 bg-gray-50 dark:bg-gray-800 px-3.5 py-2.5 text-gray-900 dark:text-white placeholder-gray-400 dark:placeholder-gray-500 focus:outline-none focus:ring-2 focus:ring-primary-500 focus:border-transparent max-h-32"
            maxLength={4000}
          />
          <button
            type="submit"
            disabled={!draft.trim() || loading}
            aria-label="Send message"
            className="p-2.5 rounded-xl bg-primary-600 text-white hover:bg-primary-700 disabled:opacity-40 disabled:cursor-not-allowed transition-colors flex-shrink-0"
          >
            <PaperAirplaneIcon className="w-4 h-4" />
          </button>
        </form>
      </div>
    </>
  );
};

export default AssistantPane;
