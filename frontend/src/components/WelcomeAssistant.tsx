import { useState, useEffect } from "react";
import { useTranslation } from "react-i18next";
import { motion, AnimatePresence } from "framer-motion";
import { X, Sparkles } from "lucide-react";
import client from "@/api/client";

interface WelcomeMessage {
  message: string;
  message_ar: string;
  category: string;
  display_frequency: number;
}

const DISMISSED_KEY = "masar_dismissed_messages";

export default function WelcomeAssistant() {
  const { i18n } = useTranslation();
  const [message, setMessage] = useState<WelcomeMessage | null>(null);
  const [isVisible, setIsVisible] = useState(false);
  const [isDismissed, setIsDismissed] = useState(false);

  useEffect(() => {
    const fetchMessage = async () => {
      try {
        const response = await client.get("/marketing/welcome/");
        if (response.data?.message) {
          const msg = response.data;
          const dismissed = getDismissedMessages();
          const msgKey = msg.message.substring(0, 50);
          
          if (!dismissed.includes(msgKey)) {
            setMessage(msg);
            setTimeout(() => setIsVisible(true), 1000);
          }
        }
      } catch (error) {
        console.error("Failed to fetch welcome message:", error);
      }
    };

    fetchMessage();
  }, []);

  const getDismissedMessages = (): string[] => {
    try {
      return JSON.parse(localStorage.getItem(DISMISSED_KEY) || "[]");
    } catch {
      return [];
    }
  };

  const handleDismiss = () => {
    if (message) {
      const msgKey = message.message.substring(0, 50);
      const dismissed = getDismissedMessages();
      dismissed.push(msgKey);
      localStorage.setItem(DISMISSED_KEY, JSON.stringify(dismissed.slice(-20)));
    }
    setIsVisible(false);
    setTimeout(() => setIsDismissed(true), 300);
  };

  if (isDismissed || !message) return null;

  const displayMessage = i18n.language === "ar" && message.message_ar 
    ? message.message_ar 
    : message.message;

  return (
    <AnimatePresence>
      {isVisible && (
        <motion.div
          initial={{ opacity: 0, y: 20, scale: 0.9 }}
          animate={{ opacity: 1, y: 0, scale: 1 }}
          exit={{ opacity: 0, y: 20, scale: 0.9 }}
          transition={{ duration: 0.3 }}
          className="fixed bottom-5 right-5 z-50 max-w-xs"
        >
          <div className="relative bg-gradient-to-br from-primary/10 to-primary/5 dark:from-primary/20 dark:to-primary/10 rounded-2xl shadow-lg border border-primary/20 dark:border-primary/30 p-4 backdrop-blur-sm">
            {/* Dismiss button */}
            <button
              onClick={handleDismiss}
              className="absolute -top-2 -right-2 w-6 h-6 bg-background dark:bg-background rounded-full shadow-md flex items-center justify-center hover:bg-muted transition-colors"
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
                  {displayMessage}
                </p>
              </div>
            </div>

            {/* Speech bubble tail */}
            <div className="absolute -bottom-2 right-6 w-4 h-4 bg-primary/5 dark:bg-primary/10 rotate-45 border-r border-b border-primary/20 dark:border-primary/30" />
          </div>
        </motion.div>
      )}
    </AnimatePresence>
  );
}