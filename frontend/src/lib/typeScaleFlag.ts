// WT-05a: build-time switch for the type scale. VITE_WT_TYPE_SCALE=1 adds html.wt-type-scale.
export const WT_TYPE_SCALE_CLASS = "wt-type-scale";

export function applyTypeScaleFlag(value: unknown, root: HTMLElement = document.documentElement): boolean {
  const on = value === "1" || value === "true";
  if (on) root.classList.add(WT_TYPE_SCALE_CLASS);
  return on;
}
