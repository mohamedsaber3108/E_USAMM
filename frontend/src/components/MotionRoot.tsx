import type { ReactNode } from "react";
import { MotionConfig } from "framer-motion";

// Follows the OS "reduce motion" setting: framer-motion skips transform and layout animations.
export function MotionRoot({ children }: { children: ReactNode }) {
  return <MotionConfig reducedMotion="user">{children}</MotionConfig>;
}

export default MotionRoot;
