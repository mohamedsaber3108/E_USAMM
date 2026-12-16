import tokens from "@/styles/motion-tokens.json";

// Kit values are CSS strings such as "250ms" or "8px"; framer-motion wants seconds and numbers.
export const ms = (v: string) => parseFloat(v) / 1000;
const px = (v: string) => parseFloat(v);
export const bezier = (v: string) =>
  v.replace(/^cubic-bezier\(|\)$/g, "").split(",").map((n) => parseFloat(n)) as [number, number, number, number];

/**
 * Page fade from the USAM kit tokens (EDU-FE-03): 250 ms rise for site pages,
 * 150 ms fade for admin pages. Under reduced motion: opacity only, no movement, near-zero time.
 */
export function pageTransition(pathname: string, reduced: boolean) {
  const admin = pathname === "/admin" || pathname.startsWith("/admin/");
  const rise = reduced || admin ? 0 : px(tokens.distance.rise);
  const duration = reduced ? ms(tokens.reducedMotion.duration) : ms(admin ? tokens.duration["page-fade-admin"] : tokens.duration["page-fade"]);
  return {
    initial: { opacity: 0, y: rise },
    animate: { opacity: 1, y: 0 },
    exit: { opacity: 0, y: rise ? -rise : 0 },
    transition: { duration, ease: bezier(tokens.easing.standard) },
  };
}
