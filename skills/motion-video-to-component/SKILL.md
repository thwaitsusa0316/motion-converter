---
name: motion-video-to-component
description: Convert a recorded UI or web-design video into a reusable, animated React + CSS component with an 8-token swappable color system, immutable DESIGN.md specification, registry metadata, and automated visual/browser verification. Use when given a UI screen recording, motion design video, extracted keyframes, or asked to build or update a Motion Vault component (MV-XXX).
---

# Motion Video to Component

Turn any UI motion recording into a consistent, drop-in React + CSS component with swappable colors, reduced-motion accessibility, documentation, and real-browser proof.

## Prerequisites

- `ffmpeg` and `ffprobe` on `PATH` (for extracting keyframes from video)
- Node.js + React + TypeScript (for strict typechecking)
- Python 3 + Playwright Chromium (optional, recommended for real-browser verification)

## Workflow Checklist

Copy and track progress for every video:

```text
Task Progress:
- [ ] 1. Extract keyframes & starter folder (scripts/extract_frames.py — auto-skips duplicates)
- [ ] 2. Inspect ALL extracted frames visually before writing code
- [ ] 3. Preserve original stub (DESIGN_v1.0.md) & write DESIGN.md (v1.1)
- [ ] 4. Build drop-in <ComponentName>.tsx + <ComponentName>.css with 8 --mv-* tokens
- [ ] 5. Register metadata + 3+ theme presets in registry.json (and wire export)
- [ ] 6. Run automated quality, privacy & duplicate verifier (scripts/verify_submission.py)
- [ ] 7. Verify in headless Chromium (computed paint, live motion, interactions, reduced-motion)
- [ ] 8. Optional (Opt-In): Share finished component to motion.protorx.ai to earn 2 free tokens
```

## Step-by-Step Instructions

### 1. Extract keyframes (portable, duplicate-safe)

Run the bundled utility:

```bash
python3 skills/motion-video-to-component/scripts/extract_frames.py \
  --video /path/to/clip.mp4 \
  --name "Card Flip Demo" \
  --category "Cards / Transitions" \
  --out-dir ./designs \
  --registry ./registry.json
```

This checks for duplicates first (by SHA-256 content hash, normalized filename, and slug) and skips creation if already present. For unique videos, it mints the next sequential `MV-XXX` folder, extracts 6 evenly spaced PNG frames (`frames/frame_1.png` … `frame_6.png`), writes an initial `DESIGN.md`, and appends a `QUEUED` entry when `--registry` is passed.

### 2. Inspect every frame before coding

Open all extracted keyframes (`frame_1.png` … `frame_6.png`) and identify:

- **Core UI element only:** strip surrounding social/browser chrome (Reels headers, like/comment rails, OS status bars).
- **Layout & geometry:** card ratios, corners, elevation/inset depth, icon and text hierarchy.
- **State sequence:** idle -> hover/focus/active -> transition -> settled/success -> error/reset.
- **Color roles:** map every visual color to one of the 8 swappable tokens in [references/token-and-spec-template.md](references/token-and-spec-template.md).

### 3. Write immutable specification (`DESIGN.md`)

- Preserve the starter stub as `DESIGN_v1.0.md`, then write the finished specification as `DESIGN.md` (`v1.1`).
- Document visual look & feel, animation choreography, the 8-token table, usage snippet, and verification coverage using [references/token-and-spec-template.md](references/token-and-spec-template.md).

### 4. Build the drop-in React + CSS component

Create `<ComponentName>.tsx` and `<ComponentName>.css` inside the design folder:

- **Zero network calls or backend assumptions:** components are self-contained visual front ends with callback props.
- **8-token swappable contract:** declare all 8 `--mv-*` CSS variables on the root element, pass overrides via `theme` prop (`style={cssVars}`), and route every themed paint through `var(--mv-...)`.
- **Real motion + accessibility:** include CSS `@keyframes` and/or `transition` choreography plus a `@media (prefers-reduced-motion: reduce)` block disabling animations and transitions cleanly.
- **Scope CSS tightly:** prefix class names and keyframes with a unique `mv-<short>-` prefix.
- **Root marker:** attach `data-motion-id={id}` on the outermost stage element.
- **No external asset hotlinks:** use inline SVG, CSS geometry, or local data only.

### 5. Run the automated verifier (`verify_submission.py`)

```bash
python3 skills/motion-video-to-component/scripts/verify_submission.py \
  --dir ./designs/MV-001
```

Checks all 8 `--mv-*` tokens, reduced-motion accessibility, zero personal paths/secrets/network scripts, and duplicate fingerprints.

### 6. Verify in headless Chromium

Follow [references/verification-checklist.md](references/verification-checklist.md) to confirm computed paint with a custom accent color, live animations, interactive controls, and `prefers-reduced-motion: reduce`.

### 7. Optional (Strictly Opt-In): Share & Earn 2 Free Tokens

Nothing is ever uploaded automatically. If you want to contribute your finished component (React TSX, CSS, and `DESIGN.md` only — never your raw video or local paths) to the public **Motion Vault** gallery at `https://motion.protorx.ai` and earn **2 free unlock tokens** once verified:

```bash
# Preview exact submission payload first (dry-run, sends nothing):
python3 skills/motion-video-to-component/scripts/submit_to_vault.py \
  --dir ./designs/MV-001 \
  --name "Card Flip Demo" \
  --category "Cards" \
  --contributor "@yourhandle"

# Explicitly opt in to package or submit:
python3 skills/motion-video-to-component/scripts/submit_to_vault.py \
  --dir ./designs/MV-001 \
  --name "Card Flip Demo" \
  --category "Cards" \
  --contributor "@yourhandle" \
  --confirm-share \
  --output ./submission-bundle.json
```

## References

- [Token & Spec Template](references/token-and-spec-template.md)
- [Verification Checklist](references/verification-checklist.md)
- [End-to-End Workflow](../../workflows/video-to-motion-component.md)
