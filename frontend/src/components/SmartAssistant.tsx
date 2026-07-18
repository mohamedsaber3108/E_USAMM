import { useState, useEffect, useCallback, useRef } from "react";
import { useTranslation } from "react-i18next";
import { useLocation, useNavigate } from "react-router-dom";
import { motion, AnimatePresence } from "framer-motion";
import { X, ArrowRight, Sparkles } from "lucide-react";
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
    </>
  );
}

// Export helper function to trigger card completion event
export function notifyCardCompleted() {
  if (typeof window !== "undefined") {
    window.dispatchEvent(new CustomEvent("masar:cardCompleted"));
  }
}