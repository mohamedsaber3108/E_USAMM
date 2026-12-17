import { useEffect, useState } from 'react';
import { motion } from '@/lib/motion';
import UsamLogo from "@/components/brand/UsamLogo";
import { useTranslation } from 'react-i18next';
import { liveRegionsEnabled } from '@/components/ui/status-region';

interface LoadingSpinnerProps {
  size?: number;
  className?: string;
}

// Hooks live in their own component so the flag-off render calls no extra hook.
// The status region mounts empty; the label is set right after mount so screen readers announce it.
function LiveSpinner({ className }: { className: string }) {
  const { t } = useTranslation();
  const [label, setLabel] = useState('');
  useEffect(() => {
    setLabel(t('wt14.loading'));
  }, [t]);
  return (
    <div className={`flex flex-col items-center justify-center min-h-screen ${className}`}>
      <motion.div
        animate={{ opacity: [0.4, 1, 0.4], scale: [0.95, 1, 0.95] }}
        transition={{ duration: 1.5, repeat: Infinity, ease: 'easeInOut' }}
      >
        <UsamLogo height={40} decorative />
      </motion.div>
      <span role="status" aria-live="polite" className="mt-3 text-sm text-muted-foreground">{label}</span>
    </div>
  );
}

export default function LoadingSpinner({ className = '' }: LoadingSpinnerProps) {
  if (liveRegionsEnabled()) return <LiveSpinner className={className} />;

  return (
    <div className={`flex items-center justify-center min-h-screen ${className}`}>
      <motion.div
        animate={{ opacity: [0.4, 1, 0.4], scale: [0.95, 1, 0.95] }}
        transition={{ duration: 1.5, repeat: Infinity, ease: 'easeInOut' }}
      >
        <UsamLogo height={40} decorative />
      </motion.div>
    </div>
  );
}

// Inline loading spinner for use within components
export function InlineSpinner({ size = 20, className = '' }: LoadingSpinnerProps) {
  return (
    <motion.div
      animate={{ rotate: 360 }}
      transition={{
        duration: 1,
        repeat: Infinity,
        ease: 'linear',
      }}
      style={{ width: size, height: size }}
      className={`inline-block ${className}`}
    >
      <svg
        width={size}
        height={size}
        viewBox="0 0 40 40"
        fill="none"
        xmlns="http://www.w3.org/2000/svg"
        className="text-current"
      >
        <circle
          cx="20"
          cy="20"
          r="16"
          stroke="currentColor"
          strokeOpacity="0.2"
          strokeWidth="4"
        />
        <path
          d="M36 20c0-8.837-7.163-16-16-16"
          stroke="currentColor"
          strokeWidth="4"
          strokeLinecap="round"
        />
      </svg>
    </motion.div>
  );
}

// Pulse loading indicator
export function PulseLoader({ className = '' }: { className?: string }) {
  return (
    <div className={`flex items-center gap-1 ${className}`}>
      {[0, 1, 2].map((i) => (
        <motion.div
          key={i}
          className="w-2 h-2 rounded-full bg-teal-700"
          animate={{
            opacity: [0.3, 1, 0.3],
            scale: [0.9, 1, 0.9],
          }}
          transition={{
            duration: 0.8,
            repeat: Infinity,
            delay: i * 0.15,
            ease: 'easeInOut',
          }}
        />
      ))}
    </div>
  );
}

// Skeleton loading animation
export function Skeleton({ className = '' }: { className?: string }) {
  return (
    <motion.div
      className={`bg-gradient-to-r from-muted via-muted-foreground/10 to-muted bg-[length:200%_100%] rounded ${className}`}
      animate={{
        backgroundPosition: ['0% 0%', '200% 0%'],
      }}
      transition={{
        duration: 1.5,
        repeat: Infinity,
        ease: 'linear',
      }}
    />
  );
}