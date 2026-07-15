interface MasarIconProps {
  size?: number;
  className?: string;
}

/**
 * Masar (مسار) AI Learning Coach Icon
 * 
 * Design concept: A compass/path symbol representing:
 * - Learning journey navigation
 * - Guiding path forward
 * - Growth and progress
 * - Professional, premium feel
 * 
 * Uses primary brand color (#0d9488 teal)
 */
export function MasarIcon({ size = 24, className = '' }: MasarIconProps) {
  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 32 32"
      fill="none"
      xmlns="http://www.w3.org/2000/svg"
      className={className}
      aria-hidden="true"
    >
      {/* Outer circle - represents the learning journey */}
      <circle
        cx="16"
        cy="16"
        r="14"
        stroke="currentColor"
        strokeWidth="2"
        fill="none"
        opacity="0.3"
      />
      
      {/* Inner compass rose - represents guidance */}
      <g transform="translate(16, 16)">
        {/* North pointer (main direction) */}
        <path
          d="M0 -10 L3 -2 L0 -4 L-3 -2 Z"
          fill="currentColor"
        />
        {/* South pointer */}
        <path
          d="M0 10 L3 2 L0 4 L-3 2 Z"
          fill="currentColor"
          opacity="0.5"
        />
        {/* East pointer */}
        <path
          d="M10 0 L2 3 L4 0 L2 -3 Z"
          fill="currentColor"
          opacity="0.5"
        />
        {/* West pointer */}
        <path
          d="M-10 0 L-2 3 L-4 0 L-2 -3 Z"
          fill="currentColor"
          opacity="0.5"
        />
      </g>
      
      {/* Center dot - represents the learner */}
      <circle
        cx="16"
        cy="16"
        r="2.5"
        fill="currentColor"
      />
      
      {/* Path arc - represents the learning path forward */}
      <path
        d="M16 6 A10 10 0 0 1 26 16"
        stroke="currentColor"
        strokeWidth="2.5"
        strokeLinecap="round"
        fill="none"
      />
      
      {/* Arrow head on path - direction of growth */}
      <path
        d="M24 12 L26 16 L22 16"
        fill="currentColor"
      />
    </svg>
  );
}

/**
 * Compact version for small spaces (navbar, headers)
 */
export function MasarIconCompact({ size = 20, className = '' }: MasarIconProps) {
  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 24 24"
      fill="none"
      xmlns="http://www.w3.org/2000/svg"
      className={className}
      aria-hidden="true"
    >
      {/* Compass outline */}
      <circle
        cx="12"
        cy="12"
        r="10"
        stroke="currentColor"
        strokeWidth="1.5"
        fill="none"
        opacity="0.25"
      />
      
      {/* Directional arrow (north-east) - represents forward progress */}
      <path
        d="M12 4 L14 10 L12 8 L10 10 Z"
        fill="currentColor"
      />
      
      {/* Path arc */}
      <path
        d="M12 4 A8 8 0 0 1 20 12"
        stroke="currentColor"
        strokeWidth="2"
        strokeLinecap="round"
        fill="none"
      />
      
      {/* Center point */}
      <circle
        cx="12"
        cy="12"
        r="2"
        fill="currentColor"
      />
    </svg>
  );
}

/**
 * Large version for empty states and welcome screens
 */
export function MasarIconLarge({ size = 64, className = '' }: MasarIconProps) {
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
      {/* Outer decorative ring */}
      <circle
        cx="32"
        cy="32"
        r="28"
        stroke="currentColor"
        strokeWidth="2"
        fill="none"
        opacity="0.15"
      />
      
      {/* Main circle */}
      <circle
        cx="32"
        cy="32"
        r="22"
        stroke="currentColor"
        strokeWidth="2.5"
        fill="none"
        opacity="0.3"
      />
      
      {/* Compass rose */}
      <g transform="translate(32, 32)">
        {/* North - primary direction */}
        <path
          d="M0 -16 L5 -4 L0 -7 L-5 -4 Z"
          fill="currentColor"
        />
        {/* South */}
        <path
          d="M0 16 L5 4 L0 7 L-5 4 Z"
          fill="currentColor"
          opacity="0.4"
        />
        {/* East */}
        <path
          d="M16 0 L4 5 L7 0 L4 -5 Z"
          fill="currentColor"
          opacity="0.4"
        />
        {/* West */}
        <path
          d="M-16 0 L-4 5 L-7 0 L-4 -5 Z"
          fill="currentColor"
          opacity="0.4"
        />
      </g>
      
      {/* Learning path arc */}
      <path
        d="M32 12 A20 20 0 0 1 52 32"
        stroke="currentColor"
        strokeWidth="3"
        strokeLinecap="round"
        fill="none"
      />
      
      {/* Arrow head */}
      <path
        d="M48 24 L52 32 L44 32"
        fill="currentColor"
      />
      
      {/* Center - learner position */}
      <circle
        cx="32"
        cy="32"
        r="4"
        fill="currentColor"
      />
      
      {/* Small accent dots */}
      <circle cx="32" cy="8" r="1.5" fill="currentColor" opacity="0.6" />
      <circle cx="56" cy="32" r="1.5" fill="currentColor" opacity="0.6" />
      <circle cx="32" cy="56" r="1.5" fill="currentColor" opacity="0.6" />
      <circle cx="8" cy="32" r="1.5" fill="currentColor" opacity="0.6" />
    </svg>
  );
}

export default MasarIcon;