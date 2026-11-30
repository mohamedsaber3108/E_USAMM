import { describe, it, expect } from "vitest";
import { render, screen } from "@testing-library/react";
import { readFileSync, readdirSync, statSync } from "node:fs";
import { resolve, join } from "node:path";
import UsamLogo, { USAM_LOGO_SRC } from "./UsamLogo";

describe("UsamLogo", () => {
  it("renders the official PNG with alt USAM and explicit size", () => {
    render(<UsamLogo height={40} />);
    const img = screen.getByAltText("USAM");
    expect(img.getAttribute("src")).toBe(USAM_LOGO_SRC);
    expect(USAM_LOGO_SRC.endsWith(".png")).toBe(true);
    expect(img.getAttribute("height")).toBe("40");
    expect(img.getAttribute("width")).toBe(String(Math.round(40 * 900 / 491)));
  });

  it("gives each instance its own filter ids", () => {
    render(<><UsamLogo /><UsamLogo /></>);
    const ids = screen.getAllByAltText("USAM").map((el) => el.style.getPropertyValue("--usam-f-black"));
    expect(new Set(ids).size).toBe(2);
  });

  it("is hidden from screen readers when decorative", () => {
    render(<UsamLogo decorative />);
    const img = screen.getByTestId("usam-logo");
    expect(img.getAttribute("alt")).toBe("");
    expect(img.getAttribute("aria-hidden")).toBe("true");
  });

  it("tone onDark applies the white SVG alpha filter, not a blend mode", () => {
    render(<UsamLogo tone="onDark" />);
    const img = screen.getByAltText("USAM");
    expect(img.className).toContain("var(--usam-f-white)");
    expect(img.className).not.toContain("blend");
    const id = img.style.getPropertyValue("--usam-f-white").slice(5, -1);
    const m = document.getElementById(id)?.querySelector("feColorMatrix");
    expect(m?.getAttribute("values")).toBe("0 0 0 0 1 0 0 0 0 1 0 0 0 0 1 -0.2126 -0.7152 -0.0722 1 0");
  });

  it("ships the PNG in public/brand", () => {
    const buf = readFileSync(resolve(__dirname, "../../../public/brand/usam-logo.png"));
    expect(buf.subarray(1, 4).toString()).toBe("PNG");
  });

  it("no source file still points at the old SVG logos", () => {
    const src = resolve(__dirname, "../..");
    const hits: string[] = [];
    const walk = (dir: string) => {
      for (const name of readdirSync(dir)) {
        const full = join(dir, name);
        if (statSync(full).isDirectory()) walk(full);
        else if (/\.(tsx?|css)$/.test(name) && !name.endsWith(".test.tsx")) {
          if (/logo-(dark|light)\.svg/.test(readFileSync(full, "utf8"))) hits.push(full);
        }
      }
    };
    walk(src);
    expect(hits).toEqual([]);
  });
});
