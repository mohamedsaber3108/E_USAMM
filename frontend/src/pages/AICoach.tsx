import { useState, useRef, useEffect } from 'react';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import { aiCoachApi, ChatMessage } from '@/api';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Avatar, AvatarFallback, AvatarImage } from '@/components/ui/avatar';
import { ScrollArea } from '@/components/ui/scroll-area';
import { Textarea } from '@/components/ui/textarea';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select';

// Suggested quick questions
const suggestedQuestions = [
  "How do I get started with my learning journey?",
  "What career path is right for me?",
  "How can I improve my skills faster?",
  "What courses should I take next?",
];

// Context options
const contextOptions = [
  { value: 'general', label: 'General' },
  { value: 'course', label: 'Current Course' },
  { value: 'career', label: 'Career Goal' },
];

// Format timestamp
function formatTime(timestamp: string): string {
  const date = new Date(timestamp);
  return date.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
}

// Typing indicator component
function TypingIndicator() {
  return (
    <div className="flex items-start gap-3 mb-4">
      <Avatar className="h-8 w-8 shrink-0">
        <AvatarFallback className="bg-gradient-to-br from-teal-500 to-cyan-600 text-white text-xs">
          AI
        </AvatarFallback>
      </Avatar>
      <div className="bg-gray-100 rounded-2xl rounded-tl-none px-4 py-3 max-w-[80%]">
        <div className="flex gap-1">
          <span className="w-2 h-2 bg-gray-400 rounded-full animate-bounce" style={{ animationDelay: '0ms' }} />
          <span className="w-2 h-2 bg-gray-400 rounded-full animate-bounce" style={{ animationDelay: '150ms' }} />
          <span className="w-2 h-2 bg-gray-400 rounded-full animate-bounce" style={{ animationDelay: '300ms' }} />
        </div>
      </div>
    </div>
  );
}

// Message component
function MessageBubble({ message, onCopy }: { message: ChatMessage; onCopy: (text: string) => void }) {
  const isUser = message.role === 'user';
  
  return (
    <div className={`flex items-start gap-3 mb-4 ${isUser ? 'flex-row-reverse' : ''}`}>
      <Avatar className="h-8 w-8 shrink-0">
        {isUser ? (
          <>
            <AvatarImage src="/user-avatar.png" />
            <AvatarFallback className="bg-blue-500 text-white text-xs">You</AvatarFallback>
          </>
        ) : (
          <AvatarFallback className="bg-gradient-to-br from-teal-500 to-cyan-600 text-white text-xs">
            AI
          </AvatarFallback>
        )}
      </Avatar>
      <div
        className={`rounded-2xl px-4 py-3 max-w-[80%] ${
          isUser
            ? 'bg-blue-500 text-white rounded-tr-none'
            : 'bg-gray-100 text-gray-900 rounded-tl-none'
        }`}
      >
        {isUser ? (
          <p className="whitespace-pre-wrap">{message.content}</p>
        ) : (
          <div className={`prose prose-sm max-w-none ${isUser ? 'prose-invert' : ''}`}>
            <ReactMarkdown remarkPlugins={[remarkGfm]}>
              {message.content}
            </ReactMarkdown>
          </div>
        )}
        <div className="flex items-center justify-between mt-2 gap-2">
          <span className={`text-xs ${isUser ? 'text-blue-100' : 'text-gray-400'}`}>
            {formatTime(message.timestamp)}
          </span>
          {!isUser && (
            <Button
              variant="ghost"
              size="sm"
              className="h-6 px-2 text-xs text-gray-500 hover:text-gray-700"
              onClick={() => onCopy(message.content)}
            >
              📋 Copy
            </Button>
          )}
        </div>
      </div>
    </div>
  );
}

// Empty state with suggested questions
function EmptyState({ onSelectQuestion }: { onSelectQuestion: (q: string) => void }) {
  return (
    <div className="flex flex-col items-center justify-center h-full text-center p-8">
      <div className="w-20 h-20 bg-gradient-to-br from-teal-500 to-cyan-600 rounded-full flex items-center justify-center mb-4">
        <span className="text-4xl">🤖</span>
      </div>
      <h3 className="text-xl font-semibold text-gray-900 mb-2">Hi! I'm your AI Career Coach</h3>
      <p className="text-gray-600 mb-6 max-w-md">
        I'm here to help guide your learning journey. Ask me anything about courses, career paths, or skill development!
      </p>
      <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 w-full max-w-lg">
        {suggestedQuestions.map((question, index) => (
          <Button
            key={index}
            variant="outline"
            className="h-auto py-3 px-4 text-left justify-start border-2 hover:border-teal-500 hover:bg-teal-50 transition-all"
            onClick={() => onSelectQuestion(question)}
          >
            <span className="text-sm">{question}</span>
          </Button>
        ))}
      </div>
    </div>
  );
}

// Error message component
function ErrorMessage({ message, onRetry }: { message: string; onRetry: () => void }) {
  return (
    <div className="flex items-center justify-center h-full">
      <div className="text-center p-8">
        <div className="w-16 h-16 bg-red-100 rounded-full flex items-center justify-center mx-auto mb-4">
          <span className="text-3xl">⚠️</span>
        </div>
        <h3 className="text-lg font-semibold text-gray-900 mb-2">Something went wrong</h3>
        <p className="text-gray-600 mb-4">{message}</p>
        <Button onClick={onRetry} variant="outline">
          Try Again
        </Button>
      </div>
    </div>
  );
}

export default function AICoach() {
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [input, setInput] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [context, setContext] = useState('general');
  const scrollRef = useRef<HTMLDivElement>(null);
  const textareaRef = useRef<HTMLTextAreaElement>(null);

  // Load messages from localStorage on mount
  useEffect(() => {
    const saved = localStorage.getItem('ai-coach-messages');
    if (saved) {
      try {
        const parsed = JSON.parse(saved);
        if (Array.isArray(parsed) && parsed.length > 0) {
          setMessages(parsed);
        }
      } catch (e) {
        console.error('Failed to parse saved messages:', e);
      }
    }
  }, []);

  // Save messages to localStorage when they change
  useEffect(() => {
    if (messages.length > 0) {
      localStorage.setItem('ai-coach-messages', JSON.stringify(messages));
    }
  }, [messages]);

  // Auto-scroll to bottom when messages change
  useEffect(() => {
    if (scrollRef.current) {
      scrollRef.current.scrollTop = scrollRef.current.scrollHeight;
    }
  }, [messages, isLoading]);

  // Auto-resize textarea
  useEffect(() => {
    if (textareaRef.current) {
      textareaRef.current.style.height = 'auto';
      textareaRef.current.style.height = `${Math.min(textareaRef.current.scrollHeight, 150)}px`;
    }
  }, [input]);

  const sendMessage = async (messageText?: string) => {
    const text = messageText || input.trim();
    if (!text || isLoading) return;

    setError(null);
    setInput('');

    // Add user message
    const userMsg: ChatMessage = {
      role: 'user',
      content: text,
      timestamp: new Date().toISOString(),
    };
    setMessages((prev) => [...prev, userMsg]);
    setIsLoading(true);

    try {
      // Call API
      const response = await aiCoachApi.sendMessage({
        message: text,
        history: messages.slice(-5), // Last 5 messages for context
        context: context === 'general' ? {} : 
                 context === 'course' ? { course_id: undefined } : 
                 { career_goal_id: undefined },
      });

      // Add AI response
      const aiMsg: ChatMessage = {
        role: 'assistant',
        content: response.data.response,
        timestamp: new Date().toISOString(),
      };
      setMessages((prev) => [...prev, aiMsg]);
    } catch (err: any) {
      console.error('Chat error:', err);
      setError(err.response?.data?.error || 'Failed to get a response. Please try again.');
      
      // Remove the user message if API failed
      setMessages((prev) => prev.slice(0, -1));
    } finally {
      setIsLoading(false);
    }
  };

  const handleKeyDown = (e: React.KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      sendMessage();
    }
  };

  const handleCopy = (text: string) => {
    navigator.clipboard.writeText(text);
  };

  const handleNewChat = () => {
    setMessages([]);
    localStorage.removeItem('ai-coach-messages');
  };

  const handleRetry = () => {
    setError(null);
    // Re-send the last user message if there was one
    if (messages.length > 0 && messages[messages.length - 1].role === 'user') {
      const lastUserMsg = messages[messages.length - 1].content;
      setMessages((prev) => prev.slice(0, -1));
      sendMessage(lastUserMsg);
    }
  };

  return (
    <div className="container mx-auto px-4 py-8 h-[calc(100vh-180px)] flex flex-col">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4 mb-6">
        <div>
          <h1 className="text-3xl font-bold text-gray-900">🤖 AI Career Coach</h1>
          <p className="text-gray-600">Get personalized guidance for your learning journey</p>
        </div>
        <div className="flex items-center gap-3">
          <Select value={context} onValueChange={setContext}>
            <SelectTrigger className="w-[160px]">
              <SelectValue placeholder="Select context" />
            </SelectTrigger>
            <SelectContent>
              {contextOptions.map((option) => (
                <SelectItem key={option.value} value={option.value}>
                  {option.label}
                </SelectItem>
              ))}
            </SelectContent>
          </Select>
          {messages.length > 0 && (
            <Button variant="outline" onClick={handleNewChat}>
              New Chat
            </Button>
          )}
        </div>
      </div>

      {/* Chat Container */}
      <Card className="flex-1 flex flex-col overflow-hidden">
        <CardContent className="flex-1 flex flex-col p-0 overflow-hidden">
          {error ? (
            <ErrorMessage message={error} onRetry={handleRetry} />
          ) : messages.length === 0 ? (
            <EmptyState onSelectQuestion={(q) => sendMessage(q)} />
          ) : (
            <ScrollArea className="flex-1 p-4" ref={scrollRef}>
              {messages.map((message, index) => (
                <MessageBubble 
                  key={index} 
                  message={message} 
                  onCopy={handleCopy}
                />
              ))}
              {isLoading && <TypingIndicator />}
            </ScrollArea>
          )}
        </CardContent>

        {/* Input Area - Sticky at bottom */}
        <div className="border-t p-4 bg-white">
          <div className="flex gap-3 items-end">
            <div className="flex-1 relative">
              <Textarea
                ref={textareaRef}
                value={input}
                onChange={(e) => setInput(e.target.value)}
                onKeyDown={handleKeyDown}
                placeholder="Ask me anything about your career or learning..."
                className="min-h-[44px] max-h-[150px] resize-none pr-16"
                disabled={isLoading}
              />
              <span className="absolute bottom-2 right-3 text-xs text-gray-400">
                {input.length}/500
              </span>
            </div>
            <Button
              onClick={() => sendMessage()}
              disabled={!input.trim() || isLoading}
              className="h-11 px-6 bg-gradient-to-r from-teal-500 to-cyan-600 hover:from-teal-600 hover:to-cyan-700"
            >
              {isLoading ? (
                <span className="flex items-center gap-2">
                  <span className="w-4 h-4 border-2 border-white border-t-transparent rounded-full animate-spin" />
                  Sending...
                </span>
              ) : (
                'Send'
              )}
            </Button>
          </div>
          <p className="text-xs text-gray-400 mt-2 text-center">
            Press Enter to send, Shift+Enter for new line
          </p>
        </div>
      </Card>
    </div>
  );
}