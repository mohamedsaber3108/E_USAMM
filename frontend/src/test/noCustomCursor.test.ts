import { readdirSync, readFileSync, statSync } from "node:fs";
import { join } from "node:path";
import { describe, expect, it } from "vitest";

// WT-17: the native cursor stays. No custom cursor image, class or script (OPP-37 is NOT SUITABLE).
const SRC = join(__dirname, "..");

function walk(dir: string, out: string[] = []): string[] {
  for (const name of readdirSync(dir)) {
    const p = join(dir, name);
    if (statSync(p).isDirectory()) walk(p, out);
    else if (/\.(ts|tsx|js|jsx|css|html)$/.test(name)) out.push(p);
  }
  return out;
}

// Built from parts so this file does not match its own scan.
const URL_CURSOR = new RegExp("cursor\\s*:\\s*" + "url\\(", "i");
const URL_CURSOR_CLASS = new RegExp("cursor-\\[" + "url\\(", "i");
const CUSTOM_CLASS = /(^|[\s"'`.])(custom-cursor|cursor-ring|cursor-dot|cursor-follower)([\s"'`:{,]|$)/;
const CURSOR_LIB = /from\s+["'](react-custom-cursor|custom-cursor|react-animated-cursor|cursor-effects|kursor)/;

describe("no custom cursor under frontend/src", () => {
  const files = walk(SRC).filter((f) => !f.endsWith("noCustomCursor.test.ts"));

  it("scans a real file set", () => {
    expect(files.length).toBeGreaterThan(50);
  });

  it("has no cursor image, custom cursor class or cursor library", () => {
    const hits: string[] = [];
    for (const f of files) {
      const text = readFileSync(f, "utf8");
      if (URL_CURSOR.test(text) || URL_CURSOR_CLASS.test(text) || CUSTOM_CLASS.test(text) || CURSOR_LIB.test(text)) {
        hits.push(f.replace(SRC, "src"));
      }
    }
    expect(hits).toEqual([]);
  });

  it("detects the bad patterns it looks for", () => {
    expect(URL_CURSOR.test("a{cursor: " + "url(x.png), auto}")).toBe(true);
    expect(URL_CURSOR_CLASS.test("cursor-[" + "url(x.png)]")).toBe(true);
    expect(CUSTOM_CLASS.test('className="custom-cursor"')).toBe(true);
    expect(CURSOR_LIB.test('import C from "kursor"')).toBe(true);
    expect(URL_CURSOR.test("cursor: pointer")).toBe(false);
  });
});
