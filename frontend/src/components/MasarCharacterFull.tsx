/**
 * Full-Body Masar Character Component
 *
 * Complete AI learning companion with:
 * - Expressive face with eyes, eyebrows, mouth
 * - Graduation cap identity
 * - Full body with arms and legs
 * - Dynamic gestures and poses
 * - Smooth animations
 * - Multiple expressions and moods
 */

import { motion } from 'framer-motion';

export type MasarExpression =
  | 'idle'
  | 'happy'
  | 'excited'
  | 'thinking'
  | 'waving'
  | 'celebrating'
  | 'sleeping'
  | 'surprised'
  | 'confused'
  | 'empathetic'
  | 'proud'
  | 'concerned'
  | 'teaching'
  | 'encouraging';

export type MasarPose =
  | 'standing'
  | 'jumping'
  | 'walking'
  | 'sitting'
  | 'pointing'
  | 'presenting'
  | 'waving'
  | 'celebrating'
  | 'thinking'
  | 'running';

interface MasarCharacterFullProps {
  size?: number;
  expression?: MasarExpression;
  pose?: MasarPose;
  className?: string;
  animated?: boolean;
}

export function MasarCharacterFull({
  size = 200,
  expression = 'happy',
  pose = 'standing',
  className = '',
  animated = true,
}: MasarCharacterFullProps) {
  const scale = size / 200; // Base size is 200px

  return (
    <motion.svg
      width={size}
      height={size}
      viewBox="0 0 200 200"
      fill="none"
      xmlns="http://www.w3.org/2000/svg"
      className={className}
      style={{ transformOrigin: 'center' }}
      initial={{ opacity: 0, scale: 0.9 }}
      animate={{ opacity: 1, scale: 1 }}
      transition={{ duration: 0.5, ease: 'easeOut' }}
    >
      {/* Ambient glow */}
      {animated && (
        <motion.ellipse
          cx="100"
          cy="120"
          rx="70"
          ry="15"
          fill="url(#shadowGradient)"
          animate={{
            opacity: [0.15, 0.25, 0.15],
            rx: [70, 75, 70],
          }}
          transition={{ duration: 3, repeat: Infinity, ease: 'easeInOut' }}
        />
      )}

      {/* Legs */}
      <MasarLegs pose={pose} animated={animated} />

      {/* Body */}
      <MasarBody pose={pose} expression={expression} animated={animated} />

      {/* Arms */}
      <MasarArms pose={pose} animated={animated} />

      {/* Head & Face */}
      <MasarHead expression={expression} pose={pose} animated={animated} />

      {/* Graduation Cap */}
      <MasarCap expression={expression} animated={animated} />

      {/* Special Effects */}
      <MasarEffects expression={expression} pose={pose} animated={animated} />

      {/* Gradients & Filters */}
      <defs>
        <radialGradient id="shadowGradient" cx="0.5" cy="0.5" r="0.5">
          <stop offset="0%" stopColor="hsl(178, 55%, 40%)" stopOpacity="0.3" />
          <stop offset="100%" stopColor="hsl(178, 55%, 40%)" stopOpacity="0" />
        </radialGradient>

        <linearGradient id="bodyGradient" x1="0.5" y1="0" x2="0.5" y2="1">
          <stop offset="0%" stopColor="hsl(178, 58%, 52%)" />
          <stop offset="50%" stopColor="hsl(178, 60%, 42%)" />
          <stop offset="100%" stopColor="hsl(178, 68%, 32%)" />
        </linearGradient>

        <radialGradient id="bodyHighlight" cx="0.4" cy="0.3" r="0.6">
          <stop offset="0%" stopColor="hsl(178, 50%, 70%)" stopOpacity="0.6" />
          <stop offset="100%" stopColor="hsl(178, 50%, 70%)" stopOpacity="0" />
        </radialGradient>

        <linearGradient id="limbGradient" x1="0.5" y1="0" x2="0.5" y2="1">
          <stop offset="0%" stopColor="hsl(178, 55%, 48%)" />
          <stop offset="100%" stopColor="hsl(178, 65%, 38%)" />
        </linearGradient>

        <filter id="softGlow">
          <feGaussianBlur stdDeviation="2" result="blur" />
          <feComposite in="SourceGraphic" in2="blur" operator="over" />
        </filter>
      </defs>
    </motion.svg>
  );
}

// Body component
function MasarBody({ pose, expression, animated }: any) {
  const getBodyAnimation = () => {
    if (!animated) return {};

    switch (pose) {
      case 'jumping':
        return { y: [0, -15, 0], scale: [1, 1.05, 1] };
      case 'celebrating':
        return { y: [0, -8, 0], scale: [1, 1.08, 1], rotate: [0, -3, 3, 0] };
      case 'sitting':
        return { y: 15 };
      default:
        return { y: [0, -2, 0], scale: [1, 1.01, 1] };
    }
  };

  return (
    <motion.g
      animate={getBodyAnimation()}
      transition={{
        duration: pose === 'jumping' ? 0.8 : 2.5,
        repeat: pose === 'jumping' || pose === 'celebrating' ? Infinity : animated ? Infinity : 0,
        ease: 'easeInOut',
      }}
      style={{ transformOrigin: '100px 70px' }}
    >
      {/* Main body - rounded shape */}
      <ellipse
        cx="100"
        cy="70"
        rx="35"
        ry="42"
        fill="url(#bodyGradient)"
        filter="url(#softGlow)"
      />

      {/* Body highlight */}
      <ellipse
        cx="100"
        cy="60"
        rx="25"
        ry="28"
        fill="url(#bodyHighlight)"
        opacity="0.4"
      />

      {/* Belly accent */}
      <ellipse
        cx="100"
        cy="80"
        rx="22"
        ry="18"
        fill="hsl(178, 50%, 60%)"
        opacity="0.2"
      />
    </motion.g>
  );
}

// Legs component
function MasarLegs({ pose, animated }: any) {
  const leftLegAnimation = () => {
    if (!animated) return {};
    switch (pose) {
      case 'walking':
      case 'running':
        return { rotate: [-15, 15, -15] };
      case 'jumping':
        return { rotate: [-20, -20, 5, -20] };
      case 'sitting':
        return { rotate: 90 };
      default:
        return { rotate: [0, 2, 0] };
    }
  };

  const rightLegAnimation = () => {
    if (!animated) return {};
    switch (pose) {
      case 'walking':
      case 'running':
        return { rotate: [15, -15, 15] };
      case 'jumping':
        return { rotate: [-20, -20, 5, -20] };
      case 'sitting':
        return { rotate: 90 };
      default:
        return { rotate: [0, -2, 0] };
    }
  };

  return (
    <g>
      {/* Left leg */}
      <motion.g
        animate={leftLegAnimation()}
        transition={{
          duration: pose === 'running' ? 0.4 : pose === 'walking' ? 0.8 : 2,
          repeat: (pose === 'walking' || pose === 'running') ? Infinity : animated ? Infinity : 0,
          ease: 'easeInOut',
        }}
        style={{ transformOrigin: '85px 105px' }}
      >
        <ellipse cx="85" cy="120" rx="12" ry="20" fill="url(#limbGradient)" />
        <ellipse cx="85" cy="120" rx="8" ry="16" fill="hsl(178, 50%, 55%)" opacity="0.3" />
        {/* Foot */}
        <ellipse cx="85" cy="135" rx="14" ry="8" fill="hsl(178, 65%, 35%)" />
      </motion.g>

      {/* Right leg */}
      <motion.g
        animate={rightLegAnimation()}
        transition={{
          duration: pose === 'running' ? 0.4 : pose === 'walking' ? 0.8 : 2,
          repeat: (pose === 'walking' || pose === 'running') ? Infinity : animated ? Infinity : 0,
          ease: 'easeInOut',
        }}
        style={{ transformOrigin: '115px 105px' }}
      >
        <ellipse cx="115" cy="120" rx="12" ry="20" fill="url(#limbGradient)" />
        <ellipse cx="115" cy="120" rx="8" ry="16" fill="hsl(178, 50%, 55%)" opacity="0.3" />
        {/* Foot */}
        <ellipse cx="115" cy="135" rx="14" ry="8" fill="hsl(178, 65%, 35%)" />
      </motion.g>
    </g>
  );
}

// Arms component
function MasarArms({ pose, animated }: any) {
  const leftArmAnimation = () => {
    if (!animated) return {};
    switch (pose) {
      case 'waving':
        return { rotate: [-30, 20, -30] };
      case 'presenting':
        return { rotate: [-45, -40, -45] };
      case 'celebrating':
        return { rotate: [-130, -120, -130], y: [0, -5, 0] };
      case 'pointing':
        return { rotate: [-90] };
      default:
        return { rotate: [-25, -20, -25] };
    }
  };

  const rightArmAnimation = () => {
    if (!animated) return {};
    switch (pose) {
      case 'waving':
        return { rotate: [30, -20, 30] };
      case 'presenting':
        return { rotate: [45, 40, 45] };
      case 'celebrating':
        return { rotate: [130, 120, 130], y: [0, -5, 0] };
      case 'pointing':
        return { rotate: [90] };
      default:
        return { rotate: [25, 20, 25] };
    }
  };

  return (
    <g>
      {/* Left arm */}
      <motion.g
        animate={leftArmAnimation()}
        transition={{
          duration: pose === 'waving' ? 0.6 : 2.5,
          repeat: pose === 'waving' || pose === 'celebrating' ? Infinity : animated ? Infinity : 0,
          ease: 'easeInOut',
        }}
        style={{ transformOrigin: '70px 60px' }}
      >
        <ellipse cx="65" cy="75" rx="10" ry="22" fill="url(#limbGradient)" />
        <ellipse cx="65" cy="75" rx="7" ry="18" fill="hsl(178, 50%, 55%)" opacity="0.3" />
        {/* Hand */}
        <ellipse cx="62" cy="90" rx="9" ry="11" fill="hsl(178, 55%, 48%)" />
        <ellipse cx="62" cy="88" rx="6" ry="7" fill="hsl(178, 50%, 58%)" opacity="0.4" />
      </motion.g>

      {/* Right arm */}
      <motion.g
        animate={rightArmAnimation()}
        transition={{
          duration: pose === 'waving' ? 0.6 : 2.5,
          repeat: pose === 'waving' || pose === 'celebrating' ? Infinity : animated ? Infinity : 0,
          ease: 'easeInOut',
        }}
        style={{ transformOrigin: '130px 60px' }}
      >
        <ellipse cx="135" cy="75" rx="10" ry="22" fill="url(#limbGradient)" />
        <ellipse cx="135" cy="75" rx="7" ry="18" fill="hsl(178, 50%, 55%)" opacity="0.3" />
        {/* Hand */}
        <ellipse cx="138" cy="90" rx="9" ry="11" fill="hsl(178, 55%, 48%)" />
        <ellipse cx="138" cy="88" rx="6" ry="7" fill="hsl(178, 50%, 58%)" opacity="0.4" />
      </motion.g>
    </g>
  );
}

// Head component with face
function MasarHead({ expression, pose, animated }: any) {
  return (
    <motion.g
      animate={
        animated
          ? {
              rotate: expression === 'confused' ? [0, -5, 5, 0] : [0, 2, 0, -2, 0],
              y: pose === 'jumping' ? [0, -15, 0] : [0, -1, 0],
            }
          : {}
      }
      transition={{ duration: 2.5, repeat: animated ? Infinity : 0, ease: 'easeInOut' }}
      style={{ transformOrigin: '100px 40px' }}
    >
      {/* Head */}
      <ellipse cx="100" cy="40" rx="28" ry="32" fill="url(#bodyGradient)" filter="url(#softGlow)" />
      <ellipse cx="100" cy="35" rx="20" ry="22" fill="url(#bodyHighlight)" opacity="0.35" />

      {/* Face */}
      <MasarEyes expression={expression} animated={animated} />
      <MasarEyebrows expression={expression} />
      <MasarMouth expression={expression} animated={animated} />

      {/* Cheeks */}
      {(expression === 'happy' || expression === 'excited' || expression === 'celebrating') && (
        <>
          <ellipse cx="80" cy="48" rx="6" ry="5" fill="#ff9999" opacity="0.3" />
          <ellipse cx="120" cy="48" rx="6" ry="5" fill="#ff9999" opacity="0.3" />
        </>
      )}
    </motion.g>
  );
}

// Eyes component
function MasarEyes({ expression, animated }: any) {
  const leftEyeX = 88;
  const rightEyeX = 112;
  const eyeY = 38;

  if (expression === 'sleeping') {
    return (
      <g>
        <path d="M82 38 Q88 40 94 38" stroke="white" strokeWidth="2.5" strokeLinecap="round" fill="none" opacity="0.8" />
        <path d="M106 38 Q112 40 118 38" stroke="white" strokeWidth="2.5" strokeLinecap="round" fill="none" opacity="0.8" />
      </g>
    );
  }

  if (expression === 'happy' || expression === 'celebrating' || expression === 'proud') {
    return (
      <g>
        {/* Happy closed eyes */}
        <motion.path
          d="M82 39 Q88 34 94 39"
          stroke="white"
          strokeWidth="3"
          strokeLinecap="round"
          fill="none"
          animate={animated ? { opacity: [1, 0.9, 1] } : {}}
          transition={{ duration: 2, repeat: Infinity }}
        />
        <motion.path
          d="M106 39 Q112 34 118 39"
          stroke="white"
          strokeWidth="3"
          strokeLinecap="round"
          fill="none"
          animate={animated ? { opacity: [1, 0.9, 1] } : {}}
          transition={{ duration: 2, repeat: Infinity }}
        />
      </g>
    );
  }

  return (
    <g>
      {/* Left eye */}
      <ellipse cx={leftEyeX} cy={eyeY} rx="7" ry="8" fill="white" opacity="0.95" />
      <motion.circle
        cx={leftEyeX}
        cy={eyeY}
        r={expression === 'surprised' ? '5' : '4'}
        fill="hsl(178, 85%, 12%)"
        animate={animated && expression === 'thinking' ? { cx: [leftEyeX, leftEyeX + 2, leftEyeX] } : {}}
        transition={{ duration: 2.5, repeat: Infinity }}
      />
      <circle cx={leftEyeX + 2} cy={eyeY - 2} r="2" fill="white" opacity="0.9" />

      {/* Right eye */}
      <ellipse cx={rightEyeX} cy={eyeY} rx="7" ry="8" fill="white" opacity="0.95" />
      <motion.circle
        cx={rightEyeX}
        cy={eyeY}
        r={expression === 'surprised' ? '5' : '4'}
        fill="hsl(178, 85%, 12%)"
        animate={animated && expression === 'thinking' ? { cx: [rightEyeX, rightEyeX + 2, rightEyeX] } : {}}
        transition={{ duration: 2.5, repeat: Infinity }}
      />
      <circle cx={rightEyeX + 2} cy={eyeY - 2} r="2" fill="white" opacity="0.9" />
    </g>
  );
}

// Eyebrows component
function MasarEyebrows({ expression }: any) {
  if (expression === 'surprised' || expression === 'excited') {
    return (
      <g>
        <path d="M80 28 Q88 26 96 28" stroke="hsl(178, 60%, 35%)" strokeWidth="2.5" strokeLinecap="round" fill="none" opacity="0.7" />
        <path d="M104 28 Q112 26 120 28" stroke="hsl(178, 60%, 35%)" strokeWidth="2.5" strokeLinecap="round" fill="none" opacity="0.7" />
      </g>
    );
  }

  if (expression === 'concerned' || expression === 'confused') {
    return (
      <g>
        <path d="M80 30 Q88 28 96 29" stroke="hsl(178, 60%, 35%)" strokeWidth="2.5" strokeLinecap="round" fill="none" opacity="0.7" />
        <path d="M104 29 Q112 28 120 30" stroke="hsl(178, 60%, 35%)" strokeWidth="2.5" strokeLinecap="round" fill="none" opacity="0.7" />
      </g>
    );
  }

  return null;
}

// Mouth component
function MasarMouth({ expression, animated }: any) {
  const mouthY = 52;

  if (expression === 'happy' || expression === 'celebrating' || expression === 'excited' || expression === 'proud') {
    return (
      <motion.path
        d="M85 50 Q100 60 115 50"
        stroke="white"
        strokeWidth="3"
        strokeLinecap="round"
        fill={expression === 'celebrating' ? 'rgba(255,255,255,0.15)' : 'none'}
        animate={animated ? { d: ['M85 50 Q100 60 115 50', 'M85 50 Q100 62 115 50', 'M85 50 Q100 60 115 50'] } : {}}
        transition={{ duration: 2, repeat: Infinity }}
      />
    );
  }

  if (expression === 'surprised') {
    return <ellipse cx="100" cy={mouthY + 2} rx="6" ry="8" fill="white" opacity="0.8" />;
  }

  if (expression === 'thinking' || expression === 'confused') {
    return <ellipse cx="100" cy={mouthY} rx="5" ry="4" fill="none" stroke="white" strokeWidth="2.5" opacity="0.7" />;
  }

  // Default gentle smile
  return (
    <motion.path
      d="M88 52 Q100 57 112 52"
      stroke="white"
      strokeWidth="2.5"
      strokeLinecap="round"
      fill="none"
      opacity="0.85"
      animate={animated ? { opacity: [0.85, 1, 0.85] } : {}}
      transition={{ duration: 3, repeat: Infinity }}
    />
  );
}

// Graduation cap component
function MasarCap({ expression, animated }: any) {
  return (
    <motion.g
      animate={
        animated
          ? expression === 'celebrating'
            ? { rotate: [-5, 5, -5], y: [0, -3, 0] }
            : { y: [0, -1, 0] }
          : {}
      }
      transition={{ duration: 1.5, repeat: animated ? Infinity : 0 }}
      style={{ transformOrigin: '100px 18px' }}
    >
      {/* Cap top */}
      <path d="M70 22 L100 12 L130 22 L100 28 Z" fill="hsl(178, 70%, 28%)" opacity="0.85" />
      <ellipse cx="100" cy="22" rx="30" ry="4" fill="hsl(178, 70%, 22%)" opacity="0.7" />

      {/* Tassel */}
      <rect x="99" y="22" width="2" height="10" rx="1" fill="hsl(178, 70%, 28%)" opacity="0.7" />
      <motion.circle
        cx="100"
        cy="33"
        r="3"
        fill="hsl(45, 92%, 58%)"
        opacity="0.9"
        animate={animated ? { rotate: [0, 360] } : {}}
        transition={{ duration: 8, repeat: Infinity, ease: 'linear' }}
        style={{ transformOrigin: '100px 33px' }}
      />
    </motion.g>
  );
}

// Special effects (sparkles, etc.)
function MasarEffects({ expression, pose, animated }: any) {
  if (!animated) return null;

  if (expression === 'celebrating') {
    return (
      <g>
        {[...Array(6)].map((_, i) => (
          <motion.circle
            key={i}
            cx={60 + i * 15}
            cy={20 + (i % 2) * 10}
            r="3"
            fill={['#f59e0b', '#10b981', '#8b5cf6', '#ec4899', '#06b6d4', '#f97316'][i]}
            animate={{
              scale: [0, 1.5, 0],
              opacity: [0, 1, 0],
              y: [0, -20, -40],
            }}
            transition={{
              duration: 2,
              repeat: Infinity,
              delay: i * 0.2,
              ease: 'easeOut',
            }}
          />
        ))}
      </g>
    );
  }

  if (expression === 'thinking') {
    return (
      <g>
        {[0, 1, 2].map((i) => (
          <motion.circle
            key={i}
            cx={125 + i * 10}
            cy={20 - i * 6}
            r={3 - i * 0.5}
            fill="hsl(178, 45%, 55%)"
            animate={{
              scale: [0.8, 1.2, 0.8],
              opacity: [0.3, 0.7, 0.3],
            }}
            transition={{
              duration: 2,
              repeat: Infinity,
              delay: i * 0.3,
            }}
          />
        ))}
      </g>
    );
  }

  return null;
}

export default MasarCharacterFull;
