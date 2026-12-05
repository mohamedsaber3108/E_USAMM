import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { Dialog, DialogContent, DialogTitle, DialogDescription } from "@/components/ui/dialog";
import { Sheet, SheetContent, SheetTitle, SheetDescription } from "@/components/ui/sheet";
import { AlertDialog, AlertDialogContent, AlertDialogTitle, AlertDialogDescription } from "@/components/ui/alert-dialog";
import config from "../../tailwind.config";
import { HOVER_SECONDS, pressScale } from "./motionTokens";

describe("EDU-FE-03 part 2 motion", () => {
  it("button hover and tap scale is off under reduced motion and while inactive", () => {
    expect(pressScale("hover", false)).toBe(1.02);
    expect(pressScale("tap", false)).toBe(0.98);
    expect(pressScale("hover", true)).toBe(1);
    expect(pressScale("tap", true)).toBe(1);
    expect(pressScale("hover", false, true)).toBe(1);
    expect(pressScale("hover", null)).toBe(1.02);
  });

  it("hover duration comes from the 160 ms token", () => {
    expect(HOVER_SECONDS).toBeCloseTo(0.16);
  });

  it("tailwind durations and easings point at the motion tokens", () => {
    const ext = (config as unknown as { theme: { extend: Record<string, Record<string, string>> } }).theme.extend;
    expect(ext.transitionDuration).toMatchObject({
      hover: "var(--usam-motion-duration-hover)",
      dialog: "var(--usam-motion-duration-dialog)",
      sidebar: "var(--usam-motion-duration-sidebar)",
    });
    expect(ext.transitionTimingFunction.drawer).toBe("var(--usam-motion-easing-drawer)");
  });

  it("dialog and alert dialog use the dialog duration and standard easing", () => {
    render(
      <Dialog open>
        <DialogContent>
          <DialogTitle>Title</DialogTitle>
          <DialogDescription>Text</DialogDescription>
        </DialogContent>
      </Dialog>,
    );
    const dialog = screen.getByRole("dialog");
    expect(dialog.className).toContain("duration-dialog");
    expect(dialog.className).toContain("ease-standard");
    expect(dialog.className).not.toContain("duration-200");
  });

  it("alert dialog uses the dialog tokens", () => {
    render(
      <AlertDialog open>
        <AlertDialogContent>
          <AlertDialogTitle>Title</AlertDialogTitle>
          <AlertDialogDescription>Text</AlertDialogDescription>
        </AlertDialogContent>
      </AlertDialog>,
    );
    expect(screen.getByRole("alertdialog").className).toContain("duration-dialog");
  });

  it("sheet slides with the drawer curve and the sidebar duration", () => {
    render(
      <Sheet open>
        <SheetContent>
          <SheetTitle>Title</SheetTitle>
          <SheetDescription>Text</SheetDescription>
        </SheetContent>
      </Sheet>,
    );
    const sheet = screen.getByRole("dialog");
    expect(sheet.className).toContain("ease-drawer");
    expect(sheet.className).toContain("duration-sidebar");
    expect(sheet.className).not.toMatch(/duration-(300|500)/);
  });
});
