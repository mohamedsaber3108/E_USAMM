import { useState, useEffect, useCallback, useRef } from "react";
import { useTranslation } from "react-i18next";
import { useLocation, useNavigate } from "react-router-dom";
import { motion, AnimatePresence } from "framer-motion";
import { X, ArrowRight, Sparkles, Send } from "lucide-react";
import { useAuth } from "@/contexts/AuthContext";
import { MasarIconCompact } from "./MasarIcon";
import client from "@/api/client";

// Types
interface User {
  id: number;
  email: string;
  first_name: string;
  last_name: string;
  is_staff?: boolean;
  is_superuser?: boolean;
}

interface Enrollment {
  id: number;
  course: {
    id: number;
    title: string;
    slug: string;
  };
  progress: number;
  status: string;
}

interface WelcomeMessage {
  message: string;
  message_ar: string;
  category: string;
  display_frequency: number;
}

interface AssistantTrigger {
  id: string;
  route: string | RegExp;
  condition: (ctx: { user: User; enrollment?: Enrollment; enrollments?: Enrollment[] }) => boolean;
  messageKey: string;
  ctaKey?: string;
  ctaRoute?: string;
  delay: number;
  priority: number;
}

const DISMISSED_KEY = "masar_smart_assistant_dismissed";
const WELCOME_DISMISSED_KEY = "masar_dismissed_messages";
const DISMISS_DURATION = 24 * 60 * 60 * 1000; // 24 hours in ms

// Define triggers for different contexts (authenticated users)
const TRIGGERS: AssistantTrigger[] = [
  {
    id: "landing_welcome",
    route: "/",
    condition: ({ user }) => !user, // Only for non-authenticated users
    messageKey: "assistant.explore",
    ctaKey: "smartAssistant.browseCourses",
    ctaRoute: "/courses",
    delay: 3000,
    priority: 1,
  },
  {
    id: "course_detail_help",
    route: /^\/courses\/[^/]+$/,
    condition: ({ user }) => !!user,
    messageKey: "smartAssistant.courseDetailHelp",
    ctaKey: "smartAssistant.askMasar",
    ctaRoute: "/ai-coach",
    delay: 30000, // 30 seconds
    priority: 1,
  },
  {
    id: "dashboard_welcome",
    route: "/dashboard",
    condition: ({ enrollments }) => !enrollments || enrollments.length > 0,
    messageKey: "smartAssistant.dashboardWelcome",
    ctaKey: "smartAssistant.continueLearning",
    ctaRoute: "/my-learning",
    delay: 2000,
    priority: 2,
  },
  {
    id: "card_completed",
    route: /^\/player\/[^/]+$/,
    condition: ({ user }) => !!user,
    messageKey: "smartAssistant.cardCompleted",
    ctaKey: "smartAssistant.tryChallenge",
    ctaRoute: "/courses?card_type=challenge",
    delay: 1000,
    priority: 3,
  },
  {
    id: "my_learning_empty",
    route: "/my-learning",
    condition: ({ enrollments }) => !enrollments || enrollments.length === 0,
    messageKey: "smartAssistant.myLearningEmpty",
    ctaKey: "smartAssistant.browseCourses",
    ctaRoute: "/courses",
    delay: 3000,
    priority: 2,
  },
  {
    id: "career_paths_new",
    route: "/careers",
    condition: ({ user }) => !!user,
    messageKey: "smartAssistant.careerPathsNew",
    ctaKey: "smartAssistant.takeQuiz",
    ctaRoute: "/onboarding",
    delay: 5000,
    priority: 2,
  },
];

interface MiniChatMessage {
  role: 'user' | 'assistant';
  content: string;
}

export default function SmartAssistant() {
  const { t, i18n } = useTranslation();
  const { user, isAuthenticated } = useAuth();
  const location = useLocation();
  const navigate = useNavigate();

  const [isVisible, setIsVisible] = useState(false);
  const [activeTrigger, setActiveTrigger] = useState<AssistantTrigger | null>(null);
  const [enrollments, setEnrollments] = useState<Enrollment[]>([]);
  const [inProgressCount, setInProgressCount] = useState(0);
  const [welcomeMessage, setWelcomeMessage] = useState<WelcomeMessage | null>(null);
  const [showWelcome, setShowWelcome] = useState(false);
  const timeoutRef = useRef<ReturnType<typeof setTimeout> | null>(null);
  const cardCompletedRef = useRef(false);

  // Mini chat state
  const [isChatOpen, setIsChatOpen] = useState(false);
  const [chatMessages, setChatMessages] = useState<MiniChatMessage[]>([]);
  const [chatInput, setChatInput] = useState('');
  const [isChatLoading, setIsChatLoading] = useState(false);
  const chatScrollRef = useRef<HTMLDivElement>(null);
  const isAr = i18n.language === 'ar';

  // Get dismissed welcome messages from localStorage
  const getDismissedWelcomeMessages = useCallback((): string[] => {
    try {
      return JSON.parse(localStorage.getItem(WELCOME_DISMISSED_KEY) || "[]");
    } catch {
      return [];
    }
  }, []);

  // Mark welcome message as dismissed
  const markWelcomeDismissed = useCallback((msgKey: string) => {
    try {
      const dismissed = getDismissedWelcomeMessages();
      dismissed.push(msgKey);
      localStorage.setItem(WELCOME_DISMISSED_KEY, JSON.stringify(dismissed.slice(-20)));
    } catch {
      // Ignore storage errors
    }
  }, [getDismissedWelcomeMessages]);

  // Fetch welcome message from /marketing/welcome/ endpoint (for all users)
  useEffect(() => {
    // Fetch for both authenticated and non-authenticated users
    client
      .get("/marketing/welcome/")
      .then((response) => {
        if (response.data?.message) {
          const msg = response.data;
          const dismissed = getDismissedWelcomeMessages();
          const msgKey = msg.message.substring(0, 50);
          
          if (!dismissed.includes(msgKey)) {
            setWelcomeMessage(msg);
            // Show welcome message after a delay
            setTimeout(() => setShowWelcome(true), 1500);
          }
        }
      })
      .catch(() => {
        // Ignore errors
      });
  }, [getDismissedWelcomeMessages]);

  // Check if trigger was dismissed in last 24h
  const wasDismissedRecently = useCallback((triggerId: string): boolean => {
    try {
      const dismissed = JSON.parse(localStorage.getItem(DISMISSED_KEY) || "{}");
      const dismissedTime = dismissed[triggerId];
      if (!dismissedTime) return false;
      return Date.now() - dismissedTime < DISMISS_DURATION;
    } catch {
      return false;
    }
  }, []);

  // Mark trigger as dismissed
  const markDismissed = useCallback((triggerId: string) => {
    try {
      const dismissed = JSON.parse(localStorage.getItem(DISMISSED_KEY) || "{}");
      dismissed[triggerId] = Date.now();
      localStorage.setItem(DISMISSED_KEY, JSON.stringify(dismissed));
    } catch {
      // Ignore storage errors
    }
  }, []);

  // Fetch user enrollments
  useEffect(() => {
    if (isAuthenticated && user) {
      client
        .get("/courses/enrollments/")
        .then((response) => {
          const data = response.data?.results || response.data || [];
          setEnrollments(Array.isArray(data) ? data : []);
          const inProgress = data.filter(
            (e: Enrollment) => e.status === "active" || (e.progress > 0 && e.progress < 100)
          ).length;
          setInProgressCount(inProgress);
        })
        .catch(() => {
          // Ignore errors
        });
    }
  }, [isAuthenticated, user]);

  // Listen for card completion events
  useEffect(() => {
    const handleCardCompleted = () => {
      cardCompletedRef.current = true;
    };

    window.addEventListener("masar:cardCompleted", handleCardCompleted);
    return () => {
      window.removeEventListener("masar:cardCompleted", handleCardCompleted);
    };
  }, []);

  // Evaluate triggers based on current route and state
  useEffect(() => {
    // Clear any pending timeout
    if (timeoutRef.current) {
      clearTimeout(timeoutRef.current);
      timeoutRef.current = null;
    }

    // Hide current message
    setIsVisible(false);
    setActiveTrigger(null);

    // Wait for animation to complete before showing new trigger
    const evaluateTimeout = setTimeout(() => {
      const currentPath = location.pathname;

      // Find matching trigger
      const matchingTrigger = TRIGGERS.find((trigger) => {
        // Check route match
        const routeMatches =
          typeof trigger.route === "string"
            ? currentPath === trigger.route
            : trigger.route.test(currentPath);

        if (!routeMatches) return false;

        // Check if dismissed recently
        if (wasDismissedRecently(trigger.id)) return false;

        // Check condition
        const conditionResult = trigger.condition({
          user: user!,
          enrollments,
        });

        // Special handling for card_completed trigger
        if (trigger.id === "card_completed" && !cardCompletedRef.current) {
          return false;
        }

        return conditionResult;
      });

      if (matchingTrigger) {
        // Sort by priority and pick highest
        const highestPriority = TRIGGERS.filter((t) => {
          const routeMatches =
            typeof t.route === "string"
              ? currentPath === t.route
              : t.route.test(currentPath);
          return (
            routeMatches &&
            !wasDismissedRecently(t.id) &&
            t.condition({ user: user!, enrollments })
          );
        }).sort((a, b) => b.priority - a.priority)[0];

        if (highestPriority) {
          timeoutRef.current = setTimeout(() => {
            setActiveTrigger(highestPriority);
            setIsVisible(true);
            // Reset card completed flag
            if (highestPriority.id === "card_completed") {
              cardCompletedRef.current = false;
            }
          }, highestPriority.delay);
        }
      }
    }, 300);

    return () => {
      clearTimeout(evaluateTimeout);
      if (timeoutRef.current) {
        clearTimeout(timeoutRef.current);
      }
    };
  }, [location.pathname, user, enrollments, wasDismissedRecently]);

  const handleDismiss = useCallback(() => {
    if (activeTrigger) {
      markDismissed(activeTrigger.id);
    }
    setIsVisible(false);
    setTimeout(() => setActiveTrigger(null), 300);
  }, [activeTrigger, markDismissed]);

  const handleCta = useCallback(() => {
    if (activeTrigger?.ctaRoute) {
      handleDismiss();
      navigate(activeTrigger.ctaRoute);
    }
  }, [activeTrigger, handleDismiss, navigate]);

  // Handle welcome message dismiss
  const handleWelcomeDismiss = useCallback(() => {
    if (welcomeMessage) {
      const msgKey = welcomeMessage.message.substring(0, 50);
      markWelcomeDismissed(msgKey);
    }
    setShowWelcome(false);
    setWelcomeMessage(null);
  }, [welcomeMessage, markWelcomeDismissed]);

  // Get message with interpolation for dashboard
  const getMessage = () => {
    if (!activeTrigger) return "";
    const messageKey = activeTrigger.messageKey;
    if (activeTrigger.id === "dashboard_welcome") {
      return t(messageKey, { count: inProgressCount });
    }
    return t(messageKey);
  };

  // Get welcome message display text (with language support)
  const getWelcomeMessageText = () => {
    if (!welcomeMessage) return "";
    return i18n.language === "ar" && welcomeMessage.message_ar 
      ? welcomeMessage.message_ar 
      : welcomeMessage.message;
  };

  // Render welcome message widget (from /marketing/welcome/ endpoint)
  const renderWelcomeWidget = () => {
    if (!showWelcome || !welcomeMessage) return null;

    return (
      <motion.div
        initial={{ opacity: 0, y: 20, scale: 0.9 }}
        animate={{ opacity: 1, y: 0, scale: 1 }}
        exit={{ opacity: 0, y: 20, scale: 0.9 }}
        transition={{ duration: 0.3 }}
        className="fixed bottom-5 end-5 z-50 max-w-xs"
        dir={i18n.language === "ar" ? "rtl" : "ltr"}
      >
        <div className="relative bg-gradient-to-br from-primary/10 to-primary/5 dark:from-primary/20 dark:to-primary/10 rounded-2xl shadow-lg border border-primary/20 dark:border-primary/30 p-4 backdrop-blur-sm">
          {/* Dismiss button */}
          <button
            onClick={handleWelcomeDismiss}
            className="absolute -top-2 -end-2 w-6 h-6 bg-background dark:bg-background rounded-full shadow-md flex items-center justify-center hover:bg-muted transition-colors"
            aria-label={t("assistant.dismiss") || "Not now"}
          >
            <X className="w-3 h-3 text-muted-foreground" />
          </button>

          {/* Avatar */}
          <div className="flex items-start gap-3">
            <div className="w-10 h-10 rounded-full bg-gradient-to-br from-primary to-primary/70 flex items-center justify-center flex-shrink-0">
              <Sparkles className="w-5 h-5 text-primary-foreground" />
            </div>

            {/* Message bubble */}
            <div className="flex-1 pt-1">
              <p className="text-sm text-foreground leading-relaxed">
                {getWelcomeMessageText()}
              </p>

              {/* CTA Button */}
              <button
                onClick={() => {
                  handleWelcomeDismiss();
                  navigate("/courses");
                }}
                className="mt-3 inline-flex items-center gap-1.5 text-sm font-medium text-primary hover:text-primary/80 transition-colors"
              >
                {t("assistant.explore")}
                <ArrowRight className="w-4 h-4 rtl:rotate-180" />
              </button>
            </div>
          </div>

          {/* Speech bubble tail */}
          <div className="absolute -bottom-2 end-6 w-4 h-4 bg-primary/5 dark:bg-primary/10 rotate-45 border-r border-b border-primary/20 dark:border-primary/30" />
        </div>
      </motion.div>
    );
  };

  // Render contextual trigger widget
  const renderTriggerWidget = () => {
    if (!isVisible || !activeTrigger) return null;

    return (
      <motion.div
        initial={{ opacity: 0, y: 20, scale: 0.9 }}
        animate={{ opacity: 1, y: 0, scale: 1 }}
        exit={{ opacity: 0, y: 20, scale: 0.9 }}
        transition={{ duration: 0.3 }}
        className="fixed bottom-20 end-5 z-50 max-w-xs"
        dir={i18n.language === "ar" ? "rtl" : "ltr"}
      >
        <div className="relative bg-gradient-to-br from-primary/10 to-primary/5 dark:from-primary/20 dark:to-primary/10 rounded-2xl shadow-lg border border-primary/20 dark:border-primary/30 p-4 backdrop-blur-sm">
          {/* Dismiss button */}
          <button
            onClick={handleDismiss}
            className="absolute -top-2 -end-2 w-6 h-6 bg-background dark:bg-background rounded-full shadow-md flex items-center justify-center hover:bg-muted transition-colors"
            aria-label={t("common.close") || "Close"}
          >
            <X className="w-3 h-3 text-muted-foreground" />
          </button>

          {/* Avatar */}
          <div className="flex items-start gap-3">
            <div className="w-10 h-10 rounded-full bg-gradient-to-br from-primary to-primary/70 flex items-center justify-center flex-shrink-0">
              <MasarIconCompact size={20} className="text-primary-foreground" />
            </div>

            {/* Message bubble */}
            <div className="flex-1 pt-1">
              <p className="text-sm text-foreground leading-relaxed">
                {getMessage()}
              </p>

              {/* CTA Button */}
              {activeTrigger.ctaKey && (
                <button
                  onClick={handleCta}
                  className="mt-3 inline-flex items-center gap-1.5 text-sm font-medium text-primary hover:text-primary/80 transition-colors"
                >
                  {t(activeTrigger.ctaKey)}
                  <ArrowRight className="w-4 h-4 rtl:rotate-180" />
                </button>
              )}
            </div>
          </div>

          {/* Speech bubble tail */}
          <div className="absolute -bottom-2 end-6 w-4 h-4 bg-primary/5 dark:bg-primary/10 rotate-45 border-r border-b border-primary/20 dark:border-primary/30" />
        </div>
      </motion.div>
    );
  };

  // Mini chat - send message
  const sendChatMessage = useCallback(async () => {
    if (!chatInput.trim() || isChatLoading) return;
    const text = chatInput.trim();
    setChatInput('');
    setChatMessages(prev => [...prev, { role: 'user', content: text }]);
    setIsChatLoading(true);

    try {
      const res = await client.post('/ai-coach/chat/', {
        message: text,
        history: chatMessages.slice(-5),
        context: {},
      });

      let responseContent = res.data.response;
      const autoEnrolled = res.data.auto_enrolled;
      const bundleCreated = res.data.bundle_created;

      if (bundleCreated && autoEnrolled?.length > 0) {
        const bundleNote = isAr
          ? `\n\n🎯 تم إنشاء مسار تعليمي!\n${autoEnrolled.map((c: { title: string }) => `• ${c.title}`).join('\n')}`
          : `\n\n🎯 Learning path created!\n${autoEnrolled.map((c: { title: string }) => `• ${c.title}`).join('\n')}`;
        responseContent += bundleNote;
      } else if (autoEnrolled?.length > 0) {
        const courseNames = autoEnrolled.map((c: { title: string }) => c.title).join(', ');
        const enrollNote = isAr
          ? `\n\n✅ تم إضافة: ${courseNames}`
          : `\n\n✅ Added: ${courseNames}`;
        responseContent += enrollNote;
      }

      setChatMessages(prev => [...prev, { role: 'assistant', content: responseContent }]);
    } catch {
      setChatMessages(prev => [...prev, { role: 'assistant', content: isAr ? 'عذراً، حدث خطأ. حاول مرة أخرى.' : 'Sorry, an error occurred. Please try again.' }]);
    } finally {
      setIsChatLoading(false);
    }
  }, [chatInput, chatMessages, isChatLoading, isAr]);

  // Auto-scroll chat
  useEffect(() => {
    if (chatScrollRef.current) {
      chatScrollRef.current.scrollTop = chatScrollRef.current.scrollHeight;
    }
  }, [chatMessages, isChatLoading]);

  return (
    <>
      {/* Welcome message widget (from /marketing/welcome/ endpoint) */}
      <AnimatePresence>
        {renderWelcomeWidget()}
      </AnimatePresence>

      {/* Contextual trigger widget (for authenticated users) */}
      {isAuthenticated && (
        <AnimatePresence>
          {renderTriggerWidget()}
        </AnimatePresence>
      )}

      {/* Persistent Masar animated character companion - hide on AI Coach page */}
      {isAuthenticated && location.pathname !== '/ai-coach' && (
        <>
          {/* Floating Masar character button with breathing animation */}
          {!isChatOpen && (
            <motion.button
              initial={{ scale: 0, rotate: -180 }}
              animate={{
                scale: 1,
                rotate: 0,
                y: [0, -8, 0],
              }}
              transition={{
                scale: { type: 'spring', stiffness: 260, damping: 20, delay: 1 },
                rotate: { duration: 0.6, delay: 1 },
                y: { duration: 3, repeat: Infinity, ease: 'easeInOut', delay: 1.5 },
              }}
              onClick={() => setIsChatOpen(true)}
              whileHover={{ scale: 1.15, rotate: [0, -10, 10, 0] }}
              whileTap={{ scale: 0.95 }}
              className="fixed bottom-5 start-5 z-50 w-16 h-16 rounded-full bg-gradient-to-br from-teal-500 via-teal-600 to-cyan-600 shadow-2xl shadow-teal-300/40 dark:shadow-teal-900/40 flex items-center justify-center cursor-pointer group"
              aria-label="Masar"
            >
              {/* Pulsing glow effect */}
              <motion.div
                className="absolute inset-0 rounded-full bg-gradient-to-br from-teal-400 to-cyan-500 opacity-75"
                animate={{
                  scale: [1, 1.3, 1],
                  opacity: [0.5, 0.2, 0.5],
                }}
                transition={{
                  duration: 2,
                  repeat: Infinity,
                  ease: 'easeInOut',
                }}
              />

              {/* Character icon */}
              <motion.div
                animate={{ rotate: [0, 5, -5, 0] }}
                transition={{ duration: 2, repeat: Infinity, ease: 'easeInOut' }}
              >
                <MasarIconCompact size={28} className="text-white relative z-10" />
              </motion.div>

              {/* Online indicator with pulse */}
              <motion.span
                className="absolute -top-1 -end-1 w-4 h-4 bg-green-400 rounded-full border-2 border-white dark:border-gray-900"
                animate={{
                  scale: [1, 1.2, 1],
                }}
                transition={{
                  duration: 1.5,
                  repeat: Infinity,
                  ease: 'easeInOut',
                }}
              />
            </motion.button>
          )}

          {/* Mini chat panel with enhanced entrance animation */}
          <AnimatePresence>
            {isChatOpen && (
              <motion.div
                initial={{ opacity: 0, y: 40, scale: 0.8, rotateX: -15 }}
                animate={{ opacity: 1, y: 0, scale: 1, rotateX: 0 }}
                exit={{ opacity: 0, y: 40, scale: 0.8, rotateX: 15 }}
                transition={{
                  type: 'spring',
                  stiffness: 300,
                  damping: 25,
                  opacity: { duration: 0.2 },
                }}
                className="fixed bottom-5 start-5 z-50 w-80 h-[420px] bg-white dark:bg-gray-800 rounded-2xl shadow-2xl border border-teal-200/50 dark:border-teal-800/50 flex flex-col overflow-hidden"
                style={{ transformStyle: 'preserve-3d' }}
                dir={isAr ? 'rtl' : 'ltr'}
              >
                {/* Chat header with animated character */}
                <motion.div
                  initial={{ opacity: 0 }}
                  animate={{ opacity: 1 }}
                  transition={{ delay: 0.2 }}
                  className="flex items-center justify-between px-4 py-3 bg-gradient-to-r from-teal-500 to-cyan-600 text-white relative overflow-hidden"
                >
                  {/* Animated background glow */}
                  <motion.div
                    className="absolute inset-0 bg-gradient-to-r from-teal-400/30 to-cyan-500/30"
                    animate={{
                      x: ['-100%', '100%'],
                    }}
                    transition={{
                      duration: 3,
                      repeat: Infinity,
                      ease: 'linear',
                    }}
                  />

                  <div className="flex items-center gap-2 relative z-10">
                    <motion.div
                      animate={{
                        rotate: [0, 10, -10, 0],
                        scale: [1, 1.1, 1],
                      }}
                      transition={{
                        duration: 2,
                        repeat: Infinity,
                        ease: 'easeInOut',
                      }}
                    >
                      <MasarIconCompact size={22} className="text-white" />
                    </motion.div>
                    <div>
                      <p className="text-sm font-bold">{isAr ? 'مسار' : 'Masar'}</p>
                      <p className="text-[10px] opacity-80">{isAr ? 'مساعدك الذكي' : 'Your AI companion'}</p>
                    </div>
                  </div>
                  <motion.button
                    onClick={() => setIsChatOpen(false)}
                    className="text-white/80 hover:text-white relative z-10"
                    whileHover={{ scale: 1.1, rotate: 90 }}
                    whileTap={{ scale: 0.9 }}
                  >
                    <X className="w-4 h-4" />
                  </motion.button>
                </motion.div>

                {/* Chat messages */}
                <div ref={chatScrollRef} className="flex-1 overflow-y-auto p-3 space-y-2.5">
                  {chatMessages.length === 0 && (
                    <div className="text-center py-6 text-gray-400 dark:text-gray-500">
                      <MasarIconCompact size={32} className="mx-auto mb-2 text-teal-400" />
                      <p className="text-xs">{isAr ? 'مرحباً! كيف أقدر أساعدك اليوم؟' : 'Hi! How can I help you today?'}</p>
                    </div>
                  )}
                  {chatMessages.map((msg, i) => (
                    <div key={i} className={`flex ${msg.role === 'user' ? 'justify-end' : 'justify-start'}`}>
                      <div className={`max-w-[80%] rounded-xl px-3 py-2 text-xs leading-relaxed ${
                        msg.role === 'user'
                          ? 'bg-teal-600 text-white rounded-br-sm'
                          : 'bg-gray-100 dark:bg-gray-700 text-gray-800 dark:text-gray-200 rounded-bl-sm'
                      }`}>
                        <p className="whitespace-pre-wrap">{msg.content}</p>
                      </div>
                    </div>
                  ))}
                  {isChatLoading && (
                    <div className="flex justify-start">
                      <div className="bg-gray-100 dark:bg-gray-700 rounded-xl px-3 py-2">
                        <div className="flex gap-1">
                          <span className="w-1.5 h-1.5 bg-gray-400 rounded-full animate-bounce" style={{ animationDelay: '0ms' }} />
                          <span className="w-1.5 h-1.5 bg-gray-400 rounded-full animate-bounce" style={{ animationDelay: '150ms' }} />
                          <span className="w-1.5 h-1.5 bg-gray-400 rounded-full animate-bounce" style={{ animationDelay: '300ms' }} />
                        </div>
                      </div>
                    </div>
                  )}
                </div>

                {/* Chat input */}
                <div className="flex gap-2 p-3 border-t dark:border-gray-700">
                  <input
                    type="text"
                    value={chatInput}
                    onChange={(e) => setChatInput(e.target.value)}
                    onKeyDown={(e) => e.key === 'Enter' && !e.shiftKey && sendChatMessage()}
                    placeholder={isAr ? 'اكتب رسالتك...' : 'Type a message...'}
                    className="flex-1 border rounded-lg px-3 py-2 text-xs focus:outline-none focus:ring-2 focus:ring-teal-500 dark:bg-gray-700 dark:border-gray-600 dark:text-white"
                    disabled={isChatLoading}
                  />
                  <button
                    onClick={sendChatMessage}
                    disabled={!chatInput.trim() || isChatLoading}
                    className="w-8 h-8 rounded-lg bg-teal-600 hover:bg-teal-700 disabled:opacity-40 text-white flex items-center justify-center transition-colors"
                  >
                    <Send className="w-3.5 h-3.5" />
                  </button>
                </div>
              </motion.div>
            )}
          </AnimatePresence>
        </>
      )}
    </>
  );
}

// Export helper function to trigger card completion event
export function notifyCardCompleted() {
  if (typeof window !== "undefined") {
    window.dispatchEvent(new CustomEvent("masar:cardCompleted"));
  }
}