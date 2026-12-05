import { motion } from '@/lib/motion';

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
  | 'encouraging'
  | 'pointing';

export type MasarGesture =
  | 'idle'
  | 'waving'
  | 'pointing_up'
  | 'pointing_right'
  | 'thumbs_up'
  | 'peace_sign'
  | 'clapping'
  | 'thinking'
  | 'presenting'
  | 'high_five';

interface MasarCharacterProps {
  size?: number;
  expression?: MasarExpression;
  gesture?: MasarGesture;
  className?: string;
}

export function MasarCharacter({ size = 64, expression = 'idle', gesture = 'idle', className = '' }: MasarCharacterProps) {
  return (
    <motion.svg
      width={size}
      height={size}
      viewBox="0 0 80 80"
      fill="none"
      xmlns="http://www.w3.org/2000/svg"
      className={className}
      aria-hidden="true"
    >
      {/* Ambient glow */}
      <motion.circle
        cx="40"
        cy="42"
        r="32"
        fill="url(#masarAura)"
        animate={{
          scale: [1, 1.06, 1],
          opacity: [0.25, 0.4, 0.25],
        }}
        transition={{ duration: 3.5, repeat: Infinity, ease: 'easeInOut' }}
      />

      {/* Body — rounded drop shape for personality */}
      <motion.path
        d="M40 14 C56 14, 66 28, 66 42 C66 56, 56 68, 40 68 C24 68, 14 56, 14 42 C14 28, 24 14, 40 14Z"
        fill="url(#masarBody)"
        animate={
          expression === 'celebrating'
            ? { scale: [1, 1.06, 0.96, 1.03, 1], y: [0, -4, 0, -2, 0] }
            : expression === 'waving'
            ? { rotate: [0, -2, 2, -1, 0] }
            : { scale: [1, 1.012, 1], y: [0, -0.8, 0] }
        }
        transition={{
          duration: expression === 'celebrating' ? 0.8 : 3.5,
          repeat: Infinity,
          ease: 'easeInOut',
          repeatDelay: expression === 'celebrating' ? 1.2 : 0,
        }}
        style={{ transformOrigin: '40px 42px' }}
      />

      {/* Inner highlight — gives depth */}
      <ellipse
        cx="40"
        cy="34"
        rx="16"
        ry="14"
        fill="url(#masarInnerGlow)"
        opacity="0.35"
      />

      {/* Face */}
      <g>
        <MasarEye cx={32} cy={38} expression={expression} side="left" />
        <MasarEye cx={48} cy={38} expression={expression} side="right" />
        <MasarMouth expression={expression} />
      </g>

      {/* Graduation cap accent — identity detail */}
      <motion.g
        animate={expression === 'thinking' ? { y: [0, -2, 0] } : expression === 'celebrating' ? { rotate: [0, -5, 5, 0] } : {}}
        transition={{ duration: 2, repeat: Infinity }}
        style={{ transformOrigin: '40px 16px' }}
      >
        <path
          d="M28 20 L40 14 L52 20 L40 24 Z"
          fill="hsl(178, 65%, 28%)"
          opacity="0.8"
        />
        <rect x="39" y="20" width="2" height="6" rx="1" fill="hsl(178, 65%, 28%)" opacity="0.6" />
        <circle cx="40" cy="27" r="1.5" fill="hsl(45, 90%, 55%)" opacity="0.8" />
      </motion.g>

      {/* Gesture Hands/Arms */}
      <MasarGestureHands gesture={gesture} expression={expression} />

      {/* Celebration sparkles */}
      {expression === 'celebrating' && (
        <>
          <motion.circle
            cx="16" cy="20" r="2.5"
            fill="#f59e0b"
            animate={{ scale: [0, 1.3, 0], opacity: [0, 1, 0], y: [0, -6, -12] }}
            transition={{ duration: 1.4, repeat: Infinity, delay: 0 }}
          />
          <motion.circle
            cx="64" cy="18" r="2"
            fill="#10b981"
            animate={{ scale: [0, 1.2, 0], opacity: [0, 1, 0], y: [0, -5, -10] }}
            transition={{ duration: 1.4, repeat: Infinity, delay: 0.3 }}
          />
          <motion.circle
            cx="26" cy="12" r="1.8"
            fill="#8b5cf6"
            animate={{ scale: [0, 1, 0], opacity: [0, 1, 0], y: [0, -7, -14] }}
            transition={{ duration: 1.4, repeat: Infinity, delay: 0.6 }}
          />
          <motion.path
            d="M66 26 L68 24 L67 27 L70 26 L67 28"
            stroke="#f59e0b"
            strokeWidth="1.2"
            fill="none"
            animate={{ opacity: [0, 1, 0], scale: [0.8, 1.3, 0.8] }}
            transition={{ duration: 1.1, repeat: Infinity, delay: 0.2 }}
            style={{ transformOrigin: '68px 26px' }}
          />
          <motion.path
            d="M12 30 L14 28 L13 31 L16 30 L13 32"
            stroke="#10b981"
            strokeWidth="1.2"
            fill="none"
            animate={{ opacity: [0, 1, 0], scale: [0.8, 1.3, 0.8] }}
            transition={{ duration: 1.1, repeat: Infinity, delay: 0.5 }}
            style={{ transformOrigin: '14px 30px' }}
          />
        </>
      )}

      {/* Thinking dots */}
      {expression === 'thinking' && (
        <>
          <motion.circle
            cx="60" cy="22" r="2"
            fill="hsl(178, 40%, 60%)"
            animate={{ scale: [0.8, 1.2, 0.8], opacity: [0.4, 0.8, 0.4] }}
            transition={{ duration: 1.5, repeat: Infinity, delay: 0 }}
          />
          <motion.circle
            cx="66" cy="16" r="1.5"
            fill="hsl(178, 40%, 60%)"
            animate={{ scale: [0.8, 1.2, 0.8], opacity: [0.3, 0.7, 0.3] }}
            transition={{ duration: 1.5, repeat: Infinity, delay: 0.3 }}
          />
          <motion.circle
            cx="70" cy="12" r="1"
            fill="hsl(178, 40%, 60%)"
            animate={{ scale: [0.8, 1.2, 0.8], opacity: [0.2, 0.6, 0.2] }}
            transition={{ duration: 1.5, repeat: Infinity, delay: 0.6 }}
          />
        </>
      )}

      {/* Sleeping Zs */}
      {expression === 'sleeping' && (
        <>
          <motion.text
            x="56" y="24" fontSize="8" fill="hsl(178, 40%, 60%)" fontWeight="bold"
            animate={{ y: [24, 18, 12], opacity: [0.8, 0.5, 0], scale: [0.8, 1, 1.2] }}
            transition={{ duration: 2, repeat: Infinity, delay: 0 }}
          >z</motion.text>
          <motion.text
            x="62" y="18" fontSize="6" fill="hsl(178, 40%, 60%)" fontWeight="bold"
            animate={{ y: [18, 12, 6], opacity: [0.6, 0.4, 0], scale: [0.8, 1, 1.1] }}
            transition={{ duration: 2, repeat: Infinity, delay: 0.5 }}
          >z</motion.text>
        </>
      )}

      {/* Gradient definitions */}
      <defs>
        <radialGradient id="masarAura" cx="0.5" cy="0.45" r="0.55">
          <stop offset="0%" stopColor="hsl(178, 55%, 50%)" stopOpacity="0.3" />
          <stop offset="100%" stopColor="hsl(178, 55%, 50%)" stopOpacity="0" />
        </radialGradient>
        <linearGradient id="masarBody" x1="0.5" y1="0" x2="0.5" y2="1">
          <stop offset="0%" stopColor="hsl(178, 52%, 50%)" />
          <stop offset="50%" stopColor="hsl(178, 58%, 38%)" />
          <stop offset="100%" stopColor="hsl(178, 65%, 25%)" />
        </linearGradient>
        <radialGradient id="masarInnerGlow" cx="0.5" cy="0.3" r="0.7">
          <stop offset="0%" stopColor="hsl(178, 45%, 70%)" stopOpacity="0.7" />
          <stop offset="100%" stopColor="hsl(178, 45%, 70%)" stopOpacity="0" />
        </radialGradient>
      </defs>
    </motion.svg>
  );
}

function MasarEye({ cx, cy, expression, side }: { cx: number; cy: number; expression: MasarExpression; side: 'left' | 'right' }) {
  const isHappy = expression === 'happy' || expression === 'celebrating' || expression === 'proud';
  const isSleeping = expression === 'sleeping';
  const isExcited = expression === 'excited';
  const isSurprised = expression === 'surprised';
  const isEmpathetic = expression === 'empathetic';
  const isConcerned = expression === 'concerned';

  if (isSleeping) {
    return (
      <motion.path
        d={`M${cx - 4} ${cy} Q${cx} ${cy + 2.5} ${cx + 4} ${cy}`}
        stroke="white"
        strokeWidth="2"
        strokeLinecap="round"
        fill="none"
        opacity="0.7"
      />
    );
  }

  if (isHappy) {
    return (
      <motion.path
        d={`M${cx - 4} ${cy + 1} Q${cx} ${cy - 3} ${cx + 4} ${cy + 1}`}
        stroke="white"
        strokeWidth="2.5"
        strokeLinecap="round"
        fill="none"
        animate={{ opacity: [1, 1, 0.85, 1] }}
        transition={{ duration: 3, repeat: Infinity }}
      />
    );
  }

  // Surprised - wide open eyes
  if (isSurprised) {
    return (
      <g>
        <ellipse cx={cx} cy={cy} rx="6" ry="7" fill="white" opacity="0.95" />
        <motion.circle
          cx={cx}
          cy={cy}
          r="3.5"
          fill="hsl(178, 80%, 8%)"
          animate={{ scale: [1, 1.1, 1] }}
          transition={{ duration: 0.5, repeat: Infinity, repeatDelay: 2 }}
        />
        <circle cx={cx + 1.5} cy={cy - 1.5} r="1.2" fill="white" opacity="0.9" />
      </g>
    );
  }

  // Empathetic/Concerned - softer, gentle eyes
  if (isEmpathetic || isConcerned) {
    return (
      <g>
        <ellipse cx={cx} cy={cy} rx="5" ry="5" fill="white" opacity="0.95" />
        <circle cx={cx} cy={cy} r="2.5" fill="hsl(178, 80%, 8%)" />
        <circle cx={cx + 1} cy={cy - 1} r="1" fill="white" opacity="0.8" />
        {/* Eyebrow for concerned look */}
        {isConcerned && (
          <motion.path
            d={`M${cx - 5} ${cy - 7} Q${cx} ${cy - 8} ${cx + 5} ${cy - 6}`}
            stroke="hsl(178, 60%, 35%)"
            strokeWidth="2"
            strokeLinecap="round"
            fill="none"
            opacity="0.7"
          />
        )}
      </g>
    );
  }

  return (
    <g>
      {/* Eye socket */}
      <ellipse cx={cx} cy={cy} rx="5" ry="5.5" fill="white" opacity="0.95" />
      {/* Pupil */}
      <motion.circle
        cx={cx}
        cy={cy}
        r="2.8"
        fill="hsl(178, 80%, 8%)"
        animate={
          expression === 'thinking'
            ? { cx: [cx, cx + 2, cx + 2, cx], cy: [cy, cy - 1.5, cy - 1.5, cy] }
            : isExcited
            ? { scale: [1, 1.25, 1] }
            : {}
        }
        transition={{ duration: 2.5, repeat: Infinity, ease: 'easeInOut' }}
        style={{ transformOrigin: `${cx}px ${cy}px` }}
      />
      {/* Eye shine — two dots for depth */}
      <circle cx={cx + 1.5} cy={cy - 1.5} r="1.2" fill="white" opacity="0.9" />
      <circle cx={cx - 0.5} cy={cy + 1} r="0.6" fill="white" opacity="0.4" />

      {/* Blink overlay */}
      {(expression === 'idle' || expression === 'thinking') && (
        <motion.ellipse
          cx={cx}
          cy={cy}
          rx="5.5"
          ry="0"
          fill="hsl(178, 55%, 38%)"
          animate={{ ry: [0, 0, 6, 0, 0] }}
          transition={{
            duration: 4,
            repeat: Infinity,
            times: [0, 0.47, 0.5, 0.53, 1],
            ease: 'easeInOut',
          }}
        />
      )}
    </g>
  );
}

function MasarMouth({ expression }: { expression: MasarExpression }) {
  const cx = 40;
  const cy = 50;

  if (expression === 'happy' || expression === 'celebrating' || expression === 'excited' || expression === 'proud') {
    return (
      <motion.path
        d={`M${cx - 7} ${cy - 1} Q${cx} ${cy + 7} ${cx + 7} ${cy - 1}`}
        stroke="white"
        strokeWidth="2"
        strokeLinecap="round"
        fill={expression === 'celebrating' ? 'rgba(255,255,255,0.15)' : 'none'}
        animate={
          expression === 'celebrating'
            ? { d: [`M${cx - 7} ${cy - 1} Q${cx} ${cy + 7} ${cx + 7} ${cy - 1}`, `M${cx - 8} ${cy - 2} Q${cx} ${cy + 8} ${cx + 8} ${cy - 2}`, `M${cx - 7} ${cy - 1} Q${cx} ${cy + 7} ${cx + 7} ${cy - 1}`] }
            : {}
        }
        transition={{ duration: 0.8, repeat: Infinity, repeatDelay: 2 }}
      />
    );
  }

  // Surprised - O shaped mouth
  if (expression === 'surprised') {
    return (
      <motion.ellipse
        cx={cx}
        cy={cy + 2}
        rx="4"
        ry="5"
        fill="none"
        stroke="white"
        strokeWidth="2"
        animate={{ ry: [5, 6, 5] }}
        transition={{ duration: 1, repeat: Infinity }}
      />
    );
  }

  // Confused - tilted uncertain mouth
  if (expression === 'confused') {
    return (
      <motion.path
        d={`M${cx - 6} ${cy} L${cx + 2} ${cy + 2} L${cx + 6} ${cy - 1}`}
        stroke="white"
        strokeWidth="2"
        strokeLinecap="round"
        fill="none"
        opacity="0.8"
      />
    );
  }

  // Empathetic - gentle soft smile
  if (expression === 'empathetic') {
    return (
      <motion.path
        d={`M${cx - 6} ${cy} Q${cx} ${cy + 3} ${cx + 6} ${cy}`}
        stroke="white"
        strokeWidth="2"
        strokeLinecap="round"
        fill="none"
        opacity="0.85"
        animate={{ opacity: [0.85, 0.95, 0.85] }}
        transition={{ duration: 2.5, repeat: Infinity }}
      />
    );
  }

  // Concerned - slight frown
  if (expression === 'concerned') {
    return (
      <path
        d={`M${cx - 5} ${cy + 1} Q${cx} ${cy - 1} ${cx + 5} ${cy + 1}`}
        stroke="white"
        strokeWidth="2"
        strokeLinecap="round"
        fill="none"
        opacity="0.7"
      />
    );
  }

  if (expression === 'thinking') {
    return (
      <motion.ellipse
        cx={cx + 2}
        cy={cy}
        rx="3"
        ry="2.5"
        fill="none"
        stroke="white"
        strokeWidth="2"
        animate={{ cx: [cx + 2, cx + 3.5, cx + 2] }}
        transition={{ duration: 2, repeat: Infinity }}
      />
    );
  }

  if (expression === 'sleeping') {
    return (
      <path
        d={`M${cx - 4} ${cy} Q${cx} ${cy + 3} ${cx + 4} ${cy}`}
        stroke="white"
        strokeWidth="2"
        strokeLinecap="round"
        fill="none"
        opacity="0.5"
      />
    );
  }

  if (expression === 'waving') {
    return (
      <motion.path
        d={`M${cx - 5} ${cy} Q${cx} ${cy + 4} ${cx + 5} ${cy}`}
        stroke="white"
        strokeWidth="2"
        strokeLinecap="round"
        fill="none"
        animate={{ opacity: [0.9, 1, 0.9] }}
        transition={{ duration: 2, repeat: Infinity }}
      />
    );
  }

  // Idle — subtle smile
  return (
    <motion.path
      d={`M${cx - 5} ${cy} Q${cx} ${cy + 4} ${cx + 5} ${cy}`}
      stroke="white"
      strokeWidth="2"
      strokeLinecap="round"
      fill="none"
      animate={{ opacity: [0.85, 1, 0.85] }}
      transition={{ duration: 3, repeat: Infinity }}
    />
  );
}

function MasarGestureHands({ gesture, expression }: { gesture: MasarGesture; expression: MasarExpression }) {
  // Waving
  if (gesture === 'waving' || expression === 'waving') {
    return (
      <motion.g
        animate={{ rotate: [0, 25, -10, 20, 0] }}
        transition={{ duration: 0.7, repeat: Infinity, repeatDelay: 2.5 }}
        style={{ transformOrigin: '60px 36px' }}
      >
        <ellipse cx="62" cy="32" rx="5" ry="6" fill="hsl(178, 50%, 48%)" />
        <ellipse cx="62" cy="32" rx="3" ry="4" fill="hsl(178, 45%, 55%)" opacity="0.5" />
      </motion.g>
    );
  }

  // Thumbs Up
  if (gesture === 'thumbs_up') {
    return (
      <motion.g
        animate={{ y: [0, -3, 0] }}
        transition={{ duration: 1, repeat: Infinity, repeatDelay: 2 }}
      >
        {/* Thumb */}
        <ellipse cx="64" cy="38" rx="3" ry="5" fill="hsl(178, 50%, 48%)" transform="rotate(-20 64 38)" />
        {/* Fist */}
        <ellipse cx="66" cy="45" rx="4" ry="6" fill="hsl(178, 50%, 48%)" />
        <ellipse cx="66" cy="45" rx="2.5" ry="4" fill="hsl(178, 45%, 55%)" opacity="0.5" />
      </motion.g>
    );
  }

  // Peace Sign
  if (gesture === 'peace_sign') {
    return (
      <g>
        {/* Palm */}
        <ellipse cx="62" cy="42" rx="4" ry="6" fill="hsl(178, 50%, 48%)" />
        {/* Two fingers */}
        <ellipse cx="60" cy="32" rx="2" ry="6" fill="hsl(178, 50%, 48%)" />
        <ellipse cx="64" cy="32" rx="2" ry="6" fill="hsl(178, 50%, 48%)" />
      </g>
    );
  }

  // Pointing Up
  if (gesture === 'pointing_up') {
    return (
      <motion.g
        animate={{ y: [0, -2, 0] }}
        transition={{ duration: 1.5, repeat: Infinity }}
      >
        {/* Arm/Hand base */}
        <ellipse cx="64" cy="40" rx="3.5" ry="5" fill="hsl(178, 50%, 48%)" />
        {/* Pointing finger */}
        <ellipse cx="64" cy="28" rx="2" ry="8" fill="hsl(178, 50%, 48%)" />
        <ellipse cx="64" cy="28" rx="1.5" ry="6" fill="hsl(178, 45%, 55%)" opacity="0.4" />
      </motion.g>
    );
  }

  // Pointing Right
  if (gesture === 'pointing_right') {
    return (
      <g>
        {/* Hand */}
        <ellipse cx="58" cy="42" rx="5" ry="3.5" fill="hsl(178, 50%, 48%)" />
        {/* Pointing finger */}
        <ellipse cx="68" cy="42" rx="8" ry="2" fill="hsl(178, 50%, 48%)" />
      </g>
    );
  }

  // Clapping
  if (gesture === 'clapping') {
    return (
      <>
        {/* Left hand */}
        <motion.ellipse
          cx="24" cy="42" rx="5" ry="6"
          fill="hsl(178, 50%, 48%)"
          animate={{ cx: [24, 32, 24] }}
          transition={{ duration: 0.6, repeat: Infinity }}
        />
        {/* Right hand */}
        <motion.ellipse
          cx="56" cy="42" rx="5" ry="6"
          fill="hsl(178, 50%, 48%)"
          animate={{ cx: [56, 48, 56] }}
          transition={{ duration: 0.6, repeat: Infinity }}
        />
      </>
    );
  }

  // Presenting (both hands open)
  if (gesture === 'presenting') {
    return (
      <>
        {/* Left hand */}
        <motion.g
          animate={{ rotate: [0, -5, 0] }}
          transition={{ duration: 2, repeat: Infinity }}
          style={{ transformOrigin: '20px 45px' }}
        >
          <ellipse cx="20" cy="45" rx="6" ry="4" fill="hsl(178, 50%, 48%)" />
        </motion.g>
        {/* Right hand */}
        <motion.g
          animate={{ rotate: [0, 5, 0] }}
          transition={{ duration: 2, repeat: Infinity }}
          style={{ transformOrigin: '60px 45px' }}
        >
          <ellipse cx="60" cy="45" rx="6" ry="4" fill="hsl(178, 50%, 48%)" />
        </motion.g>
      </>
    );
  }

  // High Five
  if (gesture === 'high_five') {
    return (
      <motion.g
        animate={{ scale: [1, 1.1, 1], rotate: [0, 5, 0] }}
        transition={{ duration: 0.8, repeat: Infinity, repeatDelay: 2 }}
        style={{ transformOrigin: '62px 35px' }}
      >
        {/* Palm */}
        <ellipse cx="62" cy="35" rx="7" ry="9" fill="hsl(178, 50%, 48%)" />
        {/* Fingers */}
        <ellipse cx="58" cy="24" rx="2" ry="7" fill="hsl(178, 50%, 48%)" />
        <ellipse cx="62" cy="22" rx="2" ry="8" fill="hsl(178, 50%, 48%)" />
        <ellipse cx="66" cy="24" rx="2" ry="7" fill="hsl(178, 50%, 48%)" />
      </motion.g>
    );
  }

  // Thinking (hand on chin)
  if (gesture === 'thinking') {
    return (
      <g>
        <ellipse cx="50" cy="52" rx="4" ry="5" fill="hsl(178, 50%, 48%)" />
        <ellipse cx="50" cy="52" rx="2.5" ry="3.5" fill="hsl(178, 45%, 55%)" opacity="0.4" />
      </g>
    );
  }

  return null;
}

// Compact mini version for headers/buttons
export function MasarCharacterMini({ size = 28, expression = 'happy' as MasarExpression, className = '' }) {
  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 80 80"
      fill="none"
      xmlns="http://www.w3.org/2000/svg"
      className={className}
      aria-hidden="true"
    >
      {/* Body */}
      <path
        d="M40 14 C56 14, 66 28, 66 42 C66 56, 56 68, 40 68 C24 68, 14 56, 14 42 C14 28, 24 14, 40 14Z"
        fill="url(#masarBodyMini)"
      />
      <ellipse cx="40" cy="34" rx="16" ry="14" fill="url(#masarInnerMini)" opacity="0.3" />

      {/* Cap */}
      <path d="M28 20 L40 14 L52 20 L40 24 Z" fill="hsl(178, 65%, 28%)" opacity="0.7" />

      {/* Happy eyes */}
      <path d="M26 39 Q32 34 38 39" stroke="white" strokeWidth="2.5" strokeLinecap="round" fill="none" />
      <path d="M42 39 Q48 34 54 39" stroke="white" strokeWidth="2.5" strokeLinecap="round" fill="none" />

      {/* Smile */}
      <path d="M33 51 Q40 57 47 51" stroke="white" strokeWidth="2" strokeLinecap="round" fill="none" />

      <defs>
        <linearGradient id="masarBodyMini" x1="0.5" y1="0" x2="0.5" y2="1">
          <stop offset="0%" stopColor="hsl(178, 52%, 50%)" />
          <stop offset="100%" stopColor="hsl(178, 65%, 25%)" />
        </linearGradient>
        <radialGradient id="masarInnerMini" cx="0.5" cy="0.3" r="0.7">
          <stop offset="0%" stopColor="hsl(178, 45%, 70%)" stopOpacity="0.5" />
          <stop offset="100%" stopColor="hsl(178, 45%, 70%)" stopOpacity="0" />
        </radialGradient>
      </defs>
    </svg>
  );
}

export default MasarCharacter;
