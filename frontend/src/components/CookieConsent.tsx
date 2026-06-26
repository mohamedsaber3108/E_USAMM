/**
 * Cookie Consent Banner Component
 * GDPR-compliant cookie consent management
 */

import { useState, useEffect } from "react";
import { motion, AnimatePresence } from "framer-motion";
import {
  loadConsentSettings,
  saveConsentSettings,
  hasAnalyticsConsent,
} from "@/lib/analytics";

interface CookieConsentProps {
  onAccept?: () => void;
  onDecline?: () => void;
}

export function CookieConsent({ onAccept, onDecline }: CookieConsentProps) {
  const [isVisible, setIsVisible] = useState(false);
  const [showSettings, setShowSettings] = useState(false);
  const [settings, setSettings] = useState({
    analytics: false,
    marketing: false,
    functional: true, // Always required
  });

  // Check if consent has already been given
  useEffect(() => {
    const storedConsent = loadConsentSettings();
    // Show banner if no consent decision has been made
    if (storedConsent.analytics === "pending") {
      // Small delay to prevent flash on page load
      const timer = setTimeout(() => setIsVisible(true), 1000);
      return () => clearTimeout(timer);
    }
  }, []);

  const handleAcceptAll = () => {
    saveConsentSettings({
      analytics: "granted",
      marketing: "granted",
      functional: "granted",
    });
    setIsVisible(false);
    onAccept?.();
  };

  const handleDeclineAll = () => {
    saveConsentSettings({
      analytics: "denied",
      marketing: "denied",
      functional: "granted",
    });
    setIsVisible(false);
    onDecline?.();
  };

  const handleSaveSettings = () => {
    saveConsentSettings({
      analytics: settings.analytics ? "granted" : "denied",
      marketing: settings.marketing ? "granted" : "denied",
      functional: "granted",
    });
    setIsVisible(false);
    if (settings.analytics) {
      onAccept?.();
    } else {
      onDecline?.();
    }
  };

  const handleToggleSetting = (key: "analytics" | "marketing") => {
    setSettings((prev) => ({
      ...prev,
      [key]: !prev[key],
    }));
  };

  if (!isVisible) return null;

  return (
    <AnimatePresence>
      <motion.div
        initial={{ opacity: 0, y: 100 }}
        animate={{ opacity: 1, y: 0 }}
        exit={{ opacity: 0, y: 100 }}
        transition={{ duration: 0.3, ease: "easeOut" }}
        className="fixed bottom-0 left-0 right-0 z-50 p-4 md:p-6"
        role="dialog"
        aria-labelledby="cookie-consent-title"
        aria-describedby="cookie-consent-description"
      >
        <div className="mx-auto max-w-4xl">
          <div className="bg-white dark:bg-gray-800 rounded-lg shadow-2xl border border-gray-200 dark:border-gray-700 overflow-hidden">
            {!showSettings ? (
              // Main consent view
              <div className="p-4 md:p-6">
                <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-4">
                  <div className="flex-1">
                    <h2
                      id="cookie-consent-title"
                      className="text-lg font-semibold text-gray-900 dark:text-white mb-2"
                    >
                      🍪 We value your privacy
                    </h2>
                    <p
                      id="cookie-consent-description"
                      className="text-sm text-gray-600 dark:text-gray-300"
                    >
                      We use cookies to enhance your experience, analyze site
                      traffic, and personalize content. By clicking "Accept
                      All", you consent to our use of cookies. You can customize
                      your preferences or decline non-essential cookies.
                    </p>
                  </div>
                  <div className="flex flex-col sm:flex-row gap-2 md:gap-3">
                    <button
                      onClick={() => setShowSettings(true)}
                      className="px-4 py-2 text-sm font-medium text-gray-700 dark:text-gray-200 bg-gray-100 dark:bg-gray-700 rounded-lg hover:bg-gray-200 dark:hover:bg-gray-600 transition-colors"
                    >
                      Customize
                    </button>
                    <button
                      onClick={handleDeclineAll}
                      className="px-4 py-2 text-sm font-medium text-gray-700 dark:text-gray-200 bg-gray-100 dark:bg-gray-700 rounded-lg hover:bg-gray-200 dark:hover:bg-gray-600 transition-colors"
                    >
                      Decline
                    </button>
                    <button
                      onClick={handleAcceptAll}
                      className="px-4 py-2 text-sm font-medium text-white bg-primary-600 rounded-lg hover:bg-primary-700 transition-colors"
                    >
                      Accept All
                    </button>
                  </div>
                </div>
                <p className="mt-3 text-xs text-gray-500 dark:text-gray-400">
                  By continuing to use this site, you agree to our{" "}
                  <a
                    href="/privacy-policy"
                    className="underline hover:text-primary-600 dark:hover:text-primary-400"
                  >
                    Privacy Policy
                  </a>{" "}
                  and{" "}
                  <a
                    href="/terms-of-service"
                    className="underline hover:text-primary-600 dark:hover:text-primary-400"
                  >
                    Terms of Service
                  </a>
                  .
                </p>
              </div>
            ) : (
              // Settings view
              <div className="p-4 md:p-6">
                <h2 className="text-lg font-semibold text-gray-900 dark:text-white mb-4">
                  Cookie Preferences
                </h2>
                <div className="space-y-4">
                  {/* Functional cookies - always on */}
                  <div className="flex items-start gap-3">
                    <div className="flex items-center h-5">
                      <input
                        type="checkbox"
                        checked
                        disabled
                        className="w-4 h-4 rounded border-gray-300 text-primary-600 cursor-not-allowed opacity-60"
                        aria-describedby="functional-description"
                      />
                    </div>
                    <div className="flex-1">
                      <label className="text-sm font-medium text-gray-900 dark:text-white">
                        Functional Cookies{" "}
                        <span className="text-xs text-gray-500">
                          (Required)
                        </span>
                      </label>
                      <p
                        id="functional-description"
                        className="text-xs text-gray-500 dark:text-gray-400"
                      >
                        Essential for the website to function. Cannot be
                        disabled.
                      </p>
                    </div>
                  </div>

                  {/* Analytics cookies */}
                  <div className="flex items-start gap-3">
                    <div className="flex items-center h-5">
                      <input
                        type="checkbox"
                        id="analytics-cookies"
                        checked={settings.analytics}
                        onChange={() => handleToggleSetting("analytics")}
                        className="w-4 h-4 rounded border-gray-300 text-primary-600 focus:ring-primary-500 cursor-pointer"
                        aria-describedby="analytics-description"
                      />
                    </div>
                    <div className="flex-1">
                      <label
                        htmlFor="analytics-cookies"
                        className="text-sm font-medium text-gray-900 dark:text-white cursor-pointer"
                      >
                        Analytics Cookies
                      </label>
                      <p
                        id="analytics-description"
                        className="text-xs text-gray-500 dark:text-gray-400"
                      >
                        Help us understand how visitors interact with our
                        website. Used to improve the user experience.
                      </p>
                    </div>
                  </div>

                  {/* Marketing cookies */}
                  <div className="flex items-start gap-3">
                    <div className="flex items-center h-5">
                      <input
                        type="checkbox"
                        id="marketing-cookies"
                        checked={settings.marketing}
                        onChange={() => handleToggleSetting("marketing")}
                        className="w-4 h-4 rounded border-gray-300 text-primary-600 focus:ring-primary-500 cursor-pointer"
                        aria-describedby="marketing-description"
                      />
                    </div>
                    <div className="flex-1">
                      <label
                        htmlFor="marketing-cookies"
                        className="text-sm font-medium text-gray-900 dark:text-white cursor-pointer"
                      >
                        Marketing Cookies
                      </label>
                      <p
                        id="marketing-description"
                        className="text-xs text-gray-500 dark:text-gray-400"
                      >
                        Used to deliver relevant advertisements and track
                        campaign performance.
                      </p>
                    </div>
                  </div>
                </div>

                <div className="flex flex-col sm:flex-row gap-2 mt-6">
                  <button
                    onClick={() => setShowSettings(false)}
                    className="px-4 py-2 text-sm font-medium text-gray-700 dark:text-gray-200 bg-gray-100 dark:bg-gray-700 rounded-lg hover:bg-gray-200 dark:hover:bg-gray-600 transition-colors"
                  >
                    Back
                  </button>
                  <button
                    onClick={handleSaveSettings}
                    className="px-4 py-2 text-sm font-medium text-white bg-primary-600 rounded-lg hover:bg-primary-700 transition-colors"
                  >
                    Save Preferences
                  </button>
                </div>
              </div>
            )}
          </div>
        </div>
      </motion.div>
    </AnimatePresence>
  );
}

// Hook to check consent status in other components
export function useCookieConsent() {
  const [hasConsent, setHasConsent] = useState(false);

  useEffect(() => {
    setHasConsent(hasAnalyticsConsent());
  }, []);

  return hasConsent;
}

export default CookieConsent;
