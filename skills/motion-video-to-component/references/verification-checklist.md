# Verification Checklist (Two-Layer Gate)

Every component must pass **both** layers before being marked `READY`.

## Layer 1 — Static & Typecheck Checks

Test file convention: `tests/test_mv_<id>_components.py`.

- [ ] **Artifacts present:** `<ComponentName>.tsx`, `<ComponentName>.css`, `DESIGN.md`, `source.mp4` (when sourced from video), and at least 6 `frames/frame_*.png` files exist.
- [ ] **8-token contract:** All 8 tokens (`--mv-surface`, `--mv-glass-tint`, `--mv-border`, `--mv-text-primary`, `--mv-text-muted`, `--mv-accent`, `--mv-success`, `--mv-error`) are:
  - declared in `<ComponentName>.css`
  - documented in `DESIGN.md`
  - overridable via `theme` props in `<ComponentName>.tsx`
- [ ] **Core tokens consumed:** `var(--mv-surface`, `var(--mv-accent`, and `var(--mv-text-primary` each appear in `<ComponentName>.css`.
- [ ] **Motion & reduced motion:** CSS contains `@keyframes` or `transition` AND includes `@media (prefers-reduced-motion: reduce)`.
- [ ] **Registry entry:** `registry.json` marks the ID `"READY"`, links `<ComponentName>.tsx`, and provides at least 3 theme `presets`.
- [ ] **Strict TypeScript:** `tsc --noEmit --strict --jsx react-jsx --moduleResolution bundler --module esnext --target es2022` exits `0`.

## Layer 2 — Real-Browser Checks (Playwright Chromium)

Test file convention: `tests/test_mv_<id>_browser.py`.

- [ ] **Bundle & mount:** Bundle the component (e.g. with `esbuild`) and mount twice on the same page: once with default colors, once with a synthetic high-contrast skin (e.g. `accent: "#ff00aa"`, `textPrimary: "#00ff66"`, `surface: "#102030"`).
- [ ] **Rendered skin proof:** Inspect computed styles (`getComputedStyle`) across the custom-skinned stage and confirm the synthetic accent RGB actually paints real pixels (and differs from the default stage).
- [ ] **Motion proof:** Confirm active Web Animations (`document.getAnimations()`) or non-zero `transitionDuration` exist inside the stage.
- [ ] **Interactive flow proof:** Click through primary states (tabs, toggles, step buttons, submit/reset, validation error) and confirm visible DOM/state updates.
- [ ] **Layout containment:** Verify rendered stage dimensions are non-zero and interactive buttons stay inside the stage container without clipping or overlapping.
- [ ] **Reduced-motion proof:** Reload with `reduced_motion="reduce"` and confirm keyframes/transitions are stilled cleanly while all content remains visible and usable.
- [ ] **Zero errors:** Zero `pageerror` exceptions and zero `console.error` messages.

## Exit Rule

Run both layers (`python3 -m pytest -q -p no:warnings tests/test_mv_<id>_components.py tests/test_mv_<id>_browser.py`). Do not report completion unless exit code is `0`.
