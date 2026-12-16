import { render, screen } from "@testing-library/react";
import { MemoryRouter, Link } from "react-router-dom";
import { afterEach, describe, expect, it, vi } from "vitest";

import { Button, buttonVariants } from "./button";

describe("Button asChild", () => {
  it("renders a single anchor child with href and button classes", () => {
    render(
      <Button asChild variant="outline">
        <a href="/x">Go</a>
      </Button>,
    );
    const link = screen.getByRole("link", { name: "Go" });
    expect(link.getAttribute("href")).toBe("/x");
    expect(link.className).toContain("inline-flex");
    expect(link.className).toContain("border");
  });

  it("works with a router Link that has several inner nodes", () => {
    render(
      <MemoryRouter>
        <Button asChild size="sm">
          <Link to="/y">
            Use <span aria-hidden="true">-&gt;</span>
          </Link>
        </Button>
      </MemoryRouter>,
    );
    expect(screen.getByRole("link").getAttribute("href")).toBe("/y");
  });

  describe("WT-17 cursor flag", () => {
    afterEach(() => vi.unstubAllEnvs());

    it("flag unset: no cursor classes added, same list as 'false'", () => {
      vi.stubEnv("VITE_WT_BUTTON_CURSOR", "");
      const unset = buttonVariants({ variant: "outline", size: "sm" });
      vi.stubEnv("VITE_WT_BUTTON_CURSOR", "false");
      expect(buttonVariants({ variant: "outline", size: "sm" })).toBe(unset);
      expect(unset).not.toContain("cursor-pointer");
      render(<Button>Plain</Button>);
      expect(screen.getByRole("button", { name: "Plain" }).className).not.toContain("cursor-");
    });

    it("flag on: enabled gets cursor-pointer, disabled gets cursor-not-allowed, rest unchanged", () => {
      vi.stubEnv("VITE_WT_BUTTON_CURSOR", "");
      const off = buttonVariants();
      vi.stubEnv("VITE_WT_BUTTON_CURSOR", "true");
      const on = buttonVariants();
      expect(on).toContain("cursor-pointer");
      expect(on).toContain("disabled:cursor-not-allowed");
      expect(on).toContain("aria-disabled:cursor-not-allowed");
      for (const c of off.split(" ")) expect(on.split(" ")).toContain(c);
      render(
        <>
          <Button>On</Button>
          <Button disabled>Off</Button>
          <Button asChild>
            <a href="/z">Link</a>
          </Button>
        </>,
      );
      expect(screen.getByRole("button", { name: "On" }).className).toContain("cursor-pointer");
      const disabled = screen.getByRole("button", { name: "Off" });
      expect(disabled.hasAttribute("disabled")).toBe(true);
      expect(disabled.className).toContain("disabled:cursor-not-allowed");
      expect(screen.getByRole("link", { name: "Link" }).className).toContain("cursor-pointer");
    });

    it("flag on: a caller's own cursor class wins", () => {
      vi.stubEnv("VITE_WT_BUTTON_CURSOR", "1");
      const cls = buttonVariants({ className: "cursor-grab" });
      expect(cls).toContain("cursor-grab");
      expect(cls).not.toMatch(/(^| )cursor-pointer/);
    });
  });

  it("still renders a plain button and the loading spinner without asChild", () => {
    render(<Button loading>Save</Button>);
    const btn = screen.getByRole("button", { name: "Save" });
    expect(btn.hasAttribute("disabled")).toBe(true);
  });
});
