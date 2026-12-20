import * as React from "react";
import { Slot } from "@radix-ui/react-slot";
import { cva, type VariantProps } from "class-variance-authority";
import { motion } from "framer-motion";
import { useReducedMotion } from "@/lib/motionData";

import { cn } from "@/lib/utils";
import { HOVER_SECONDS, pressScale } from "@/lib/motionTokens";

/*
 * WT-17 cursor rules (the native cursor stays; test/noCustomCursor.test.ts enforces it):
 *  - enabled buttons and links styled as buttons: pointer
 *  - disabled (disabled or aria-disabled): not-allowed
 *  - allowed elsewhere: grab, grabbing. Never a cursor image, never a cursor script.
 *  - visible focus ring comes from the focus-visible ring classes below.
 * Build flag VITE_WT_BUTTON_CURSOR ("true" or "1") mirrors backend WT_BUTTON_CURSOR_ENABLED.
 * Unset: class lists are exactly as before.
 * shortcut: a native disabled button has pointer-events-none, so the browser shows the
 * element underneath, not not-allowed. Fix when the owner wants it: drop that class (WT-33 owns the next edit).
 */
export const BUTTON_CURSOR_CLASSES =
  "cursor-pointer disabled:cursor-not-allowed aria-disabled:cursor-not-allowed";

export function isButtonCursorOn(): boolean {
  const v = String(import.meta.env.VITE_WT_BUTTON_CURSOR ?? "").toLowerCase();
  return v === "true" || v === "1";
}

const baseButtonVariants = cva(
  "inline-flex items-center justify-center gap-2 whitespace-nowrap rounded-md text-sm font-medium ring-offset-background transition-all duration-hover focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2 disabled:pointer-events-none disabled:opacity-50 [&_svg]:pointer-events-none [&_svg]:size-4 [&_svg]:shrink-0 [&_svg]:transition-transform [&_svg]:duration-200 group",
  {
    variants: {
      variant: {
        default: "bg-primary text-primary-foreground hover:bg-primary/90 hover:shadow-lg hover:shadow-primary/20",
        destructive: "bg-destructive text-destructive-foreground hover:bg-destructive/90 hover:shadow-lg hover:shadow-destructive/20",
        outline: "border border-input bg-background hover:bg-accent hover:text-accent-foreground hover:border-accent-foreground/20",
        secondary: "bg-secondary text-secondary-foreground hover:bg-secondary/80 hover:shadow-md",
        ghost: "hover:bg-accent hover:text-accent-foreground",
        link: "text-primary underline-offset-4 hover:underline",
      },
      size: {
        default: "h-10 px-4 py-2",
        sm: "h-9 rounded-md px-3",
        lg: "h-11 rounded-md px-8",
        icon: "h-10 w-10",
      },
    },
    defaultVariants: {
      variant: "default",
      size: "default",
    },
  },
);

const buttonVariants = (props?: Parameters<typeof baseButtonVariants>[0]): string => {
  const base = baseButtonVariants(props);
  // Cursor classes go first so a caller's own cursor-* class still wins in cn().
  return isButtonCursorOn() ? cn(BUTTON_CURSOR_CLASSES, base) : base;
};

export interface ButtonProps
  extends React.ButtonHTMLAttributes<HTMLButtonElement>,
    VariantProps<typeof buttonVariants> {
  asChild?: boolean;
  loading?: boolean;
}

const Button = React.forwardRef<HTMLButtonElement, ButtonProps>(
  ({ className, variant, size, asChild = false, loading, children, disabled, ...props }, ref) => {
    const Comp = asChild ? Slot : "button";
    const reduceMotion = useReducedMotion();
    return (
      <motion.div
        whileHover={{ scale: pressScale("hover", reduceMotion, disabled || loading) }}
        whileTap={{ scale: pressScale("tap", reduceMotion, disabled || loading) }}
        style={{ display: 'inline-flex' }}
        transition={{ duration: HOVER_SECONDS }}
      >
        <Comp
          className={cn(buttonVariants({ variant, size, className }))}
          ref={ref}
          disabled={disabled || loading}
          {...props}
        >
          {asChild ? (
            // Slot needs exactly one child element: no spinner sibling here.
            children
          ) : (
            <>
              {loading && (
                <motion.div
                  animate={{ rotate: 360 }}
                  transition={{ duration: 1, repeat: Infinity, ease: "linear" }}
                  className="w-4 h-4 border-2 border-current border-t-transparent rounded-full"
                />
              )}
              {children}
            </>
          )}
        </Comp>
      </motion.div>
    );
  },
);
Button.displayName = "Button";

export { Button, buttonVariants };
