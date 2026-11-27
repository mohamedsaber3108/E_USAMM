import { render, screen } from "@testing-library/react";
import { MemoryRouter, Link } from "react-router-dom";
import { describe, expect, it } from "vitest";

import { Button } from "./button";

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

  it("still renders a plain button and the loading spinner without asChild", () => {
    render(<Button loading>Save</Button>);
    const btn = screen.getByRole("button", { name: "Save" });
    expect(btn.hasAttribute("disabled")).toBe(true);
  });
});
