// WT-05b: build-time switch for font preload. VITE_WT_FONT_PRELOAD=1 adds one
// <link rel="preload" as="font" crossorigin> per URL. Unset = no change.
export function applyFontPreloadFlag(
  value: unknown,
  urls: string[],
  head: HTMLElement = document.head,
): boolean {
  if (value !== "1") return false;
  for (const href of urls) {
    const link = document.createElement("link");
    link.setAttribute("rel", "preload");
    link.setAttribute("as", "font");
    link.setAttribute("type", "font/woff2");
    link.setAttribute("crossorigin", "anonymous");
    link.setAttribute("href", href);
    head.appendChild(link);
  }
  return true;
}
