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

// Also scan the two files outside src that can carry a cursor image (frontend/ is one level above src).
const EXTRA = [join(SRC, "..", "tailwind.config.ts"), join(SRC, "..", "index.html")];

// Built from parts so this file does not match its own scan.
// Values may be quoted: cursor: "url('x.png')", cursor: 'url("x.png")', cursor: url(x.png).
const URL_CURSOR = new RegExp("cursor\\s*:\\s*[\"'`]?\\s*" + "url\\(", "i");
const URL_CURSOR_CLASS = new RegExp("cursor-\\[[\"'`]?" + "url\\(", "i");
// tailwind theme: cursor: { custom: "url(...)" } (url inside the cursor object).
const URL_CURSOR_THEME = new RegExp("cursor\\s*:\\s*\\{[^}]*" + "url\\(", "i");
// JS custom cursors: a pointer-move listener (a fake cursor element follows it) or a script that sets the cursor.
const MOVE_LISTENER = new RegExp("addEventListener\\(\\s*[\"'`](mouse|pointer)" + "move[\"'`]", "i");
const MOVE_PROP = new RegExp("\\bon(Mouse|Pointer)" + "Move\\b|\\bon(mouse|pointer)" + "move\\s*=");
const SET_CURSOR = new RegExp("style\\.cursor\\s*=|style\\.setProperty\\(\\s*[\"']cursor[\"']|setAttribute\\(\\s*[\"']style[\"'][^)]*cursor\\s*:", "i");
// Allowlist for MOVE_PROP only. Landing.tsx: onMouseMove tilts the hero cards (rotateX/rotateY springs),
// it does not draw or move a cursor. Add a file here only with the reason beside it.
const MOVE_ALLOW = ["src/pages/Landing.tsx"];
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
      const rel = f.replace(SRC, "src");
      const moveProp = MOVE_PROP.test(text) && !MOVE_ALLOW.includes(rel);
      if (
        URL_CURSOR.test(text) || URL_CURSOR_CLASS.test(text) || URL_CURSOR_THEME.test(text) ||
        CUSTOM_CLASS.test(text) || CURSOR_LIB.test(text) ||
        MOVE_LISTENER.test(text) || SET_CURSOR.test(text) || moveProp
      ) {
        hits.push(rel);
      }
    }
    expect(hits).toEqual([]);
  });

  it("scans tailwind.config.ts and index.html for cursor images", () => {
    for (const f of EXTRA) {
      const text = readFileSync(f, "utf8");
      expect(URL_CURSOR.test(text) || URL_CURSOR_CLASS.test(text) || URL_CURSOR_THEME.test(text)).toBe(false);
    }
  });

  it("keeps the allowlist to files that still have a pointer-move handler", () => {
    for (const rel of MOVE_ALLOW) {
      expect(MOVE_PROP.test(readFileSync(join(SRC, "..", rel), "utf8"))).toBe(true);
    }
  });

  it("detects the bad patterns it looks for", () => {
    expect(URL_CURSOR.test("a{cursor: " + "url(x.png), auto}")).toBe(true);
    expect(URL_CURSOR_CLASS.test("cursor-[" + "url(x.png)]")).toBe(true);
    expect(CUSTOM_CLASS.test('className="custom-cursor"')).toBe(true);
    expect(CURSOR_LIB.test('import C from "kursor"')).toBe(true);
    expect(URL_CURSOR.test("cursor: pointer")).toBe(false);
    expect(URL_CURSOR.test("cursor: \"" + "url('x.png')\"")).toBe(true);
    expect(URL_CURSOR.test("cursor: '" + "url(\"x.png\")'")).toBe(true);
    expect(URL_CURSOR_CLASS.test("cursor-[" + "url('x.png')]")).toBe(true);
    expect(URL_CURSOR_THEME.test("cursor: { custom: \"" + "url(x.png)\" }")).toBe(true);
    expect(MOVE_LISTENER.test("document.addEventListener('mouse" + "move', f)")).toBe(true);
    expect(MOVE_LISTENER.test("window.addEventListener(\"pointer" + "move\", f)")).toBe(true);
    expect(MOVE_PROP.test("<div onMouse" + "Move={f} />")).toBe(true);
    expect(SET_CURSOR.test("document.body.style.cursor = 'none'")).toBe(true);
    expect(SET_CURSOR.test("el.style.setProperty('cursor', 'none')")).toBe(true);
    expect(MOVE_LISTENER.test("addEventListener('click', f)")).toBe(false);
  });
});
