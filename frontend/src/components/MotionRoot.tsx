import { useEffect } from "react";
import type { ReactNode } from "react";
import { MotionConfig } from "framer-motion";
import { REDUCE_MOTION_CLASS, useReduceMotionSwitch } from "@/lib/motionData";
import { useSaveData } from "@/lib/dataSaver";

// Follows the OS "reduce motion" setting: framer-motion skips transform and layout animations.
// WT-40: when the in-app Reduce motion switch is on (flag VITE_WT_MOTION_DATA), it is forced on
// and html.wt-reduce-motion calms CSS motion. The OS setting still applies in every case.
// WT-22: Save data also calms motion (same class). It can only turn motion down, never up.
export function MotionRoot({ children }: { children: ReactNode }) {
  const reduce = useReduceMotionSwitch();
  const save = useSaveData();
  const forced = reduce || save;
  useEffect(() => {
    const root = document.documentElement;
    root.classList.toggle(REDUCE_MOTION_CLASS, forced);
    return () => root.classList.remove(REDUCE_MOTION_CLASS);
  }, [forced]);
  return <MotionConfig reducedMotion={forced ? "always" : "user"}>{children}</MotionConfig>;
}

export default MotionRoot;
