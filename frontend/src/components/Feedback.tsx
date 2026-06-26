/**
 * Animated feedback components for success/error messages
 */

import { motion, AnimatePresence } from "framer-motion";
import { CheckCircle, XCircle, AlertTriangle, Info, X } from "lucide-react";
import { cn } from "@/lib/utils";
import { successMessageVariants } from "@/lib/animations";

// ─── Base Feedback Message ───────────────────────────────────────────────

interface FeedbackMessageProps {
  isVisible: boolean;
  type?: "success" | "error" | "warning" | "info";
  title?: string;
  message: string;
  onClose?: () => void;
  className?: string;
}

const typeConfig = {
  success: {
    icon: CheckCircle,
    bgColor: "bg-green-50",
    borderColor: "border-green-200",
    iconColor: "text-green-600",
    titleColor: "text-green-800",
    textColor: "text-green-700",
  },
  error: {
    icon: XCircle,
    bgColor: "bg-red-50",
    borderColor: "border-red-200",
    iconColor: "text-red-600",
    titleColor: "text-red-800",
    textColor: "text-red-700",
  },
  warning: {
    icon: AlertTriangle,
    bgColor: "bg-amber-50",
    borderColor: "border-amber-200",
    iconColor: "text-amber-600",
    titleColor: "text-amber-800",
    textColor: "text-amber-700",
  },
  info: {
    icon: Info,
    bgColor: "bg-blue-50",
    borderColor: "border-blue-200",
    iconColor: "text-blue-600",
    titleColor: "text-blue-800",
    textColor: "text-blue-700",
  },
};

export function FeedbackMessage({
  isVisible,
  type = "success",
  title,
  message,
  onClose,
  className,
}: FeedbackMessageProps) {
  const config = typeConfig[type];
  const Icon = config.icon;

  return (
    <AnimatePresence>
      {isVisible && (
        <motion.div
          className={cn(
            "flex items-start gap-3 p-4 rounded-lg border",
            config.bgColor,
            config.borderColor,
            className,
          )}
          variants={successMessageVariants}
          initial="initial"
          animate="animate"
          exit="exit"
          role="alert"
        >
          <Icon
            className={cn("w-5 h-5 flex-shrink-0 mt-0.5", config.iconColor)}
          />
          <div className="flex-1">
            {title && (
              <h4 className={cn("font-medium mb-1", config.titleColor)}>
                {title}
              </h4>
            )}
            <p className={cn("text-sm", config.textColor)}>{message}</p>
          </div>
          {onClose && (
            <button
              onClick={onClose}
              className={cn(
                "p-1 rounded-full hover:bg-black/5 transition-colors",
                config.iconColor,
              )}
              aria-label="Dismiss"
            >
              <X className="w-4 h-4" />
            </button>
          )}
        </motion.div>
      )}
    </AnimatePresence>
  );
}

// ─── Success Message ─────────────────────────────────────────────────────

export function SuccessMessage(props: Omit<FeedbackMessageProps, "type">) {
  return <FeedbackMessage {...props} type="success" />;
}

// ─── Error Message ───────────────────────────────────────────────────────

export function ErrorMessageAnimated(
  props: Omit<FeedbackMessageProps, "type">,
) {
  return <FeedbackMessage {...props} type="error" />;
}

// ─── Warning Message ─────────────────────────────────────────────────────

export function WarningMessage(props: Omit<FeedbackMessageProps, "type">) {
  return <FeedbackMessage {...props} type="warning" />;
}

// ─── Info Message ─────────────────────────────────────────────────────────

export function InfoMessage(props: Omit<FeedbackMessageProps, "type">) {
  return <FeedbackMessage {...props} type="info" />;
}

// ─── Toast Notification ───────────────────────────────────────────────────

interface ToastProps {
  isVisible: boolean;
  message: string;
  type?: "success" | "error" | "warning" | "info";
  onClose?: () => void;
  position?: "top-right" | "top-center" | "bottom-right";
}

const positionClasses = {
  "top-right": "fixed top-4 right-4 z-50",
  "top-center": "fixed top-4 left-1/2 -translate-x-1/2 z-50",
  "bottom-right": "fixed bottom-4 right-4 z-50",
};

export function Toast({
  isVisible,
  message,
  type = "success",
  onClose,
  position = "top-right",
}: ToastProps) {
  const config = typeConfig[type];
  const Icon = config.icon;

  return (
    <AnimatePresence>
      {isVisible && (
        <motion.div
          className={cn(
            "flex items-center gap-3 px-4 py-3 rounded-lg shadow-lg border",
            config.bgColor,
            config.borderColor,
            positionClasses[position],
          )}
          initial={{ opacity: 0, y: -20, scale: 0.95 }}
          animate={{ opacity: 1, y: 0, scale: 1 }}
          exit={{ opacity: 0, y: -10, scale: 0.95 }}
          transition={{ type: "spring", stiffness: 400, damping: 30 }}
          role="alert"
        >
          <Icon className={cn("w-5 h-5 flex-shrink-0", config.iconColor)} />
          <p className={cn("text-sm font-medium", config.textColor)}>
            {message}
          </p>
          {onClose && (
            <button
              onClick={onClose}
              className={cn(
                "p-1 rounded-full hover:bg-black/5 transition-colors ml-2",
                config.iconColor,
              )}
              aria-label="Dismiss"
            >
              <X className="w-4 h-4" />
            </button>
          )}
        </motion.div>
      )}
    </AnimatePresence>
  );
}

export default FeedbackMessage;
