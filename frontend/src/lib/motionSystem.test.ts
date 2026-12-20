import { describe, it, expect } from "vitest";
import { readFileSync, readdirSync } from "node:fs";
import { resolve } from "node:path";
import tokens from "@/styles/motion-tokens.json";
import config from "../../tailwind.config";
import { DURATIONS_MS, EASINGS, EASING_POINTS, DISTANCES, SPRING, REDUCED_MOTION_MS } from "./motionTokens";

const read = (rel: string) => readFileSync(resolve(__dirname, rel), "utf8");
const css = read("../styles/motion-tokens.css");
const rootBlock = css.split("@media")[0];
const reducedBlock = css.split("@media")[1];

describe("WT-06 motion token system", () => {
  it("adds instant 100, emphasis 400, celebrate 800, exit easing and a spring", () => {
    expect(DURATIONS_MS.instant).toBe(100);
    expect(DURATIONS_MS.emphasis).toBe(400);
    expect(DURATIONS_MS.celebrate).toBe(800);
    expect(EASINGS.exit).toMatch(/^cubic-bezier\(/);
    expect(EASING_POINTS.exit).toHaveLength(4);
    expect(SPRING.type).toBe("spring");
    expect(SPRING.stiffness).toBeGreaterThan(0);
  });

  it("every token has a value in TS, JSON and the :root CSS block", () => {
    for (const [k, v] of Object.entries(tokens.duration)) {
      expect(DURATIONS_MS[k as keyof typeof DURATIONS_MS]).toBeGreaterThan(0);
      expect(rootBlock).toContain(`--usam-motion-duration-${k}: ${v};`);
    }
    for (const [k, v] of Object.entries(tokens.easing)) expect(rootBlock).toContain(`--usam-motion-easing-${k}: ${v};`);
    for (const k of Object.keys(DISTANCES)) expect(rootBlock).toMatch(new RegExp(`--usam-motion-(distance-)?${k}: `));
  });

  it("celebrate is the longest short duration and stays at or under 800 ms (hero is the 5 s exception)", () => {
    for (const [k, v] of Object.entries(DURATIONS_MS)) if (k !== "hero") expect(v).toBeLessThanOrEqual(800);
  });

  it("reduced motion values are 0 or near 0 for every duration and distance", () => {
    expect(REDUCED_MOTION_MS).toBeLessThanOrEqual(1);
    for (const k of Object.keys(tokens.duration)) {
      expect(reducedBlock).toContain(`--usam-motion-duration-${k}: 0.01ms;`);
    }
    expect(reducedBlock).toContain("--usam-motion-distance-rise: 0px;");
    expect(reducedBlock).toContain("--usam-motion-distance-slide: 0px;");
  });

  it("tailwind has a duration and easing key per token and the old keys are unchanged", () => {
    const ext = (config as unknown as { theme: { extend: Record<string, Record<string, string>> } }).theme.extend;
    for (const k of Object.keys(tokens.duration)) expect(ext.transitionDuration[k]).toBe(`var(--usam-motion-duration-${k})`);
    for (const k of Object.keys(tokens.easing)) expect(ext.transitionTimingFunction[k]).toBe(`var(--usam-motion-easing-${k})`);
    expect(ext.transitionDuration.hover).toBe("var(--usam-motion-duration-hover)");
    expect(ext.transitionTimingFunction.drawer).toBe("var(--usam-motion-easing-drawer)");
  });

  it("easing points are the exact numbers from the CSS strings", () => {
    expect(EASING_POINTS).toEqual({
      standard: [0.22, 1, 0.36, 1],
      drawer: [0.32, 0.72, 0, 1],
      exit: [0.4, 0, 1, 1],
    });
    for (const [k, v] of Object.entries(EASINGS)) {
      expect(v).toBe(`cubic-bezier(${EASING_POINTS[k as keyof typeof EASING_POINTS].join(", ")})`);
    }
  });

  it("no new transition: all in src/styles (baseline: mobile.css has 3, to be fixed later)", () => {
    const dir = resolve(__dirname, "../styles");
    const baseline: Record<string, number> = { "mobile.css": 3 };
    const found: Record<string, number> = {};
    for (const f of readdirSync(dir).filter((n) => n.endsWith(".css"))) {
      const n = (readFileSync(resolve(dir, f), "utf8").match(/transition(-property)?\s*:\s*all\b/g) ?? []).length;
      if (n) found[f] = n;
    }
    expect(found).toEqual(baseline);
  });

  it("index.css has no transition: all and keeps the global reduced-motion rule", () => {
    const index = read("../index.css");
    expect(index).not.toMatch(/transition\s*:\s*all\b/);
    expect(index).not.toMatch(/transition-property\s*:\s*all\b/);
    expect(index).toContain("@media (prefers-reduced-motion: reduce)");
    expect(index).toContain("transition-duration: 0.01ms !important;");
  });
});
