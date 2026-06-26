/**
 * Analytics tracking utilities for Google Analytics 4
 * Includes GDPR-compliant consent management
 */

// GA4 Measurement ID - should be set via environment variable
const GA_MEASUREMENT_ID = import.meta.env.VITE_GA_MEASUREMENT_ID || "";

// Consent state
type ConsentState = "granted" | "denied" | "pending";

interface ConsentSettings {
  analytics: ConsentState;
  marketing: ConsentState;
  functional: ConsentState;
}

// Default consent state (pending until user makes a choice)
let consentSettings: ConsentSettings = {
  analytics: "pending",
  marketing: "pending",
  functional: "granted", // Functional cookies are always allowed
};

// Check if consent has been given
export const hasAnalyticsConsent = (): boolean => {
  return consentSettings.analytics === "granted";
};

// Load consent from localStorage
export const loadConsentSettings = (): ConsentSettings => {
  try {
    const stored = localStorage.getItem("cookie-consent");
    if (stored) {
      const parsed = JSON.parse(stored);
      consentSettings = { ...consentSettings, ...parsed };
      return consentSettings;
    }
  } catch (error) {
    console.error("Failed to load consent settings:", error);
  }
  return consentSettings;
};

// Save consent to localStorage
export const saveConsentSettings = (
  settings: Partial<ConsentSettings>,
): void => {
  consentSettings = { ...consentSettings, ...settings };
  try {
    localStorage.setItem("cookie-consent", JSON.stringify(consentSettings));
    // Update GA consent mode
    updateConsentMode();
  } catch (error) {
    console.error("Failed to save consent settings:", error);
  }
};

// Update Google Analytics consent mode
const updateConsentMode = (): void => {
  if (typeof window !== "undefined" && window.gtag) {
    window.gtag("consent", "update", {
      analytics_storage: consentSettings.analytics,
      ad_storage: consentSettings.marketing,
      functionality_storage: consentSettings.functional,
    });
  }
};

// Declare gtag type on window
declare global {
  interface Window {
    gtag: (
      command: string,
      action: string,
      params?: Record<string, unknown>,
    ) => void;
    dataLayer: Record<string, unknown>[];
  }
}

// Initialize Google Analytics
export const initAnalytics = (): void => {
  if (!GA_MEASUREMENT_ID) {
    return;
  }

  // Load stored consent
  loadConsentSettings();

  // Create script elements
  const script = document.createElement("script");
  script.async = true;
  script.src = `https://www.googletagmanager.com/gtag/js?id=${GA_MEASUREMENT_ID}`;
  document.head.appendChild(script);

  // Initialize dataLayer and gtag function
  window.dataLayer = window.dataLayer || [];
  window.gtag = function gtag(...args: unknown[]) {
    window.dataLayer.push(args as unknown as Record<string, unknown>);
  };

  // Set default consent mode (denied until user consents)
  window.gtag("consent", "default", {
    analytics_storage:
      consentSettings.analytics === "granted" ? "granted" : "denied",
    ad_storage: consentSettings.marketing === "granted" ? "granted" : "denied",
    functionality_storage: "granted",
    wait_for_update: 500, // Wait 500ms for consent update
  });

  // Initialize GA4
  window.gtag("js", new Date().toISOString());
  window.gtag("config", GA_MEASUREMENT_ID, {
    send_page_view: false, // We'll send page views manually
    cookie_flags: "SameSite=None;Secure",
  });
};

// ─── Page View Tracking ───────────────────────────────────────────────────

export const trackPageView = (path: string, title?: string): void => {
  if (!hasAnalyticsConsent() || !window.gtag) return;

  window.gtag("event", "page_view", {
    page_path: path,
    page_title: title || document.title,
  });
};

// ─── Event Tracking ────────────────────────────────────────────────────────

interface EventParams {
  [key: string]: string | number | boolean | undefined;
}

// Generic event tracking
export const trackEvent = (eventName: string, params?: EventParams): void => {
  if (!hasAnalyticsConsent() || !window.gtag) return;

  window.gtag("event", eventName, params);
};

// ─── Course Events ─────────────────────────────────────────────────────────

export const trackCourseEnrollment = (
  courseId: string,
  courseName: string,
): void => {
  trackEvent("course_enrollment", {
    course_id: courseId,
    course_name: courseName,
    timestamp: new Date().toISOString(),
  });
};

export const trackCourseStart = (courseId: string, lessonId: string): void => {
  trackEvent("course_start", {
    course_id: courseId,
    lesson_id: lessonId,
  });
};

export const trackLessonComplete = (
  courseId: string,
  lessonId: string,
  lessonName: string,
  duration: number, // in seconds
): void => {
  trackEvent("lesson_complete", {
    course_id: courseId,
    lesson_id: lessonId,
    lesson_name: lessonName,
    duration_seconds: duration,
  });
};

export const trackCourseComplete = (
  courseId: string,
  courseName: string,
): void => {
  trackEvent("course_complete", {
    course_id: courseId,
    course_name: courseName,
    timestamp: new Date().toISOString(),
  });
};

export const trackCourseProgress = (
  courseId: string,
  progressPercent: number,
): void => {
  // Only track at 25%, 50%, 75%, 100% milestones
  const milestones = [25, 50, 75, 100];
  if (!milestones.includes(progressPercent)) return;

  trackEvent("course_progress", {
    course_id: courseId,
    progress_percent: progressPercent,
  });
};

// ─── Certificate Events ────────────────────────────────────────────────────

export const trackCertificateEarned = (
  certificateId: string,
  courseId: string,
  courseName: string,
): void => {
  trackEvent("certificate_earned", {
    certificate_id: certificateId,
    course_id: courseId,
    course_name: courseName,
    timestamp: new Date().toISOString(),
  });
};

export const trackCertificateDownload = (
  certificateId: string,
  courseId: string,
): void => {
  trackEvent("certificate_download", {
    certificate_id: certificateId,
    course_id: courseId,
    timestamp: new Date().toISOString(),
  });
};

export const trackCertificateShare = (
  certificateId: string,
  platform: "linkedin" | "twitter" | "facebook" | "link",
): void => {
  trackEvent("certificate_share", {
    certificate_id: certificateId,
    platform,
  });
};

export const trackCertificateVerify = (certificateId: string): void => {
  trackEvent("certificate_verify", {
    certificate_id: certificateId,
  });
};

// ─── AI Coach Events ───────────────────────────────────────────────────────

export const trackAIInteraction = (
  interactionType: "question" | "hint" | "explanation" | "quiz_help",
  courseId?: string,
): void => {
  trackEvent("ai_interaction", {
    interaction_type: interactionType,
    course_id: courseId,
  });
};

export const trackAIConversationStart = (topic?: string): void => {
  trackEvent("ai_conversation_start", {
    topic,
  });
};

export const trackAIConversationEnd = (
  messageCount: number,
  durationSeconds: number,
): void => {
  trackEvent("ai_conversation_end", {
    message_count: messageCount,
    duration_seconds: durationSeconds,
  });
};

// ─── User Engagement Events ────────────────────────────────────────────────

export const trackSignUp = (method: "email" | "google" | "github"): void => {
  trackEvent("sign_up", {
    method,
  });
};

export const trackLogin = (method: "email" | "google" | "github"): void => {
  trackEvent("login", {
    method,
  });
};

export const trackLogout = (): void => {
  trackEvent("logout");
};

export const trackSearch = (searchTerm: string, resultsCount: number): void => {
  trackEvent("search", {
    search_term: searchTerm,
    results_count: resultsCount,
  });
};

// ─── Gamification Events ───────────────────────────────────────────────────

export const trackBadgeEarned = (badgeId: string, badgeName: string): void => {
  trackEvent("badge_earned", {
    badge_id: badgeId,
    badge_name: badgeName,
  });
};

export const trackStreakMilestone = (streakDays: number): void => {
  trackEvent("streak_milestone", {
    streak_days: streakDays,
  });
};

export const trackLeaderboardView = (userRank?: number): void => {
  trackEvent("leaderboard_view", {
    user_rank: userRank,
  });
};

// ─── Error Tracking ────────────────────────────────────────────────────────

export const trackError = (
  errorType: string,
  errorMessage: string,
  errorContext?: Record<string, unknown>,
): void => {
  trackEvent("error", {
    error_type: errorType,
    error_message: errorMessage,
    ...errorContext,
  });
};

// ─── Performance Tracking ──────────────────────────────────────────────────

export const trackPerformance = (
  metricName: string,
  value: number,
  unit: "ms" | "bytes" | "count",
): void => {
  trackEvent("performance", {
    metric_name: metricName,
    value,
    unit,
  });
};

// Track web vitals
export const trackWebVitals = (): void => {
  if (!hasAnalyticsConsent() || typeof window === "undefined") return;

  // Use PerformanceObserver for Core Web Vitals
  if ("PerformanceObserver" in window) {
    // Largest Contentful Paint
    try {
      const lcpObserver = new PerformanceObserver((list) => {
        const entries = list.getEntries();
        const lastEntry = entries[entries.length - 1];
        trackPerformance("LCP", lastEntry.startTime, "ms");
      });
      lcpObserver.observe({ type: "largest-contentful-paint", buffered: true });
    } catch (e) {
      // LCP not supported
    }

    // First Input Delay
    try {
      const fidObserver = new PerformanceObserver((list) => {
        const entries = list.getEntries();
        entries.forEach((entry) => {
          if ("processingStart" in entry) {
            trackPerformance(
              "FID",
              (entry.processingStart as number) - entry.startTime,
              "ms",
            );
          }
        });
      });
      fidObserver.observe({ type: "first-input", buffered: true });
    } catch (e) {
      // FID not supported
    }

    // Cumulative Layout Shift
    try {
      let clsValue = 0;
      const clsObserver = new PerformanceObserver((list) => {
        for (const entry of list.getEntries()) {
          if (
            "value" in entry &&
            !(entry as { hadRecentInput?: boolean }).hadRecentInput
          ) {
            clsValue += entry.value as number;
          }
        }
        trackPerformance("CLS", clsValue * 1000, "ms");
      });
      clsObserver.observe({ type: "layout-shift", buffered: true });
    } catch (e) {
      // CLS not supported
    }
  }
};

// ─── Session Tracking ──────────────────────────────────────────────────────

let sessionStartTime: Date | null = null;

export const startSession = (): void => {
  sessionStartTime = new Date();
  trackEvent("session_start");
};

export const endSession = (): void => {
  if (sessionStartTime) {
    const duration = Math.floor(
      (new Date().getTime() - sessionStartTime.getTime()) / 1000,
    );
    trackEvent("session_end", {
      duration_seconds: duration,
    });
    sessionStartTime = null;
  }
};

// Track session on page visibility change
export const setupSessionTracking = (): void => {
  if (typeof window === "undefined") return;

  // Start session on page load
  startSession();

  // Track session on page hide
  document.addEventListener("visibilitychange", () => {
    if (document.visibilityState === "hidden") {
      endSession();
    } else if (document.visibilityState === "visible") {
      startSession();
    }
  });

  // Track before unload
  window.addEventListener("beforeunload", () => {
    endSession();
  });
};

// ─── Export All ────────────────────────────────────────────────────────────

export default {
  initAnalytics,
  hasAnalyticsConsent,
  loadConsentSettings,
  saveConsentSettings,
  trackPageView,
  trackEvent,
  trackCourseEnrollment,
  trackCourseStart,
  trackLessonComplete,
  trackCourseComplete,
  trackCourseProgress,
  trackCertificateEarned,
  trackCertificateDownload,
  trackCertificateShare,
  trackCertificateVerify,
  trackAIInteraction,
  trackAIConversationStart,
  trackAIConversationEnd,
  trackSignUp,
  trackLogin,
  trackLogout,
  trackSearch,
  trackBadgeEarned,
  trackStreakMilestone,
  trackLeaderboardView,
  trackError,
  trackPerformance,
  trackWebVitals,
  startSession,
  endSession,
  setupSessionTracking,
};
