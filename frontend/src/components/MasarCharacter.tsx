import { motion } from 'framer-motion';

/**
 * Masar Character — The USAM learning companion.
 *
 * A premium, minimal SVG character using brand teal colors.
 * Expressive through eyes (blinking, looking), mouth (smile variants),
 * and body language (breathing, waving, celebrating).
 */

export type MasarExpression =
  | 'idle'
  | 'happy'
  | 'excited'
  | 'thinking'
  | 'waving'
  | 'celebrating'
  | 'sleeping';

interface MasarCharacterProps {
  size?: number;
  expression?: MasarExpression;
  className?: string;
}

export function MasarCharacter({ size = 64, expression = 'idle', className = '' }: MasarCharacterProps) {
  const scale = size / 64;

  return (
    <motion.svg
      width={size}
      height={size}
      viewBox="0 0 64 64"
      fill="none"
      xmlns="http://www.w3.org/2000/svg"
      className={className}
      aria-hidden="true"
    >
      {/* Body glow aura */}
      <motion.circle
        cx="32"
        cy="34"
        r="26"
        fill="url(#masarGlow)"
        animate={{
          scale: [1, 1.05, 1],
          opacity: [0.3, 0.5, 0.3],
        }}
        transition={{
          duration: 3,
          repeat: Infinity,
          ease: 'easeInOut',
        }}
      />

      {/* Main body — rounded friendly shape */}
      <motion.ellipse
        cx="32"
        cy="36"
        rx="18"
        ry="20"
        fill="url(#masarBody)"
        animate={
          expression === 'celebrating'
            ? { scale: [1, 1.05, 0.97, 1.03, 1], y: [0, -3, 0, -2, 0] }
            : expression === 'waving'
            ? { rotate: [0, -3, 3, -2, 0] }
            : { scale: [1, 1.01, 1], y: [0, -1, 0] }
        }
        transition={{
          duration: expression === 'celebrating' ? 0.8 : 3,
          repeat: Infinity,
          ease: 'easeInOut',
          repeatDelay: expression === 'celebrating' ? 1 : 0,
        }}
        style={{ transformOrigin: '32px 36px' }}
      />

      {/* Inner body highlight */}
      <ellipse
        cx="32"
        cy="30"
        rx="14"
        ry="12"
        fill="url(#masarHighlight)"
        opacity="0.4"
      />

      {/* Face area */}
      <g>
        {/* Left eye */}
        <MasarEye cx={26} cy={32} expression={expression} side="left" />
        {/* Right eye */}
        <MasarEye cx={38} cy={32} expression={expression} side="right" />

        {/* Mouth */}
        <MasarMouth expression={expression} />
      </g>

      {/* Waving hand — only visible when waving */}
      {expression === 'waving' && (
        <motion.g
          animate={{ rotate: [0, 20, -10, 15, 0] }}
          transition={{ duration: 0.8, repeat: Infinity, repeatDelay: 2 }}
          style={{ transformOrigin: '48px 30px' }}
        >
          <ellipse cx="48" cy="26" rx="4" ry="5" fill="hsl(178, 55%, 45%)" />
        </motion.g>
      )}

      {/* Celebration sparkles */}
      {expression === 'celebrating' && (
        <>
          <motion.circle
            cx="14" cy="18" r="2"
            fill="#f59e0b"
            animate={{ scale: [0, 1.2, 0], opacity: [0, 1, 0], y: [0, -5, -10] }}
            transition={{ duration: 1.2, repeat: Infinity, delay: 0 }}
          />
          <motion.circle
            cx="50" cy="16" r="1.5"
            fill="#10b981"
            animate={{ scale: [0, 1.2, 0], opacity: [0, 1, 0], y: [0, -4, -8] }}
            transition={{ duration: 1.2, repeat: Infinity, delay: 0.3 }}
          />
          <motion.circle
            cx="22" cy="12" r="1.5"
            fill="#8b5cf6"
            animate={{ scale: [0, 1, 0], opacity: [0, 1, 0], y: [0, -6, -12] }}
            transition={{ duration: 1.2, repeat: Infinity, delay: 0.6 }}
          />
          <motion.path
            d="M52 22 L54 20 L53 23 L56 22 L53 24"
            stroke="#f59e0b"
            strokeWidth="1"
            fill="none"
            animate={{ opacity: [0, 1, 0], scale: [0.8, 1.2, 0.8] }}
            transition={{ duration: 1, repeat: Infinity, delay: 0.2 }}
            style={{ transformOrigin: '54px 22px' }}
          />
          <motion.path
            d="M10 24 L12 22 L11 25 L14 24 L11 26"
            stroke="#10b981"
            strokeWidth="1"
            fill="none"
            animate={{ opacity: [0, 1, 0], scale: [0.8, 1.2, 0.8] }}
            transition={{ duration: 1, repeat: Infinity, delay: 0.5 }}
            style={{ transformOrigin: '12px 24px' }}
          />
        </>
      )}

      {/* Learning cap accent — small detail on top */}
      <motion.path
        d="M26 18 Q32 12 38 18"
        stroke="hsl(178, 65%, 30%)"
        strokeWidth="2"
        strokeLinecap="round"
        fill="none"
        opacity="0.6"
        animate={
          expression === 'thinking'
            ? { y: [0, -2, 0] }
            : {}
        }
        transition={{ duration: 2, repeat: Infinity }}
      />

      {/* Gradient definitions */}
      <defs>
        <radialGradient id="masarGlow" cx="0.5" cy="0.4" r="0.6">
          <stop offset="0%" stopColor="hsl(178, 60%, 50%)" stopOpacity="0.3" />
          <stop offset="100%" stopColor="hsl(178, 60%, 50%)" stopOpacity="0" />
        </radialGradient>
        <linearGradient id="masarBody" x1="0.5" y1="0" x2="0.5" y2="1">
          <stop offset="0%" stopColor="hsl(178, 55%, 45%)" />
          <stop offset="100%" stopColor="hsl(178, 65%, 30%)" />
        </linearGradient>
        <radialGradient id="masarHighlight" cx="0.5" cy="0.3" r="0.7">
          <stop offset="0%" stopColor="hsl(178, 50%, 65%)" stopOpacity="0.6" />
          <stop offset="100%" stopColor="hsl(178, 50%, 65%)" stopOpacity="0" />
        </radialGradient>
      </defs>
    </motion.svg>
  );
}

function MasarEye({ cx, cy, expression, side }: { cx: number; cy: number; expression: MasarExpression; side: 'left' | 'right' }) {
  const isBlinking = expression === 'idle' || expression === 'happy' || expression === 'thinking';
  const isHappy = expression === 'happy' || expression === 'celebrating';
  const isSleeping = expression === 'sleeping';
  const isExcited = expression === 'excited';

  if (isSleeping) {
    return (
      <motion.path
        d={`M${cx - 3} ${cy} Q${cx} ${cy + 2} ${cx + 3} ${cy}`}
        stroke="white"
        strokeWidth="1.5"
        strokeLinecap="round"
        fill="none"
        opacity="0.8"
      />
    );
  }

  if (isHappy) {
    return (
      <motion.path
        d={`M${cx - 3} ${cy + 1} Q${cx} ${cy - 2} ${cx + 3} ${cy + 1}`}
        stroke="white"
        strokeWidth="2"
        strokeLinecap="round"
        fill="none"
        animate={{ opacity: [1, 1, 0.8, 1] }}
        transition={{ duration: 3, repeat: Infinity }}
      />
    );
  }

  return (
    <g>
      {/* Eye white */}
      <circle cx={cx} cy={cy} r="3.5" fill="white" opacity="0.95" />
      {/* Pupil */}
      <motion.circle
        cx={cx}
        cy={cy}
        r="2"
        fill="hsl(178, 80%, 10%)"
        animate={
          expression === 'thinking'
            ? { cx: [cx, cx + 1.5, cx + 1.5, cx], cy: [cy, cy - 1, cy - 1, cy] }
            : isExcited
            ? { scale: [1, 1.2, 1] }
            : {}
        }
        transition={{ duration: 2, repeat: Infinity, ease: 'easeInOut' }}
        style={{ transformOrigin: `${cx}px ${cy}px` }}
      />
      {/* Eye shine */}
      <circle cx={cx + 1} cy={cy - 1} r="1" fill="white" opacity="0.8" />

      {/* Blink animation overlay */}
      {isBlinking && (
        <motion.ellipse
          cx={cx}
          cy={cy}
          rx="4"
          ry="0"
          fill="hsl(178, 55%, 40%)"
          animate={{
            ry: [0, 0, 4, 0, 0],
          }}
          transition={{
            duration: 4,
            repeat: Infinity,
            times: [0, 0.48, 0.5, 0.52, 1],
            ease: 'easeInOut',
          }}
        />
      )}
    </g>
  );
}

function MasarMouth({ expression }: { expression: MasarExpression }) {
  const cx = 32;
  const cy = 40;

  if (expression === 'happy' || expression === 'celebrating' || expression === 'excited') {
    return (
      <motion.path
        d={`M${cx - 5} ${cy - 1} Q${cx} ${cy + 5} ${cx + 5} ${cy - 1}`}
        stroke="white"
        strokeWidth="1.5"
        strokeLinecap="round"
        fill="none"
        animate={
          expression === 'celebrating'
            ? { d: [`M${cx - 5} ${cy - 1} Q${cx} ${cy + 5} ${cx + 5} ${cy - 1}`, `M${cx - 6} ${cy - 2} Q${cx} ${cy + 6} ${cx + 6} ${cy - 2}`, `M${cx - 5} ${cy - 1} Q${cx} ${cy + 5} ${cx + 5} ${cy - 1}`] }
            : {}
        }
        transition={{ duration: 0.8, repeat: Infinity, repeatDelay: 2 }}
      />
    );
  }

  if (expression === 'thinking') {
    return (
      <motion.circle
        cx={cx + 2}
        cy={cy}
        r="2"
        fill="none"
        stroke="white"
        strokeWidth="1.5"
        animate={{ cx: [cx + 2, cx + 3, cx + 2] }}
        transition={{ duration: 2, repeat: Infinity }}
      />
    );
  }

  if (expression === 'sleeping') {
    return (
      <path
        d={`M${cx - 3} ${cy} Q${cx} ${cy + 2} ${cx + 3} ${cy}`}
        stroke="white"
        strokeWidth="1.5"
        strokeLinecap="round"
        fill="none"
        opacity="0.6"
      />
    );
  }

  // Default idle — slight smile
  return (
    <motion.path
      d={`M${cx - 4} ${cy} Q${cx} ${cy + 3} ${cx + 4} ${cy}`}
      stroke="white"
      strokeWidth="1.5"
      strokeLinecap="round"
      fill="none"
      animate={{ opacity: [0.9, 1, 0.9] }}
      transition={{ duration: 3, repeat: Infinity }}
    />
  );
}

// Small inline version for chat headers
export function MasarCharacterMini({ size = 28, expression = 'happy' as MasarExpression, className = '' }) {
  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 64 64"
      fill="none"
      xmlns="http://www.w3.org/2000/svg"
      className={className}
      aria-hidden="true"
    >
      <ellipse cx="32" cy="36" rx="18" ry="20" fill="url(#masarBodyMini)" />
      <ellipse cx="32" cy="30" rx="14" ry="12" fill="url(#masarHighlightMini)" opacity="0.3" />

      {/* Eyes — happy arcs */}
      <path d="M23 33 Q26 30 29 33" stroke="white" strokeWidth="2" strokeLinecap="round" fill="none" />
      <path d="M35 33 Q38 30 41 33" stroke="white" strokeWidth="2" strokeLinecap="round" fill="none" />

      {/* Smile */}
      <path d="M27 40 Q32 45 37 40" stroke="white" strokeWidth="1.5" strokeLinecap="round" fill="none" />

      <defs>
        <linearGradient id="masarBodyMini" x1="0.5" y1="0" x2="0.5" y2="1">
          <stop offset="0%" stopColor="hsl(178, 55%, 45%)" />
          <stop offset="100%" stopColor="hsl(178, 65%, 30%)" />
        </linearGradient>
        <radialGradient id="masarHighlightMini" cx="0.5" cy="0.3" r="0.7">
          <stop offset="0%" stopColor="hsl(178, 50%, 65%)" stopOpacity="0.5" />
          <stop offset="100%" stopColor="hsl(178, 50%, 65%)" stopOpacity="0" />
        </radialGradient>
      </defs>
    </svg>
  );
}

export default MasarCharacter;
