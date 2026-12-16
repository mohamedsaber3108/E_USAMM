import type { Config } from "tailwindcss";
import motionTokens from "./src/styles/motion-tokens.json";

// WT-05a type scale used only when VITE_WT_TYPE_SCALE=1 (class html.wt-type-scale).
// Each step: [font size px, Latin line height px, Arabic line height px].
// Arabic line heights are INFERRED (more room for marks), not read from an audit.
// src/index.css repeats these values as --wt-* variables; typeScale.test.ts keeps them equal.
export const wtTypeScale = {
  xs: [12, 18, 22],
  sm: [13, 18, 24],
  base: [15, 22, 28],
  lg: [17, 26, 30],
  xl: [20, 28, 34],
  "2xl": [24, 32, 38],
  "3xl": [30, 38, 44],
  "4xl": [36, 44, 52],
  "5xl": [48, 56, 64],
  "6xl": [60, 68, 76],
  "7xl": [72, 80, 88],
} as const;

// Sizes used when the flag is OFF (today's values). They are the var() fallbacks below.
export const wtOffScale = {
  xs: [11, 16],
  sm: [13, 18],
  base: [15, 22],
  lg: [17, 26],
  xl: [20, 28],
  "2xl": [24, 32],
  "3xl": [30, 38],
  "4xl": [36, 44],
  "5xl": [48, 56],
  "6xl": [60, 68],
  "7xl": [72, 80],
} as const;

// Tailwind reads the variables itself, so text-N, md:text-N and leading-* / tracking-* keep Tailwind's normal order.
const wtFontSize = Object.fromEntries(
  Object.entries(wtOffScale).map(([k, [fs, lh]]) => [
    k,
    [`var(--wt-fs-${k}, ${fs}px)`, { lineHeight: `var(--wt-lh-${k}, ${lh}px)` }],
  ]),
) as Record<string, [string, { lineHeight: string }]>;

export default {
  darkMode: ["class"],
  content: ["./pages/**/*.{ts,tsx}", "./components/**/*.{ts,tsx}", "./app/**/*.{ts,tsx}", "./src/**/*.{ts,tsx}"],
  prefix: "",
  theme: {
    container: {
      center: true,
      padding: "2rem",
      screens: {
        "2xl": "1400px",
      },
    },
    extend: {
      // WT-06: one key per token in motion-tokens.json, each pointing at its CSS variable.
      transitionDuration: Object.fromEntries(
        Object.keys(motionTokens.duration).map((k) => [k, `var(--usam-motion-duration-${k})`]),
      ),
      transitionTimingFunction: Object.fromEntries(
        Object.keys(motionTokens.easing).map((k) => [k, `var(--usam-motion-easing-${k})`]),
      ),
      fontFamily: {
        heading: ['"IBM Plex Sans"', '"IBM Plex Sans Arabic"', 'sans-serif'],
        body: ['"IBM Plex Sans"', '"IBM Plex Sans Arabic"', 'sans-serif'],
        // Arabic fonts — activated via CSS [dir="rtl"] rule in index.css
        // and available as Tailwind utilities (e.g. className="font-arabic")
        arabic: ['"IBM Plex Sans Arabic"', '"IBM Plex Sans"', '"Noto Sans Arabic"', 'sans-serif'],
        'arabic-heading': ['"IBM Plex Sans Arabic"', '"IBM Plex Sans"', 'sans-serif'],
      },
      fontSize: {
        ...wtFontSize,
        'h1': 'clamp(36px, 5vw, 48px)',
        'h2': 'clamp(28px, 4vw, 36px)',
        'h3': 'clamp(20px, 3vw, 24px)',
        'body': 'clamp(14px, 2vw, 16px)',
      },
      boxShadow: {
        "level-1": "var(--shadow-1)",
        "level-2": "var(--shadow-2)",
        "level-3": "var(--shadow-3)",
      },
      zIndex: {
        base: "var(--z-base)",
        sticky: "var(--z-sticky)",
        dropdown: "var(--z-dropdown)",
        overlay: "var(--z-overlay)",
        modal: "var(--z-modal)",
        toast: "var(--z-toast)",
      },
      minWidth: { target: "var(--target-min)" },
      minHeight: { target: "var(--target-min)" },
      borderColor: {
        subtle: "hsl(var(--border-subtle))",
        strong: "hsl(var(--border-strong))",
      },
      ringColor: { focus: "hsl(var(--focus-ring))" },
      colors: {
        surface: {
          1: "hsl(var(--surface-1))",
          2: "hsl(var(--surface-2))",
          3: "hsl(var(--surface-3))",
        },
        text: {
          1: "hsl(var(--text-1))",
          2: "hsl(var(--text-2))",
          3: "hsl(var(--text-3))",
        },
        state: {
          success: "hsl(var(--state-success))",
          "success-bg": "hsl(var(--state-success-bg))",
          warning: "hsl(var(--state-warning))",
          "warning-bg": "hsl(var(--state-warning-bg))",
          danger: "hsl(var(--state-danger))",
          "danger-bg": "hsl(var(--state-danger-bg))",
          info: "hsl(var(--state-info))",
          "info-bg": "hsl(var(--state-info-bg))",
        },
        border: "hsl(var(--border))",
        input: "hsl(var(--input))",
        ring: "hsl(var(--ring))",
        background: "hsl(var(--background))",
        foreground: "hsl(var(--foreground))",
        primary: {
          DEFAULT: "hsl(var(--primary))",
          foreground: "hsl(var(--primary-foreground))",
        },
        secondary: {
          DEFAULT: "hsl(var(--secondary))",
          foreground: "hsl(var(--secondary-foreground))",
        },
        destructive: {
          DEFAULT: "hsl(var(--destructive))",
          foreground: "hsl(var(--destructive-foreground))",
        },
        success: {
          DEFAULT: "hsl(var(--success))",
          foreground: "hsl(var(--success-foreground))",
        },
        warning: {
          DEFAULT: "hsl(var(--warning))",
          foreground: "hsl(var(--warning-foreground))",
        },
        info: {
          DEFAULT: "hsl(var(--info))",
          foreground: "hsl(var(--info-foreground))",
        },
        muted: {
          DEFAULT: "hsl(var(--muted))",
          foreground: "hsl(var(--muted-foreground))",
        },
        accent: {
          DEFAULT: "hsl(var(--accent))",
          foreground: "hsl(var(--accent-foreground))",
          orange: "hsl(25, 95%, 58%)",
          purple: "hsl(270, 75%, 60%)",
          emerald: "hsl(160, 84%, 45%)",
        },
        popover: {
          DEFAULT: "hsl(var(--popover))",
          foreground: "hsl(var(--popover-foreground))",
        },
        card: {
          DEFAULT: "hsl(var(--card))",
          foreground: "hsl(var(--card-foreground))",
          red: "hsl(var(--card-red))",
          green: "hsl(var(--card-green))",
          blue: "hsl(var(--card-blue))",
          yellow: "hsl(var(--card-yellow))",
          black: "hsl(var(--card-black))",
        },
        teal: {
          50: "hsl(180, 60%, 97%)",
          100: "hsl(180, 55%, 92%)",
          200: "hsl(180, 50%, 85%)",
          300: "hsl(180, 45%, 75%)",
          400: "hsl(178, 50%, 55%)",
          500: "hsl(178, 60%, 40%)",
          600: "hsl(178, 65%, 35%)",
          700: "hsl(178, 70%, 25%)",
          800: "hsl(178, 75%, 18%)",
          900: "hsl(178, 80%, 13%)",
          950: "hsl(178, 80%, 8%)",
        },
        usam: {
          teal: "hsl(var(--deep-teal))",
          gray: "hsl(var(--medium-gray))",
          light: "hsl(var(--light-gray))",
          accent: "hsl(var(--accent-teal))",
        },
        sidebar: {
          DEFAULT: "hsl(var(--sidebar-background))",
          foreground: "hsl(var(--sidebar-foreground))",
          primary: "hsl(var(--sidebar-primary))",
          "primary-foreground": "hsl(var(--sidebar-primary-foreground))",
          accent: "hsl(var(--sidebar-accent))",
          "accent-foreground": "hsl(var(--sidebar-accent-foreground))",
          border: "hsl(var(--sidebar-border))",
          ring: "hsl(var(--sidebar-ring))",
        },
      },
      borderRadius: {
        lg: "var(--radius)",
        md: "calc(var(--radius) - 2px)",
        sm: "calc(var(--radius) - 4px)",
      },
      keyframes: {
        "accordion-down": {
          from: { height: "0" },
          to: { height: "var(--radix-accordion-content-height)" },
        },
        "accordion-up": {
          from: { height: "var(--radix-accordion-content-height)" },
          to: { height: "0" },
        },
        "fade-in": {
          "0%": { opacity: "0", transform: "translateY(10px)" },
          "100%": { opacity: "1", transform: "translateY(0)" },
        },
        "scale-in": {
          "0%": { opacity: "0", transform: "scale(0.95)" },
          "100%": { opacity: "1", transform: "scale(1)" },
        },
        "slide-up": {
          "0%": { opacity: "0", transform: "translateY(20px)" },
          "100%": { opacity: "1", transform: "translateY(0)" },
        },
        "float": {
          "0%, 100%": { transform: "translateY(0)" },
          "50%": { transform: "translateY(-10px)" },
        },
        "pulse-glow": {
          "0%, 100%": { boxShadow: "0 0 20px rgba(10, 56, 54, 0.3)" },
          "50%": { boxShadow: "0 0 40px rgba(10, 56, 54, 0.6)" },
        },
        "shimmer": {
          "0%": { backgroundPosition: "-200% 0" },
          "100%": { backgroundPosition: "200% 0" },
        },
        "bounce-subtle": {
          "0%, 100%": { transform: "translateY(0)" },
          "50%": { transform: "translateY(-4px)" },
        },
        "gradient-shift": {
          "0%, 100%": { backgroundPosition: "0% 50%" },
          "50%": { backgroundPosition: "100% 50%" },
        },
        "counter-up": {
          "0%": { opacity: "0", transform: "translateY(10px)" },
          "100%": { opacity: "1", transform: "translateY(0)" },
        },
      },
      animation: {
        "accordion-down": "accordion-down 0.2s ease-out",
        "accordion-up": "accordion-up 0.2s ease-out",
        "fade-in": "fade-in 0.5s ease-out",
        "scale-in": "scale-in 0.3s ease-out",
        "slide-up": "slide-up 0.5s ease-out",
        "float": "float 3s ease-in-out infinite",
        "pulse-glow": "pulse-glow 2s ease-in-out infinite",
        "shimmer": "shimmer 2s infinite linear",
        "bounce-subtle": "bounce-subtle 2s ease-in-out infinite",
        "gradient-shift": "gradient-shift 3s ease infinite",
        "counter-up": "counter-up 0.6s ease-out forwards",
      },
    },
  },
  plugins: [require("tailwindcss-animate")],
} satisfies Config;
