/**
 * Custom hooks for analytics tracking
 */

import { useEffect, useRef } from "react";
import { useLocation } from "react-router-dom";
import {
  trackPageView,
  initAnalytics,
  setupSessionTracking,
  trackWebVitals,
  hasAnalyticsConsent,
} from "@/lib/analytics";

/**
 * Hook to initialize analytics on app mount
 */
export function useAnalyticsInit() {
  useEffect(() => {
    // Initialize Google Analytics
    initAnalytics();

    // Setup session tracking
    setupSessionTracking();

    // Track web vitals
    trackWebVitals();
  }, []);
}

/**
 * Hook to track page views on route changes
 */
export function usePageTracking() {
  const location = useLocation();
  const prevPathRef = useRef<string>("");

  useEffect(() => {
    // Only track if path has changed
    if (location.pathname !== prevPathRef.current) {
      prevPathRef.current = location.pathname;

      // Small delay to ensure page title is updated
      setTimeout(() => {
        trackPageView(location.pathname + location.search);
      }, 100);
    }
  }, [location]);
}

/**
 * Hook to track time spent on a page
 */
export function useTimeOnPage(pageName: string) {
  const startTimeRef = useRef<number>(Date.now());

  useEffect(() => {
    startTimeRef.current = Date.now();

    return () => {
      if (hasAnalyticsConsent()) {
        const timeSpent = Math.floor(
          (Date.now() - startTimeRef.current) / 1000,
        );
        // Track time spent when leaving the page
        import("@/lib/analytics").then(({ trackEvent }) => {
          trackEvent("time_on_page", {
            page_name: pageName,
            time_seconds: timeSpent,
          });
        });
      }
    };
  }, [pageName]);
}

/**
 * Hook to track scroll depth
 */
export function useScrollTracking(contentId: string) {
  const trackedMilestonesRef = useRef<Set<number>>(new Set());

  useEffect(() => {
    const handleScroll = () => {
      if (!hasAnalyticsConsent()) return;

      const scrollTop = window.scrollY;
      const docHeight =
        document.documentElement.scrollHeight - window.innerHeight;
      const scrollPercent = Math.floor((scrollTop / docHeight) * 100);

      // Track at 25%, 50%, 75%, 90% milestones
      const milestones = [25, 50, 75, 90];

      milestones.forEach((milestone) => {
        if (
          scrollPercent >= milestone &&
          !trackedMilestonesRef.current.has(milestone)
        ) {
          trackedMilestonesRef.current.add(milestone);
          import("@/lib/analytics").then(({ trackEvent }) => {
            trackEvent("scroll_depth", {
              content_id: contentId,
              scroll_percent: milestone,
            });
          });
        }
      });
    };

    window.addEventListener("scroll", handleScroll, { passive: true });

    return () => {
      window.removeEventListener("scroll", handleScroll);
    };
  }, [contentId]);
}

/**
 * Hook to track outbound link clicks
 */
export function useOutboundLinkTracking() {
  useEffect(() => {
    const handleClick = (e: MouseEvent) => {
      if (!hasAnalyticsConsent()) return;

      const target = e.target as HTMLElement;
      const link = target.closest("a");

      if (link && link.hostname !== window.location.hostname) {
        import("@/lib/analytics").then(({ trackEvent }) => {
          trackEvent("outbound_link", {
            link_url: link.href,
            link_text: link.textContent || "",
          });
        });
      }
    };

    document.addEventListener("click", handleClick);

    return () => {
      document.removeEventListener("click", handleClick);
    };
  }, []);
}

export default {
  useAnalyticsInit,
  usePageTracking,
  useTimeOnPage,
  useScrollTracking,
  useOutboundLinkTracking,
};
