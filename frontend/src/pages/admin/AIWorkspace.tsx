import { useState, useRef, useEffect } from 'react';
import { useMutation } from '@tanstack/react-query';
import { motion, AnimatePresence } from 'framer-motion';
import {
  Send,
  Sparkles,
  BookOpen,
  Package,
  Brain,
  Loader2,
  CheckCircle,
  AlertCircle,
  Copy,
  Eye,
  RefreshCw,
  Zap,
  FileText,
  ArrowRight,
} from 'lucide-react';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import client from '@/api/client';
import SEO from '@/components/SEO';

// ─── Types ──────────────────────────────────────────────────────────────────

interface Message {
  id: string;
  role: 'user' | 'assistant';
  content: string;
  timestamp: Date;
  action?: {
    type: 'course_created' | 'bundle_created' | 'course_expanded' | 'bulk_generated';
    data?: any;
  };
}

interface ChatResponse {
  response: string;
  success: boolean;
  action?: string;
  data?: any;
  error?: string;
}

// ─── Example Prompts ────────────────────────────────────────────────────────

const EXAMPLE_PROMPTS = [
  {
    icon: BookOpen,
    label: 'Create Course',
    prompt: 'Create a comprehensive course about React Hooks for intermediate developers',
    color: 'from-teal-500 to-emerald-600',
  },
  {
    icon: Package,
    label: 'Create Bundle',
    prompt: 'Create a Python learning bundle with 5 courses covering basics to advanced topics',
    color: 'from-blue-500 to-indigo-600',
  },
  {
    icon: Zap,
    label: 'Expand Course',
    prompt: 'Expand course ID 42 to have at least 30 cards with more examples',
    color: 'from-amber-500 to-orange-600',
  },
  {
    icon: Brain,
    label: 'Bulk Generate',
    prompt: 'Generate 3 courses about web development: HTML, CSS, and JavaScript',
    color: 'from-purple-500 to-violet-600',
  },
];

// ─── Message Bubble ─────────────────────────────────────────────────────────

function MessageBubble({ message }: { message: Message }) {
  const isUser = message.role === 'user';

  return (
    <motion.div
      initial={{ opacity: 0, y: 10 }}
      animate={{ opacity: 1, y: 0 }}
      exit={{ opacity: 0, y: -10 }}
      className={`flex ${isUser ? 'justify-end' : 'justify-start'} mb-4`}
    >
      <div className={`max-w-[80%] ${isUser ? 'order-2' : 'order-1'}`}>
        {/* Avatar */}
        <div className={`flex items-start gap-3 ${isUser ? 'flex-row-reverse' : 'flex-row'}`}>
          <div
            className={`w-8 h-8 rounded-full flex items-center justify-center shrink-0 ${
              isUser
                ? 'bg-gradient-to-br from-teal-500 to-emerald-600'
                : 'bg-gradient-to-br from-purple-500 to-violet-600'
            }`}
          >
            {isUser ? (
              <span className="text-white text-sm font-bold">A</span>
            ) : (
              <Sparkles className="w-4 h-4 text-white" />
            )}
          </div>

          {/* Message Content */}
          <div className={`flex-1 ${isUser ? 'text-right' : 'text-left'}`}>
            <div
              className={`inline-block px-4 py-3 rounded-2xl ${
                isUser
                  ? 'bg-gradient-to-r from-teal-500 to-emerald-600 text-white'
                  : 'bg-white dark:bg-gray-800 text-gray-900 dark:text-white border border-gray-200 dark:border-gray-700'
              }`}
            >
              <p className="text-sm whitespace-pre-wrap break-words">{message.content}</p>
            </div>

            {/* Action Card */}
            {message.action && (
              <motion.div
                initial={{ opacity: 0, scale: 0.95 }}
                animate={{ opacity: 1, scale: 1 }}
                className="mt-3 p-4 rounded-xl bg-gradient-to-br from-green-50 to-emerald-50 dark:from-green-900/20 dark:to-emerald-900/20 border border-green-200 dark:border-green-800"
              >
                <div className="flex items-center gap-2 mb-2">
                  <CheckCircle className="w-4 h-4 text-green-600" />
                  <span className="text-sm font-semibold text-green-700 dark:text-green-400">
                    {message.action.type === 'course_created' && 'Course Created'}
                    {message.action.type === 'bundle_created' && 'Bundle Created'}
                    {message.action.type === 'course_expanded' && 'Course Expanded'}
                    {message.action.type === 'bulk_generated' && 'Bulk Generation Complete'}
                  </span>
                </div>
                {message.action.data && (
                  <div className="space-y-2">
                    {message.action.data.course_id && (
                      <p className="text-xs text-gray-600 dark:text-gray-400">
                        Course ID: {message.action.data.course_id}
                      </p>
                    )}
                    {message.action.data.title && (
                      <p className="text-sm font-medium text-gray-900 dark:text-white">
                        {message.action.data.title}
                      </p>
                    )}
                    <div className="flex gap-2 mt-3">
                      {message.action.data.slug && (
                        <a
                          href={`/courses/${message.action.data.slug}`}
                          target="_blank"
                          rel="noopener noreferrer"
                          className="inline-flex items-center gap-1.5 px-3 py-1.5 text-xs font-medium text-teal-700 bg-teal-50 hover:bg-teal-100 dark:bg-teal-900/30 dark:text-teal-400 rounded-lg transition-colors"
                        >
                          <Eye className="w-3 h-3" />
                          Preview
                        </a>
                      )}
                    </div>
                  </div>
                )}
              </motion.div>
            )}

            {/* Timestamp */}
            <p className={`text-xs text-gray-400 mt-1 ${isUser ? 'text-right' : 'text-left'}`}>
              {message.timestamp.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}
            </p>
          </div>
        </div>
      </div>
    </motion.div>
  );
}

// ─── Main Component ─────────────────────────────────────────────────────────

export default function AIWorkspace() {
  const [messages, setMessages] = useState<Message[]>([
    {
      id: '1',
      role: 'assistant',
      content:
        "Hello! I'm your AI assistant for content generation. I can help you:\n\n• Create courses on any topic\n• Generate learning bundles\n• Expand existing courses\n• Bulk generate multiple courses\n\nJust describe what you need in natural language, and I'll handle the rest!",
      timestamp: new Date(),
    },
  ]);
  const [input, setInput] = useState('');
  const messagesEndRef = useRef<HTMLDivElement>(null);
  const inputRef = useRef<HTMLTextAreaElement>(null);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages]);

  // Send message mutation
  const sendMessageMutation = useMutation({
    mutationFn: async (message: string) => {
      const response = await client.post<ChatResponse>('/admin/chat/', {
        message,
        conversation_history: messages.slice(-10).map((m) => ({
          role: m.role,
          content: m.content,
        })),
      });
      return response.data;
    },
    onSuccess: (data, userMessage) => {
      // Add AI response
      const aiMessage: Message = {
        id: Date.now().toString(),
        role: 'assistant',
        content: data.response,
        timestamp: new Date(),
      };

      // Parse action from response if available
      if (data.success && data.action) {
        aiMessage.action = {
          type: data.action as any,
          data: data.data,
        };
      }

      setMessages((prev) => [...prev, aiMessage]);
    },
    onError: (error: any) => {
      const errorMessage: Message = {
        id: Date.now().toString(),
        role: 'assistant',
        content: `Sorry, I encountered an error: ${error.response?.data?.error || error.message}. Please try again.`,
        timestamp: new Date(),
      };
      setMessages((prev) => [...prev, errorMessage]);
    },
  });

  const handleSend = () => {
    const trimmedInput = input.trim();
    if (!trimmedInput || sendMessageMutation.isPending) return;

    // Add user message
    const userMessage: Message = {
      id: Date.now().toString(),
      role: 'user',
      content: trimmedInput,
      timestamp: new Date(),
    };
    setMessages((prev) => [...prev, userMessage]);
    setInput('');

    // Send to API
    sendMessageMutation.mutate(trimmedInput);
  };

  const handleKeyPress = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  };

  const handleExampleClick = (prompt: string) => {
    setInput(prompt);
    inputRef.current?.focus();
  };

  const handleClearChat = () => {
    setMessages([
      {
        id: '1',
        role: 'assistant',
        content:
          'Chat cleared! Ready to help with course and bundle generation. What would you like to create?',
        timestamp: new Date(),
      },
    ]);
  };

  return (
    <div className="h-[calc(100vh-4rem)] flex flex-col bg-gray-50 dark:bg-gray-900">
      <SEO title="AI Workspace" description="AI-powered content generation" />

      {/* Header */}
      <div className="bg-white dark:bg-gray-800 border-b border-gray-200 dark:border-gray-700 px-6 py-4">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="p-2 rounded-xl bg-gradient-to-br from-purple-500 to-violet-600 shadow-lg">
              <Sparkles className="w-5 h-5 text-white" />
            </div>
            <div>
              <h1 className="text-xl font-bold text-gray-900 dark:text-white">AI Workspace</h1>
              <p className="text-sm text-gray-500 dark:text-gray-400">
                Natural language content generation
              </p>
            </div>
          </div>
          <button
            onClick={handleClearChat}
            className="inline-flex items-center gap-2 px-4 py-2 text-sm font-medium text-gray-600 hover:text-gray-900 dark:text-gray-400 dark:hover:text-white hover:bg-gray-100 dark:hover:bg-gray-700 rounded-xl transition-colors"
          >
            <RefreshCw className="w-4 h-4" />
            Clear Chat
          </button>
        </div>
      </div>

      <div className="flex-1 overflow-hidden flex">
        {/* Main Chat Area */}
        <div className="flex-1 flex flex-col">
          {/* Messages */}
          <div className="flex-1 overflow-y-auto px-6 py-6">
            <div className="max-w-4xl mx-auto">
              <AnimatePresence mode="popLayout">
                {messages.map((message) => (
                  <MessageBubble key={message.id} message={message} />
                ))}
              </AnimatePresence>

              {/* Loading indicator */}
              {sendMessageMutation.isPending && (
                <motion.div
                  initial={{ opacity: 0 }}
                  animate={{ opacity: 1 }}
                  className="flex justify-start mb-4"
                >
                  <div className="flex items-start gap-3">
                    <div className="w-8 h-8 rounded-full bg-gradient-to-br from-purple-500 to-violet-600 flex items-center justify-center">
                      <Sparkles className="w-4 h-4 text-white" />
                    </div>
                    <div className="bg-white dark:bg-gray-800 border border-gray-200 dark:border-gray-700 px-4 py-3 rounded-2xl">
                      <div className="flex items-center gap-2">
                        <Loader2 className="w-4 h-4 animate-spin text-purple-600" />
                        <span className="text-sm text-gray-600 dark:text-gray-400">
                          Generating...
                        </span>
                      </div>
                    </div>
                  </div>
                </motion.div>
              )}

              <div ref={messagesEndRef} />
            </div>
          </div>

          {/* Input Area */}
          <div className="border-t border-gray-200 dark:border-gray-700 bg-white dark:bg-gray-800 px-6 py-4">
            <div className="max-w-4xl mx-auto">
              {/* Example Prompts */}
              {messages.length === 1 && (
                <motion.div
                  initial={{ opacity: 0, y: 10 }}
                  animate={{ opacity: 1, y: 0 }}
                  className="mb-4 grid grid-cols-1 sm:grid-cols-2 gap-3"
                >
                  {EXAMPLE_PROMPTS.map((example) => (
                    <button
                      key={example.label}
                      onClick={() => handleExampleClick(example.prompt)}
                      className="flex items-center gap-3 p-3 rounded-xl border-2 border-gray-200 dark:border-gray-700 hover:border-gray-300 dark:hover:border-gray-600 bg-white dark:bg-gray-800 text-left transition-all hover:shadow-md group"
                    >
                      <div className={`p-2 rounded-lg bg-gradient-to-br ${example.color}`}>
                        <example.icon className="w-4 h-4 text-white" />
                      </div>
                      <div className="flex-1 min-w-0">
                        <p className="text-xs font-semibold text-gray-900 dark:text-white">
                          {example.label}
                        </p>
                        <p className="text-xs text-gray-500 dark:text-gray-400 truncate">
                          {example.prompt}
                        </p>
                      </div>
                      <ArrowRight className="w-4 h-4 text-gray-400 group-hover:text-gray-600 dark:group-hover:text-gray-300 shrink-0" />
                    </button>
                  ))}
                </motion.div>
              )}

              {/* Input Box */}
              <div className="relative">
                <textarea
                  ref={inputRef}
                  value={input}
                  onChange={(e) => setInput(e.target.value)}
                  onKeyDown={handleKeyPress}
                  placeholder="Describe what you want to create... (e.g., 'Create a course about React Hooks')"
                  rows={3}
                  disabled={sendMessageMutation.isPending}
                  className="w-full px-4 py-3 pr-12 border-2 border-gray-200 dark:border-gray-700 rounded-2xl bg-gray-50 dark:bg-gray-900 text-gray-900 dark:text-white placeholder-gray-400 focus:outline-none focus:ring-2 focus:ring-purple-500/20 focus:border-purple-500 resize-none disabled:opacity-50 disabled:cursor-not-allowed transition-all"
                />
                <button
                  onClick={handleSend}
                  disabled={!input.trim() || sendMessageMutation.isPending}
                  className="absolute bottom-3 right-3 p-2.5 rounded-xl bg-gradient-to-r from-purple-500 to-violet-600 text-white hover:shadow-lg hover:shadow-purple-500/25 disabled:opacity-50 disabled:cursor-not-allowed disabled:hover:shadow-none transition-all"
                >
                  {sendMessageMutation.isPending ? (
                    <Loader2 className="w-5 h-5 animate-spin" />
                  ) : (
                    <Send className="w-5 h-5" />
                  )}
                </button>
              </div>

              {/* Help Text */}
              <p className="text-xs text-gray-500 dark:text-gray-400 mt-2 text-center">
                Press <kbd className="px-1.5 py-0.5 bg-gray-100 dark:bg-gray-800 rounded border border-gray-300 dark:border-gray-600 font-mono text-xs">Enter</kbd> to send, <kbd className="px-1.5 py-0.5 bg-gray-100 dark:bg-gray-800 rounded border border-gray-300 dark:border-gray-600 font-mono text-xs">Shift+Enter</kbd> for new line
              </p>
            </div>
          </div>
        </div>

        {/* Sidebar - Tips & Stats */}
        <div className="hidden lg:block w-80 border-l border-gray-200 dark:border-gray-700 bg-white dark:bg-gray-800 overflow-y-auto">
          <div className="p-6 space-y-6">
            {/* Tips Card */}
            <Card className="border-0 shadow-md">
              <CardHeader>
                <CardTitle className="text-sm flex items-center gap-2">
                  <FileText className="w-4 h-4 text-teal-600" />
                  Quick Tips
                </CardTitle>
              </CardHeader>
              <CardContent className="space-y-3">
                {[
                  'Be specific about difficulty level and target audience',
                  'Mention desired number of cards for courses',
                  'For bundles, specify number of courses needed',
                  'Reference course IDs when expanding existing content',
                ].map((tip, i) => (
                  <div key={i} className="flex gap-2">
                    <span className="text-teal-600 shrink-0">•</span>
                    <p className="text-xs text-gray-600 dark:text-gray-400">{tip}</p>
                  </div>
                ))}
              </CardContent>
            </Card>

            {/* What I Can Do */}
            <Card className="border-0 shadow-md">
              <CardHeader>
                <CardTitle className="text-sm flex items-center gap-2">
                  <Zap className="w-4 h-4 text-purple-600" />
                  What I Can Do
                </CardTitle>
              </CardHeader>
              <CardContent className="space-y-3">
                {[
                  { icon: BookOpen, label: 'Create Courses', color: 'text-teal-600' },
                  { icon: Package, label: 'Generate Bundles', color: 'text-blue-600' },
                  { icon: Brain, label: 'Expand Content', color: 'text-amber-600' },
                  { icon: Sparkles, label: 'Bulk Generation', color: 'text-purple-600' },
                ].map((item) => (
                  <div key={item.label} className="flex items-center gap-2.5">
                    <item.icon className={`w-4 h-4 ${item.color}`} />
                    <span className="text-xs font-medium text-gray-700 dark:text-gray-300">
                      {item.label}
                    </span>
                  </div>
                ))}
              </CardContent>
            </Card>
          </div>
        </div>
      </div>
    </div>
  );
}
