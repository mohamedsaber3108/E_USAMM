import { useState, useRef, useEffect } from 'react';
import { useId } from 'react';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import { useTranslation } from 'react-i18next';
import { motion } from '@/lib/motion';
import { Link, useSearchParams } from 'react-router-dom';
import { aiCoachApi, ChatMessage } from '@/api';
import { useAuth } from '@/contexts/AuthContext';
import SEO from '@/components/SEO';
import { Button, buttonVariants } from '@/components/ui/button';
import { Avatar, AvatarFallback } from '@/components/ui/avatar';
import { Textarea } from '@/components/ui/textarea';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select';
import { MasarIconCompact, MasarIcon } from '@/components/MasarIcon';
import { MasarCharacterFull, type MasarExpression } from '@/components/MasarCharacterFull';

function formatTime(timestamp: string): string {
  const date = new Date(timestamp);
  return date.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
}

function TypingIndicator() {
  return (
    <div className="flex items-end gap-2 mb-4">
      <div className="w-8 h-8 rounded-full bg-gradient-to-br from-teal-700 to-teal-800 flex items-center justify-center shrink-0">
        <MasarIcon size={16} className="text-white" />
      </div>
      <div className="bg-card border border-border rounded-2xl rounded-bl-sm px-4 py-3 shadow-sm">
        <div className="flex gap-1.5">
          <span className="w-2 h-2 bg-primary/60 rounded-full animate-bounce motion-reduce:animate-none" style={{ animationDelay: '0ms' }} />
          <span className="w-2 h-2 bg-primary/60 rounded-full animate-bounce motion-reduce:animate-none" style={{ animationDelay: '150ms' }} />
          <span className="w-2 h-2 bg-primary/60 rounded-full animate-bounce motion-reduce:animate-none" style={{ animationDelay: '300ms' }} />
        </div>
      </div>
    </div>
  );
}

export function MessageBubble({ message, onCopy, copyLabel, suggestedLabel, enrolLabel }: { message: ChatMessage; onCopy: (text: string) => void; copyLabel: string; suggestedLabel: string; enrolLabel: string }) {
  const isUser = message.role === 'user';
  const headingId = useId();

  return (
    <div className={`flex items-end gap-2 mb-4 ${isUser ? 'flex-row-reverse' : ''}`}>
      <div className={`w-8 h-8 rounded-full flex items-center justify-center shrink-0 ${
        isUser
          ? 'bg-gradient-to-br from-blue-700 to-teal-800 text-white text-xs font-bold'
          : 'bg-gradient-to-br from-teal-700 to-teal-800'
      }`}>
        {isUser ? 'U' : <MasarIcon size={16} className="text-white" />}
      </div>
      <div className={`group relative max-w-[75%] ${isUser ? 'items-end' : 'items-start'}`}>
        <div
          className={`rounded-2xl px-4 py-3 shadow-sm ${
            isUser
              ? 'bg-gradient-to-br from-blue-700 to-teal-800 text-white rounded-br-sm'
              : 'bg-card border border-border text-foreground rounded-bl-sm'
          }`}
        >
          {isUser ? (
            <p className="whitespace-pre-wrap text-sm leading-relaxed">{message.content}</p>
          ) : (
            <div className="prose prose-sm max-w-none prose-p:my-1 prose-headings:my-2 prose-li:my-0.5 prose-ul:my-1 dark:prose-invert">
              <ReactMarkdown remarkPlugins={[remarkGfm]}>
                {message.content}
              </ReactMarkdown>
            </div>
          )}
          {!isUser && message.suggested_courses && message.suggested_courses.length > 0 && (
            <section className="mt-3" aria-labelledby={headingId}>
              <p id={headingId} className="text-xs font-semibold text-muted-foreground mb-2">{suggestedLabel}</p>
              <ul className="space-y-2">
                {message.suggested_courses.map((c) => (
                  <li key={c.slug} className="flex items-center justify-between gap-3 rounded-lg border border-border p-2">
                    <div className="min-w-0">
                      <p dir="auto" className="text-sm font-medium">{c.title || c.slug}</p>
                      {c.reason && <p dir="auto" className="text-xs text-muted-foreground">{c.reason}</p>}
                    </div>
                    {/* Navigates to the normal course page; enrolment happens there, never from chat. */}
                    <Link to={`/courses/${c.slug}`} aria-label={`${enrolLabel}: ${c.title || c.slug}`} className={buttonVariants({ size: 'sm' })} onClick={() => { void Promise.resolve(aiCoachApi.suggestionClick(c.slug)).catch(() => {}); }}>{enrolLabel}</Link>
                  </li>
                ))}
              </ul>
            </section>
          )}
        </div>
        <div className={`flex items-center gap-2 mt-1 ${isUser ? 'justify-end' : 'justify-start'}`}>
          <span className="text-[11px] text-muted-foreground">
            {formatTime(message.timestamp)}
          </span>
          {!isUser && (
            <button
              className="text-[11px] text-muted-foreground hover:text-primary opacity-0 group-hover:opacity-100 transition-opacity focus-ring rounded"
              onClick={() => onCopy(message.content)}
            >
              {copyLabel}
            </button>
          )}
        </div>
      </div>
    </div>
  );
}

function EmptyState({ onSelectQuestion, t }: { onSelectQuestion: (q: string) => void; t: (key: string) => string }) {
  const suggestedQuestions = [
    t('aiCoach.q1'),
    t('aiCoach.q2'),
    t('aiCoach.q3'),
    t('aiCoach.q4'),
  ];

  return (
    <div className="flex flex-col items-center justify-center h-full text-center px-4 py-12 relative">
      {/* Masar — the educational guide, greeting the learner */}
      <motion.div
        initial={{ scale: 0.6, opacity: 0, y: 20 }}
        animate={{ scale: 1, opacity: 1, y: 0 }}
        transition={{ type: 'spring', stiffness: 160, damping: 16 }}
        className="mb-6"
      >
        <motion.div
          animate={{ y: [0, -8, 0] }}
          transition={{ duration: 3.5, repeat: Infinity, ease: 'easeInOut' }}
        >
          <MasarCharacterFull size={150} expression="teaching" pose="presenting" animated />
        </motion.div>
      </motion.div>

      <motion.h3
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ delay: 0.2 }}
        className="text-2xl font-bold text-foreground mb-2"
      >
        {t('aiCoach.emptyTitle')}
      </motion.h3>
      <motion.p
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ delay: 0.3 }}
        className="text-muted-foreground mb-8 max-w-sm text-sm leading-relaxed"
      >
        {t('aiCoach.emptyDesc')}
      </motion.p>

      <motion.div
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ delay: 0.4 }}
        className="grid grid-cols-1 sm:grid-cols-2 gap-2.5 w-full max-w-lg"
      >
        {suggestedQuestions.map((question, index) => (
          <motion.button
            key={index}
            initial={{ opacity: 0, scale: 0.9 }}
            animate={{ opacity: 1, scale: 1 }}
            transition={{ delay: 0.5 + index * 0.1 }}
            whileHover={{ scale: 1.02, y: -2 }}
            whileTap={{ scale: 0.98 }}
            className="text-start px-4 py-3 rounded-xl border border-border hover:border-primary/50 hover:bg-primary/5 transition-all text-sm text-foreground/80 hover:text-primary shadow-sm hover:shadow-md focus-ring"
            onClick={() => onSelectQuestion(question)}
          >
            {question}
          </motion.button>
        ))}
      </motion.div>
    </div>
  );
}

export default function AICoach() {
  const { t, i18n } = useTranslation();
  const [searchParams] = useSearchParams();
  const { isAuthenticated, isLoading: authLoading } = useAuth();
  // E0-3: a signed-out visitor (or an expired session) gets a sign-in prompt, never a generic error.
  const [needsSignIn, setNeedsSignIn] = useState(false);
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [input, setInput] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [, setError] = useState<string | null>(null);
  const [context, setContext] = useState('general');
  const [failedText, setFailedText] = useState<string | null>(null);
  const [deleteFailed, setDeleteFailed] = useState(false);
  const unavailableRef = useRef<HTMLDivElement>(null);
  const scrollRef = useRef<HTMLDivElement>(null);
  const textareaRef = useRef<HTMLTextAreaElement>(null);
  const courseId = Number(searchParams.get('course_id'));
  const cardId = Number(searchParams.get('card_id'));
  const courseQuestionContext = {
    ...(Number.isInteger(courseId) && courseId > 0 ? { course_id: courseId } : {}),
    ...(Number.isInteger(cardId) && cardId > 0 ? { card_id: cardId } : {}),
  };

  const contextOptions = [
    { value: 'general', label: `💬 ${t('aiCoach.general')}` },
    { value: 'course', label: `📚 ${t('aiCoach.currentCourse')}` },
    { value: 'career', label: `🎯 ${t('aiCoach.careerGoal')}` },
  ];

  // T-05d: history lives on the server. The old browser copy is removed only after
  // the server answers, and messages the user already sent are never overwritten.
  useEffect(() => {
    if (!isAuthenticated) return;
    let alive = true;
    Promise.resolve(aiCoachApi.getHistory())
      .then((res) => {
        if (!alive) return;
        localStorage.removeItem('ai-coach-messages');
        const saved = res?.data?.messages;
        if (Array.isArray(saved) && saved.length > 0) {
          setMessages((current) => (current.length > 0 ? current : saved));
        }
      })
      .catch(() => {});
    return () => { alive = false; };
  }, [isAuthenticated]);
  useEffect(() => {
    if (scrollRef.current) scrollRef.current.scrollTop = scrollRef.current.scrollHeight;
  }, [messages, isLoading]);

  useEffect(() => {
    if (failedText !== null) unavailableRef.current?.focus();
  }, [failedText]);

  useEffect(() => {
    if (textareaRef.current) {
      textareaRef.current.style.height = 'auto';
      textareaRef.current.style.height = `${Math.min(textareaRef.current.scrollHeight, 120)}px`;
    }
  }, [input]);

  const sendMessage = async (messageText?: string) => {
    const text = messageText || input.trim();
    if (!text || isLoading) return;

    setError(null);
    setFailedText(null);
    setInput('');

    const userMsg: ChatMessage = { role: 'user', content: text, timestamp: new Date().toISOString() };
    setMessages((prev) => [...prev, userMsg]);
    setIsLoading(true);

    try {
      const contextData = context === 'general'
        ? courseQuestionContext
        : context === 'course'
          ? { ...courseQuestionContext, course_id: courseId > 0 ? courseId : undefined }
          : { career_goal_id: undefined };

      const response = await aiCoachApi.sendMessage({
        message: text,
        context: contextData,
      });

      let content = response.data.response;
      // Masar suggests; the learner decides. Nothing is enrolled automatically (EDU-002).
      const suggested = response.data.suggested_courses ?? [];
      const isAr = i18n.language === 'ar';

      if (response.data.course_request_created) {
        const requestNote = isAr
          ? `\n\n📋 **تم إرسال طلب دورة جديدة!**\n${response.data.course_request_message_ar || 'سيتم مراجعة طلبك وإضافة الدورة عند الموافقة.'}`
          : `\n\n📋 **A course request has been submitted!**\n${response.data.course_request_message || 'Your request will be reviewed and the course added upon approval.'}`;
        content += requestNote;
      }

      const aiMsg: ChatMessage = { role: 'assistant', content, timestamp: new Date().toISOString(), suggested_courses: suggested };
      setMessages((prev) => [...prev, aiMsg]);
    } catch (err: any) {
      if (err?.response?.status === 401) {
        setMessages((prev) => prev.slice(0, -1));
        setNeedsSignIn(true);
        return;
      }
      if (err?.response?.status === 503 && err?.response?.data?.code === 'ai_unavailable') {
        // Typed AI outage: drop the unanswered question (Retry sends it again) and show the fallback.
        setMessages((prev) => prev.slice(0, -1));
        setFailedText(text);
        return;
      }
      const aiMsg: ChatMessage = {
        role: 'assistant',
        content: t('aiCoach.errorMessage'),
        timestamp: new Date().toISOString(),
      };
      setMessages((prev) => [...prev, aiMsg]);
    } finally {
      setIsLoading(false);
    }
  };

  const handleKeyDown = (e: React.KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); sendMessage(); }
  };

  const handleCopy = (text: string) => { navigator.clipboard.writeText(text); };

  // "New chat" deletes the stored history on the server first. The screen is cleared
  // only when that worked; otherwise the chat stays and an error is shown.
  const handleNewChat = async () => {
    setDeleteFailed(false);
    try {
      await aiCoachApi.clearHistory();
    } catch {
      setDeleteFailed(true);
      return;
    }
    setMessages([]);
    localStorage.removeItem('ai-coach-messages');
  };

  if ((!authLoading && !isAuthenticated) || needsSignIn) {
    return (
      <div className="fixed inset-0 top-[64px] flex items-center justify-center bg-background z-10 p-6">
        <SEO title={t('masarGuest.title')} />
        <div className="max-w-md w-full text-center rounded-2xl border border-border bg-card p-8 shadow-sm" data-testid="masar-sign-in">
          <div className="flex justify-center mb-4">
            <MasarCharacterFull size={96} expression="happy" pose="waving" animated={false} />
          </div>
          <h1 className="text-xl font-bold text-foreground mb-2">{t('masarGuest.title')}</h1>
          <p className="text-sm text-muted-foreground mb-6">{t('masarGuest.body')}</p>
          <div className="flex flex-col sm:flex-row gap-3 justify-center">
            <Link to="/login?redirect=/ai-coach" className={buttonVariants({ variant: 'default' })}>{t('masarGuest.signIn')}</Link>
            <Link to="/register?redirect=/ai-coach" className={buttonVariants({ variant: 'outline' })}>{t('masarGuest.register')}</Link>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="fixed inset-0 top-[64px] flex flex-col bg-background z-10 overflow-hidden">
      {/* Animated background elements */}
      <div className="absolute inset-0 pointer-events-none overflow-hidden">
        <motion.div
          className="absolute top-0 end-0 w-[500px] h-[500px] bg-gradient-to-br from-teal-500/[0.06] to-cyan-500/[0.03] rounded-full blur-[100px]"
          animate={{
            scale: [1, 1.2, 1],
            opacity: [0.3, 0.5, 0.3],
          }}
          transition={{
            duration: 8,
            repeat: Infinity,
            ease: 'easeInOut',
          }}
        />
        <motion.div
          className="absolute bottom-0 start-0 w-[400px] h-[400px] bg-gradient-to-tr from-blue-500/[0.04] to-teal-500/[0.03] rounded-full blur-[80px]"
          animate={{
            scale: [1, 1.1, 1],
            opacity: [0.2, 0.4, 0.2],
          }}
          transition={{
            duration: 10,
            repeat: Infinity,
            ease: 'easeInOut',
            delay: 1,
          }}
        />
        <motion.div
          className="absolute top-1/2 start-1/2 -translate-x-1/2 -translate-y-1/2 w-[600px] h-[300px] bg-gradient-to-r from-violet-500/[0.03] to-teal-500/[0.02] rounded-full blur-[120px] rotate-12"
          animate={{
            rotate: [12, 20, 12],
            scale: [1, 1.05, 1],
          }}
          transition={{
            duration: 15,
            repeat: Infinity,
            ease: 'linear',
          }}
        />
        {/* Floating particles */}
        {[...Array(6)].map((_, i) => (
          <motion.div
            key={i}
            className="absolute w-2 h-2 bg-teal-400/20 rounded-full"
            style={{
              left: `${20 + i * 15}%`,
              top: `${30 + (i % 2) * 40}%`,
            }}
            animate={{
              y: [0, -30, 0],
              opacity: [0.2, 0.5, 0.2],
            }}
            transition={{
              duration: 4 + i,
              repeat: Infinity,
              ease: 'easeInOut',
              delay: i * 0.5,
            }}
          />
        ))}
      </div>

      <SEO
        title={t('aiCoach.pageTitle')}
        description={t('aiCoach.pageDescription')}
        url="/ai-coach"
      />
      {/* Header */}
      <motion.div
        initial={{ y: -20, opacity: 0 }}
        animate={{ y: 0, opacity: 1 }}
        transition={{ duration: 0.3 }}
        className="bg-card/80 backdrop-blur-xl border-b border-border px-4 sm:px-6 py-3 flex items-center justify-between shrink-0 relative z-10"
      >
        <div className="flex items-center gap-3">
          <motion.div
            className="w-10 h-10 bg-gradient-to-br from-teal-700 to-teal-800 rounded-xl flex items-center justify-center shadow-md shadow-primary/10"
            whileHover={{ rotate: [0, -10, 10, 0], scale: 1.1 }}
            transition={{ duration: 0.5 }}
          >
            <MasarIconCompact size={22} className="text-white" />
          </motion.div>
          <div>
            <h1 className="text-lg font-bold text-foreground">{t('aiCoach.title')}</h1>
            <p className="text-xs text-muted-foreground">{t('aiCoach.poweredBy')} • {t('aiCoach.emptyDesc').split('.')[0]}</p>
          </div>
        </div>
        <div className="flex items-center gap-2">
          <Select value={context} onValueChange={setContext}>
            <SelectTrigger className="w-[140px] h-9 text-sm">
              <SelectValue />
            </SelectTrigger>
            <SelectContent>
              {contextOptions.map((option) => (
                <SelectItem key={option.value} value={option.value}>{option.label}</SelectItem>
              ))}
            </SelectContent>
          </Select>
          {messages.length > 0 && (
            <Button variant="outline" size="sm" onClick={handleNewChat} className="h-9">
              {t('aiCoach.newChat')}
            </Button>
          )}
        </div>
      </motion.div>

      {/* Messages */}
      <div className="flex-1 overflow-y-auto px-4 sm:px-6 py-4 relative z-10" ref={scrollRef}>
        {messages.length === 0 ? (
          <EmptyState onSelectQuestion={(q) => sendMessage(q)} t={t} />
        ) : (
          <div className="max-w-3xl mx-auto" role="log" aria-live="polite" aria-label={t('aiCoach.chatLog')}>
            {messages.map((message, index) => (
              <MessageBubble key={index} message={message} onCopy={handleCopy} copyLabel={t('aiCoach.copy')} suggestedLabel={t('aiCoach.suggestedCourses')} enrolLabel={t('aiCoach.viewCourse')} />
            ))}
            {isLoading && <TypingIndicator />}
          </div>
        )}

        {failedText !== null && (
          <div
            ref={unavailableRef}
            tabIndex={-1}
            role="alert"
            className="max-w-3xl mx-auto mt-4 rounded-xl border border-border bg-card p-4 text-sm focus-ring"
          >
            <p>{t('aiCoach.unavailable')}</p>
            <div className="mt-3 flex flex-wrap gap-2">
              <Button size="sm" onClick={() => sendMessage(failedText)}>{t('aiCoach.retry')}</Button>
              <Link to="/courses" className={buttonVariants({ size: 'sm', variant: 'outline' })}>{t('aiCoach.courseFinder')}</Link>
            </div>
          </div>
        )}

        {deleteFailed && (
          <p role="alert" className="max-w-3xl mx-auto mt-4 rounded-xl border border-border bg-card p-3 text-sm">
            {t('aiCoach.deleteFailed')}
          </p>
        )}

        <p className="max-w-3xl mx-auto mt-4 text-center text-xs text-muted-foreground">{t('aiCoach.savedNotice')}</p>

        {/* Ambient Masar presence — a quiet guide watching from the corner.
            Non-intrusive: pointer-events-none, low opacity, hidden on small
            screens so it never competes with the conversation. Reflects the
            chat state (thinking while the AI responds, idle otherwise). */}
        {messages.length > 0 && (
          <div
            aria-hidden="true"
            className="hidden lg:block fixed bottom-24 end-6 pointer-events-none select-none z-0 opacity-[0.35] dark:opacity-25"
          >
            <MasarCharacterFull
              size={130}
              expression={isLoading ? 'thinking' : 'encouraging'}
              pose={isLoading ? 'thinking' : 'standing'}
              animated
            />
          </div>
        )}
      </div>

      {/* Input */}
      <motion.div
        initial={{ y: 20, opacity: 0 }}
        animate={{ y: 0, opacity: 1 }}
        transition={{ duration: 0.3, delay: 0.1 }}
        className="bg-card/80 backdrop-blur-xl border-t border-border px-4 sm:px-6 py-3 pb-[calc(0.75rem+env(safe-area-inset-bottom))] shrink-0 relative z-10"
      >
        <div className="max-w-3xl mx-auto flex gap-2 items-end">
          <div className="flex-1 relative">
            <Textarea
              ref={textareaRef}
              value={input}
              onChange={(e) => setInput(e.target.value.slice(0, 500))}
              onKeyDown={handleKeyDown}
              placeholder={t('aiCoach.placeholder')}
              className="aicoach-chat-input min-h-[44px] max-h-[120px] resize-none pe-14 rounded-xl focus:border-primary focus:ring-primary"
              disabled={isLoading}
              rows={1}
              data-tour="ai-coach-input"
            />
            <span className="absolute bottom-2.5 end-3 text-[11px] text-muted-foreground">
              {input.length}/500
            </span>
          </div>
          <Button
            onClick={() => sendMessage()}
            disabled={!input.trim() || isLoading}
            size="icon"
            className="h-11 w-11 rounded-xl bg-gradient-to-r from-primary to-teal-600 hover:from-primary/90 hover:to-teal-700 shadow-md shadow-primary/10 shrink-0"
          >
            {isLoading ? (
              <span className="w-5 h-5 border-2 border-white border-t-transparent rounded-full animate-spin motion-reduce:animate-none" />
            ) : (
              <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="currentColor" className="w-5 h-5 rtl:rotate-180">
                <path d="M3.478 2.404a.75.75 0 0 0-.926.941l2.432 7.905H13.5a.75.75 0 0 1 0 1.5H4.984l-2.432 7.905a.75.75 0 0 0 .926.94 60.519 60.519 0 0 0 18.445-8.986.75.75 0 0 0 0-1.218A60.517 60.517 0 0 0 3.478 2.404Z" />
              </svg>
            )}
          </Button>
        </div>
        <p className="text-[11px] text-muted-foreground mt-1.5 text-center max-w-3xl mx-auto">
          {t('aiCoach.enterToSend')}
        </p>
      </motion.div>
    </div>
  );
}
