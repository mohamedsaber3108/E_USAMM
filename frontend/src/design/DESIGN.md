# Design index

Where the design values live. No code here.

| Topic | File |
|---|---|
| All tokens, with file:line | `frontend/src/design/TOKENS.md` |
| Colour, radius and dark-mode variables | `frontend/src/index.css` (`:root` line 17, `.dark` line 81) |
| Tailwind mapping, type scale, fonts, keyframes | `frontend/tailwind.config.ts` |
| Motion durations and easing | `frontend/src/styles/motion-tokens.css` and `motion-tokens.json` |
| Hard-coded colours (debt list) | `frontend/src/design/TOKENS.md`, section 8 |

Rules of thumb:

- Use a variable (`bg-background`, `text-foreground`, `border-border`) and not `bg-white` or a hex value. Variables follow dark mode.
- Use `duration-hover`, `duration-dialog`, `duration-sidebar`, `ease-standard`, `ease-drawer` for motion. They go to 0.01ms under reduced motion.
- If you add a `--*` variable to `:root` in `index.css`, add it to `TOKENS.md` too. (A vitest guard for this is in the T9 plan row. It is not part of this docs-only change.)
