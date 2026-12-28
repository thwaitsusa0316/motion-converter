# Workflow: Video to Motion Vault Component

A repeatable 7-stage pipeline so any AI CLI or teammate produces identical, high-quality, themeable UI components from recorded videos.

```text
[1. Intake & Frames] -> [2. Visual Breakdown] -> [3. Spec v1.1 + TSX/CSS]
        -> [4. Register & Wire] -> [5. Static & Strict TS]
        -> [6. Real-Browser Proof] -> [7. Catalog Sync & Ship]
```

## Stage 1 — Intake & Keyframe Extraction

- **Standalone / Collaborator CLI:**
  ```bash
  python3 skills/motion-video-to-component/scripts/extract_frames.py \
    --video <path-to-video.mp4> \
    --name "<Component Title>" \
    --category "<Category>" \
    --out-dir ./designs \
    --registry ./registry.json
  ```
- **Motion Vault Repo (optional automated intake):** `scripts/batch_ingest.py` / `scripts/sync_drive_videos.py` run the repo-integrated intake and queue items directly.

**Gate:** Target folder contains `source.<ext>`, `DESIGN.md` stub, and at least 1 valid frame (6 expected). Zero-frame clips fail and roll back cleanly.

## Stage 2 — Visual Breakdown

Open all extracted frames (`frames/frame_*.png`). Document:
- Which surrounding recording chrome to ignore (status bars, app headers, captions).
- Primary UI layout, shadows/borders, typography, and motion beats.
- Exact mapping of visual colors to the 8 `--mv-*` CSS variables.

**Gate:** Complete state list (idle, active/transition, settled/success, error/reset) mapped before writing code.

## Stage 3 — Immutable Spec + Component Authoring

Follow `skills/motion-video-to-component/SKILL.md` and `references/token-and-spec-template.md`:
1. Copy the starter `DESIGN.md` to `DESIGN_v1.0.md` (leave untouched forever).
2. Write the full `DESIGN.md` (`v1.1`).
3. Create `<ComponentName>.tsx` and `<ComponentName>.css`:
   - Full 8-token `--mv-*` contract in CSS, props, and `DESIGN.md`.
   - Unique `mv-<short>-` class/keyframe prefix and `data-motion-id={id}` root attribute.
   - Real `@keyframes` / `transition` choreography plus `@media (prefers-reduced-motion: reduce)`.
   - Zero network calls, external hotlinks, or secret/personal data.

**Gate:** All three files exist (`DESIGN_v1.0.md` preserved, `DESIGN.md` v1.1, `<ComponentName>.tsx`, `<ComponentName>.css`).

## Stage 4 — Register & Wire Preview

1. Update `registry.json`: mark `status: "READY"`, increment `version` (`v1.1`), populate `name`, `category`, `summary`, `animation_beats`, `component_tsx`, `component_css`, `default_theme`, and at least 3 `presets` (4 standard).
2. In the Motion Vault repository, add a `React.lazy(...)` entry in `designs/index.tsx`.

## Stage 5 — Static & Strict Typecheck Tests

Add `tests/test_mv_<id>_components.py` covering `references/verification-checklist.md` Layer 1 and run:

```bash
python3 -m pytest -q -p no:warnings tests/test_mv_<id>_components.py
```

**Gate:** Exit code `0` (all artifacts, 8 tokens, motion + reduced-motion, registry, and strict `tsc --noEmit`).

## Stage 6 — Real-Browser Verification (Playwright)

Add `tests/test_mv_<id>_browser.py` covering `references/verification-checklist.md` Layer 2 and run:

```bash
python3 -m pytest -q -p no:warnings tests/test_mv_<id>_browser.py
```

**Gate:** Exit code `0` (synthetic skin reaches rendered pixels, motion runs, interactions update state, buttons stay inside bounds, reduced-motion stills keyframes, zero console/page errors).

## Stage 7 — Catalog Sync, Build & Commit

1. Refresh static API snapshots (`site/public/api/motion-vault/designs.json` and `designs/MV-XXX/{doc,code}.json`) from `registry.json` and `designs/`.
2. Rebuild the standalone site (`cd site && ./node_modules/.bin/vite build`) and verify zero console/network errors.
3. Run the relevant regression checks, verify `git status` contains no videos/secrets/temp files, commit cleanly, and push to the configured remote.

---

### Quick Prompt for Another CLI AI Tool

Copy/paste this to any collaborator using their own CLI AI:

> Read `skills/motion-video-to-component/SKILL.md` and `workflows/video-to-motion-component.md`. Convert `<path-to-video.mp4>` into a reusable component following every gate in `references/verification-checklist.md`. Do not stop until static checks, strict TypeScript, and headless Chromium verification all exit with code 0.
