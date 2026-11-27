import { describe, it, expect, vi, beforeEach } from "vitest";
import { render, screen } from "@testing-library/react";

const seen: Array<Record<string, unknown>> = [];

vi.mock("framer-motion", async () => {
  const actual = await vi.importActual<typeof import("framer-motion")>("framer-motion");
  return {
    ...actual,
    MotionConfig: (props: { reducedMotion?: string; children?: React.ReactNode }) => {
      seen.push({ reducedMotion: props.reducedMotion });
      return <actual.MotionConfig {...(props as object)} />;
    },
  };
});

import { motion, useReducedMotion } from "framer-motion";
import { MotionRoot } from "@/components/MotionRoot";

function Probe() {
  const reduce = useReducedMotion();
  return <span data-testid="probe">{String(reduce)}</span>;
}

describe("reduced motion (T-26)", () => {
  beforeEach(() => {
    seen.length = 0;
    window.matchMedia = vi.fn().mockImplementation((query: string) => ({
      matches: query.includes("prefers-reduced-motion"),
      media: query,
      onchange: null,
      addListener: vi.fn(),
      removeListener: vi.fn(),
      addEventListener: vi.fn(),
      removeEventListener: vi.fn(),
      dispatchEvent: vi.fn(),
    })) as unknown as typeof window.matchMedia;
  });

  it("root wrapper passes reducedMotion=user and a looping element does not move", async () => {
    render(
      <MotionRoot>
        <Probe />
        <motion.div
          data-testid="loop"
          animate={{ rotate: 360 }}
          transition={{ duration: 0.2, repeat: Infinity, ease: "linear" }}
        />
      </MotionRoot>,
    );
    expect(seen[0]).toEqual({ reducedMotion: "user" });
    expect(screen.getByTestId("probe").textContent).toBe("true");
    // Reduced motion jumps to the end value at once; a running loop would keep changing it.
    await new Promise((r) => setTimeout(r, 100));
    const first = screen.getByTestId("loop").style.transform;
    await new Promise((r) => setTimeout(r, 150));
    expect(screen.getByTestId("loop").style.transform).toBe(first);
  });
});
