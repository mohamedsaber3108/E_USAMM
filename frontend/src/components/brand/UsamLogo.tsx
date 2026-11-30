import { useId, type CSSProperties } from "react";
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

// The PNG is a black mark on an opaque white field. An inline SVG filter
// maps brightness to transparency, so no white box shows on any surface.
const TONE_CLASS: Record<UsamLogoTone, string> = {
  auto: "[filter:var(--usam-f-black)] dark:[filter:var(--usam-f-white)]",
  onDark: "[filter:var(--usam-f-white)]",
};

// Row 4 sets alpha = A - luminance (opaque white goes clear, transparent stays clear).
// The filter region is the image box itself. RGB rows: 0 = black mark, 1 = white.
const matrix = (c: number) => [0, 0, 0, 0, c, 0, 0, 0, 0, c, 0, 0, 0, 0, c, -0.2126, -0.7152, -0.0722, 1, 0].join(" ");

export default function UsamLogo({ height = 32, tone = "auto", decorative = false, className }: UsamLogoProps) {
  const width = Math.round(height * RATIO);
  const uid = useId().replace(/:/g, "");
  const black = "usam-f-black-" + uid;
  const white = "usam-f-white-" + uid;
  return (
    <span className="inline-flex shrink-0">
      <svg width="0" height="0" aria-hidden="true" focusable="false" style={{ position: "absolute" }}>
        <filter id={black} x="0" y="0" width="1" height="1" colorInterpolationFilters="sRGB"><feColorMatrix type="matrix" values={matrix(0)} /></filter>
        <filter id={white} x="0" y="0" width="1" height="1" colorInterpolationFilters="sRGB"><feColorMatrix type="matrix" values={matrix(1)} /></filter>
      </svg>
      <img
        src={USAM_LOGO_SRC}
        width={width}
        height={height}
        alt={decorative ? "" : "USAM"}
        aria-hidden={decorative || undefined}
        decoding="async"
        draggable={false}
        className={cn("select-none", TONE_CLASS[tone], className)}
        style={{ height, width: "auto", "--usam-f-black": "url(#" + black + ")", "--usam-f-white": "url(#" + white + ")" } as CSSProperties}
        data-testid="usam-logo"
      />
    </span>
  );
}
