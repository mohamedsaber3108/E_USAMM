import { cn } from "@/lib/utils";

/** Official USAM logo (order 017): the owner's PNG, never a redrawn SVG. */
export const USAM_LOGO_SRC = "/brand/usam-logo.png";
const RATIO = 900 / 491; // intrinsic size of usam-logo.png

export type UsamLogoTone = "auto" | "onDark";

interface UsamLogoProps {
  /** Rendered height in px; width follows the PNG aspect ratio. */
  height?: number;
  /**
   * auto: black mark on light theme, white mark on dark theme.
   * onDark: always white, for coloured or dark panels.
   */
  tone?: UsamLogoTone;
  /** Hide from screen readers when a nearby label already says USAM. */
  decorative?: boolean;
  className?: string;
}

// The PNG is a black mark on an opaque white field. Blend modes drop the
// white field: multiply on light surfaces; invert + screen on dark ones.
const TONE_CLASS: Record<UsamLogoTone, string> = {
  auto: "mix-blend-multiply dark:invert dark:mix-blend-screen",
  onDark: "invert mix-blend-screen",
};

export default function UsamLogo({ height = 32, tone = "auto", decorative = false, className }: UsamLogoProps) {
  const width = Math.round(height * RATIO);
  return (
    <img
      src={USAM_LOGO_SRC}
      width={width}
      height={height}
      alt={decorative ? "" : "USAM"}
      aria-hidden={decorative || undefined}
      decoding="async"
      draggable={false}
      className={cn("select-none", TONE_CLASS[tone], className)}
      style={{ height, width: "auto" }}
      data-testid="usam-logo"
    />
  );
}
