/**
 * Masar — the platform's AI learning companion.
 *
 * REDESIGN (v3): a professional, modern, premium guide. Masar is no longer a
 * cartoon blob with legs; it is an intelligent "guide orb" — a smooth
 * rounded companion head with a refined face, a premium teal shell, a glossy
 * highlight, an orbital "intelligence" ring, and a compass/path spark that ties
 * to Masar's meaning (مسار = path / roadmap / mentor). It reads as friendly and
 * educational but distinctly premium, and works at any size from 40px avatars
 * to 200px hero art, LTR and RTL.
 *
 * The public API is unchanged so this is a drop-in replacement:
 *   - export MasarCharacterFull({ size, expression, pose, className, animated })
 *   - export type MasarExpression, MasarPose
 * Every expression and pose used across the app (teaching, encouraging,
 * thinking, waving, happy, celebrating, presenting, pointing, standing, …) is
 * preserved and mapped to tasteful face/posture states.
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

// ── Brand palette (matches --primary 178 70% 13% / accent teal) ────────────
const SHELL_LIGHT = 'hsl(174, 62%, 47%)';
const SHELL_MID = 'hsl(178, 66%, 33%)';
const SHELL_DEEP = 'hsl(182, 72%, 20%)';
const GLOW = 'hsl(172, 70%, 55%)';
const FACE_BG = 'hsl(186, 45%, 96%)';
const INK = 'hsl(190, 55%, 14%)';

/** Per-expression tuning: eye shape, mouth path, brow, accent. */
function faceFor(expression: MasarExpression) {
  switch (expression) {
    case 'happy':
    case 'encouraging':
      return { eyeRy: 7, eyeGap: 22, mouth: 'M86 118 Q100 132 114 118', brow: 0, blush: true };
    case 'excited':
    case 'celebrating':
      return { eyeRy: 8, eyeGap: 23, mouth: 'M84 116 Q100 138 116 116', brow: -2, blush: true };
    case 'proud':
      return { eyeRy: 5, eyeGap: 22, mouth: 'M88 119 Q100 129 112 119', brow: -1, blush: false };
    case 'teaching':
      return { eyeRy: 6.5, eyeGap: 22, mouth: 'M88 119 Q100 128 112 119', brow: -1, blush: false };
    case 'thinking':
      return { eyeRy: 6, eyeGap: 21, mouth: 'M90 122 Q100 124 110 120', brow: -3, blush: false };
    case 'confused':
      return { eyeRy: 6, eyeGap: 21, mouth: 'M90 124 Q100 118 110 124', brow: -3, blush: false };
    case 'surprised':
      return { eyeRy: 9, eyeGap: 22, mouth: 'M100 122 m-6 0 a6 6 0 1 0 12 0 a6 6 0 1 0 -12 0', brow: -4, blush: false };
    case 'empathetic':
    case 'concerned':
      return { eyeRy: 6, eyeGap: 21, mouth: 'M90 123 Q100 119 110 123', brow: 2, blush: false };
    case 'sleeping':
      return { eyeRy: 1.4, eyeGap: 21, mouth: 'M92 122 Q100 126 108 122', brow: 0, blush: false };
    case 'waving':
    case 'idle':
    default:
      return { eyeRy: 6.5, eyeGap: 22, mouth: 'M88 119 Q100 130 112 119', brow: 0, blush: false };
  }
}

/** Whole-character motion by pose (float / lean / nod) — no more legs. */
function poseMotion(pose: MasarPose, animated: boolean) {
  if (!animated) return {};
  switch (pose) {
    case 'jumping':
      return { y: [0, -14, 0], scale: [1, 1.04, 1] };
    case 'celebrating':
      return { y: [0, -10, 0], rotate: [0, -3, 3, 0] };
    case 'walking':
    case 'running':
      return { y: [0, -4, 0], rotate: [-1.5, 1.5, -1.5] };
    case 'thinking':
      return { rotate: [-2, 2, -2] };
    case 'presenting':
    case 'pointing':
      return { y: [0, -3, 0] };
    default:
      return { y: [0, -5, 0] };
  }
}

export function MasarCharacterFull({
  size = 200,
  expression = 'happy',
  pose = 'standing',
  className = '',
  animated = true,
}: MasarCharacterFullProps) {
  const face = faceFor(expression);
  const uid = `masar-${Math.random().toString(36).slice(2, 8)}`;
  const showCap = expression === 'teaching' || pose === 'presenting';
  const gesture = pose === 'waving' || expression === 'waving';

  const blinkTransition = { duration: 0.18, repeat: Infinity, repeatDelay: 3.6, ease: 'easeInOut' as const };

  return (
    <motion.svg
      width={size}
      height={size}
      viewBox="0 0 200 200"
      fill="none"
      xmlns="http://www.w3.org/2000/svg"
      className={className}
      role="img"
      aria-label="Masar, your learning companion"
      initial={{ opacity: 0, scale: 0.92 }}
      animate={{ opacity: 1, scale: 1 }}
      transition={{ duration: 0.5, ease: 'easeOut' }}
    >
      <defs>
        <linearGradient id={`${uid}-shell`} x1="0.2" y1="0" x2="0.8" y2="1">
          <stop offset="0%" stopColor={SHELL_LIGHT} />
          <stop offset="55%" stopColor={SHELL_MID} />
          <stop offset="100%" stopColor={SHELL_DEEP} />
        </linearGradient>
        <radialGradient id={`${uid}-gloss`} cx="0.38" cy="0.30" r="0.6">
          <stop offset="0%" stopColor="white" stopOpacity="0.55" />
          <stop offset="60%" stopColor="white" stopOpacity="0.08" />
          <stop offset="100%" stopColor="white" stopOpacity="0" />
        </radialGradient>
        <radialGradient id={`${uid}-glow`} cx="0.5" cy="0.5" r="0.5">
          <stop offset="0%" stopColor={GLOW} stopOpacity="0.45" />
          <stop offset="100%" stopColor={GLOW} stopOpacity="0" />
        </radialGradient>
        <radialGradient id={`${uid}-shadow`} cx="0.5" cy="0.5" r="0.5">
          <stop offset="0%" stopColor={SHELL_DEEP} stopOpacity="0.28" />
          <stop offset="100%" stopColor={SHELL_DEEP} stopOpacity="0" />
        </radialGradient>
      </defs>

      {/* Ambient glow */}
      {animated && (
        <motion.circle
          cx="100" cy="105" r="72" fill={`url(#${uid}-glow)`}
          animate={{ opacity: [0.35, 0.6, 0.35], scale: [1, 1.05, 1] }}
          transition={{ duration: 4, repeat: Infinity, ease: 'easeInOut' }}
          style={{ transformOrigin: '100px 105px' }}
        />
      )}

      {/* Ground shadow */}
      <motion.ellipse
        cx="100" cy="176" rx="46" ry="9" fill={`url(#${uid}-shadow)`}
        animate={animated ? { rx: [46, 40, 46], opacity: [0.9, 0.6, 0.9] } : {}}
        transition={{ duration: 3.2, repeat: Infinity, ease: 'easeInOut' }}
      />

      {/* Orbital intelligence ring */}
      <motion.g
        style={{ transformOrigin: '100px 100px' }}
        animate={animated ? { rotate: 360 } : {}}
        transition={{ duration: 14, repeat: Infinity, ease: 'linear' }}
      >
        <ellipse cx="100" cy="100" rx="82" ry="30" transform="rotate(-24 100 100)"
          fill="none" stroke={GLOW} strokeOpacity="0.35" strokeWidth="1.5" />
        <circle cx="176" cy="78" r="3.2" fill={GLOW} />
        <circle cx="26" cy="122" r="2.2" fill={SHELL_LIGHT} />
      </motion.g>

      {/* Character body (the guide orb) */}
      <motion.g
        style={{ transformOrigin: '100px 105px' }}
        animate={poseMotion(pose, animated)}
        transition={{
          duration: pose === 'jumping' ? 0.9 : pose === 'celebrating' ? 1.1 : 3,
          repeat: Infinity,
          ease: 'easeInOut',
        }}
      >
        {/* Graduation cap (teaching / presenting only) — preserves the educational identity */}
        {showCap && (
          <g>
            <path d="M62 60 L100 46 L138 60 L100 74 Z" fill={SHELL_DEEP} />
            <path d="M84 68 L84 82 Q100 90 116 82 L116 68" fill={SHELL_DEEP} opacity="0.85" />
            <line x1="138" y1="60" x2="138" y2="78" stroke={GLOW} strokeWidth="2" strokeLinecap="round" />
            <circle cx="138" cy="80" r="3" fill={GLOW} />
          </g>
        )}

        {/* Path / compass spark above the head (Masar = path) — when no cap */}
        {!showCap && (
          <motion.g
            animate={animated ? { y: [0, -3, 0], opacity: [0.85, 1, 0.85] } : {}}
            transition={{ duration: 2.4, repeat: Infinity, ease: 'easeInOut' }}
          >
            <path d="M100 42 L104 54 L116 58 L104 62 L100 74 L96 62 L84 58 L96 54 Z"
              fill={GLOW} opacity="0.9" />
          </motion.g>
        )}

        {/* Shell */}
        <path
          d="M100 66
             C133 66 150 88 150 116
             C150 150 128 168 100 168
             C72 168 50 150 50 116
             C50 88 67 66 100 66 Z"
          fill={`url(#${uid}-shell)`}
        />
        {/* Gloss highlight */}
        <path
          d="M100 66 C133 66 150 88 150 116 C150 132 143 144 132 152 C138 130 130 92 96 74 C88 70 96 66 100 66 Z"
          fill={`url(#${uid}-gloss)`}
        />

        {/* Face plate */}
        <ellipse cx="100" cy="112" rx="42" ry="40" fill={FACE_BG} opacity="0.96" />
        <ellipse cx="100" cy="112" rx="42" ry="40" fill="none" stroke={SHELL_DEEP} strokeOpacity="0.12" strokeWidth="2" />

        {/* Brows */}
        <g transform={`translate(0 ${face.brow})`} stroke={INK} strokeWidth="2.4" strokeLinecap="round" opacity="0.8">
          <line x1={100 - face.eyeGap - 7} y1="98" x2={100 - face.eyeGap + 7} y2={97 + face.brow * 0.3} />
          <line x1={100 + face.eyeGap - 7} y1={97 + face.brow * 0.3} x2={100 + face.eyeGap + 7} y2="98" />
        </g>

        {/* Eyes (with blink) */}
        <motion.g
          animate={animated && expression !== 'sleeping' ? { scaleY: [1, 1, 0.1, 1] } : {}}
          transition={blinkTransition}
          style={{ transformOrigin: '100px 108px' }}
        >
          <ellipse cx={100 - face.eyeGap} cy="108" rx="6.5" ry={face.eyeRy} fill={INK} />
          <ellipse cx={100 + face.eyeGap} cy="108" rx="6.5" ry={face.eyeRy} fill={INK} />
          {/* catch-lights */}
          <circle cx={100 - face.eyeGap + 2.4} cy="105.5" r="1.9" fill="white" />
          <circle cx={100 + face.eyeGap + 2.4} cy="105.5" r="1.9" fill="white" />
        </motion.g>

        {/* Blush */}
        {face.blush && (
          <g fill={GLOW} opacity="0.35">
            <ellipse cx={100 - face.eyeGap - 4} cy="122" rx="6" ry="3.5" />
            <ellipse cx={100 + face.eyeGap + 4} cy="122" rx="6" ry="3.5" />
          </g>
        )}

        {/* Mouth */}
        <path d={face.mouth} fill="none" stroke={INK} strokeWidth="3" strokeLinecap="round" strokeLinejoin="round" />

        {/* Sleeping Z's */}
        {expression === 'sleeping' && (
          <g fill={INK} opacity="0.6" fontFamily="sans-serif" fontWeight="700">
            <text x="150" y="70" fontSize="14">z</text>
            <text x="160" y="58" fontSize="18">Z</text>
          </g>
        )}

        {/* Waving hand gesture */}
        {gesture && (
          <motion.g
            style={{ transformOrigin: '150px 120px' }}
            animate={animated ? { rotate: [0, 18, -6, 18, 0] } : { rotate: 12 }}
            transition={{ duration: 1.4, repeat: Infinity, ease: 'easeInOut' }}
          >
            <circle cx="152" cy="118" r="10" fill={`url(#${uid}-shell)`} />
            <circle cx="152" cy="118" r="10" fill={`url(#${uid}-gloss)`} />
          </motion.g>
        )}

        {/* Pointing / presenting hand */}
        {(pose === 'pointing' || pose === 'presenting') && !gesture && (
          <motion.g
            animate={animated ? { y: [0, -3, 0] } : {}}
            transition={{ duration: 2, repeat: Infinity, ease: 'easeInOut' }}
          >
            <circle cx="150" cy="126" r="9" fill={`url(#${uid}-shell)`} />
            <circle cx="150" cy="126" r="9" fill={`url(#${uid}-gloss)`} />
          </motion.g>
        )}
      </motion.g>

      {/* Celebration sparkles */}
      {animated && (expression === 'celebrating' || expression === 'excited') && (
        <g fill={GLOW}>
          {[
            { x: 44, y: 60, d: 0 },
            { x: 158, y: 66, d: 0.4 },
            { x: 150, y: 150, d: 0.8 },
            { x: 50, y: 146, d: 1.2 },
          ].map((s, i) => (
            <motion.path
              key={i}
              d={`M${s.x} ${s.y - 5} L${s.x + 1.6} ${s.y - 1.6} L${s.x + 5} ${s.y} L${s.x + 1.6} ${s.y + 1.6} L${s.x} ${s.y + 5} L${s.x - 1.6} ${s.y + 1.6} L${s.x - 5} ${s.y} L${s.x - 1.6} ${s.y - 1.6} Z`}
              animate={{ scale: [0, 1, 0], opacity: [0, 1, 0] }}
              transition={{ duration: 1.6, repeat: Infinity, delay: s.d, ease: 'easeInOut' }}
              style={{ transformOrigin: `${s.x}px ${s.y}px` }}
            />
          ))}
        </g>
      )}

      {/* Thinking dots */}
      {animated && expression === 'thinking' && (
        <g fill={SHELL_MID}>
          {[0, 1, 2].map((i) => (
            <motion.circle
              key={i}
              cx={150 + i * 9}
              cy={70 - i * 6}
              r={2.5 + i * 0.6}
              animate={{ opacity: [0.2, 1, 0.2], y: [0, -2, 0] }}
              transition={{ duration: 1.4, repeat: Infinity, delay: i * 0.25, ease: 'easeInOut' }}
            />
          ))}
        </g>
      )}
    </motion.svg>
  );
}

export default MasarCharacterFull;
