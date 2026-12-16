import { describe, it, expect } from "vitest";
import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { pageTransition } from "./pageTransition";

describe("pageTransition (EDU-FE-03, kit motion tokens)", () => {
  it("site pages fade in 250 ms and rise 8 px with the standard easing", () => {
    const p = pageTransition("/courses", false);
    expect(p.transition.duration).toBe(0.25);
    expect(p.initial).toEqual({ opacity: 0, y: 8 });
    expect(p.exit).toEqual({ opacity: 0, y: -8 });
    expect(p.transition.ease).toEqual([0.22, 1, 0.36, 1]);
  });

  it("admin pages fade in 150 ms with no movement", () => {
    for (const path of ["/admin", "/admin/audit-log"]) {
      const p = pageTransition(path, false);
      expect(p.transition.duration).toBe(0.15);
      expect(p.initial.y).toBe(0);
    }
    expect(pageTransition("/administrator", false).transition.duration).toBe(0.25);
  });

  it("reduced motion: no movement and near-zero time", () => {
    const p = pageTransition("/courses", true);
    expect(p.initial.y).toBe(0);
    expect(p.exit.y).toBe(0);
    expect(p.transition.duration).toBeLessThan(0.001);
  });

  it("the copied kit files (CSS and JSON) match the kit and keep the reduced-motion block", () => {
    const kit = "/home/ec2-user/projects/usam-ops-status/outputs/_shared/kit/";
    const css = readFileSync(resolve(__dirname, "../styles/motion-tokens.css"), "utf8");
    expect(css).toContain("@media (prefers-reduced-motion: reduce)");
    expect(css).toContain("--usam-motion-duration-page-fade: 250ms;");
    let kitCss: string | null = null;
    try { kitCss = readFileSync(kit + "motion-tokens.css", "utf8"); } catch { /* kit not on this machine */ }
    // WT-06 extends the kit: every kit variable line must still be here with the same value.
    if (kitCss !== null) {
      for (const line of kitCss.split("\n").filter((l) => l.trim().startsWith("--usam-"))) expect(css).toContain(line.trim());
    }
    const json = readFileSync(resolve(__dirname, "../styles/motion-tokens.json"), "utf8");
    expect(JSON.parse(json).duration["page-fade"]).toBe("250ms");
    let kitJson: string | null = null;
    try { kitJson = readFileSync(kit + "motion-tokens.json", "utf8"); } catch { /* kit not on this machine */ }
    if (kitJson !== null) {
      const ours = JSON.parse(json);
      const kitObj = JSON.parse(kitJson);
      for (const group of ["duration", "easing", "distance"]) expect(ours[group]).toMatchObject(kitObj[group]);
    }
  });

  it("index.css imports the tokens", () => {
    expect(readFileSync(resolve(__dirname, "../index.css"), "utf8")).toContain('@import "./styles/motion-tokens.css";');
  });
});
