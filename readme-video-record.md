# How to Record a Motion Video & Feed It Into Motion Converter

This guide walks you through recording a crisp UI animation clip on any device and feeding it into `motion-converter` so your AI coding CLI can turn it into a reusable, color-customizable React + CSS component.

---

## 1. What Makes a Great Recording

Before you hit Record, keep these five rules in mind — cleaner input produces dramatically better animations:

1. **Keep it short (3–15 seconds):** Capture one complete interaction cycle (for example: idle → hover or click → transition → success/error state → reset).
2. **Crop tightly around the component:** Record just the UI element plus a small margin around it rather than your entire monitor. Tighter framing gives the frame extractor much sharper detail on borders, shadows, and text.
3. **Use a steady background:** Avoid scrolling the page or moving the window while recording. Zooming the browser to `125%–150%` helps thin strokes and small micro-interactions stay crystal clear.
4. **Supported formats:** `.mp4`, `.mov`, `.webm`, and `.mkv` (anything `ffmpeg` can read works out of the box).
5. **Privacy check first:** Turn on Do Not Disturb, hide browser bookmarks, and never record real emails, API keys, passwords, or customer data. Use dummy text (like `alex@example.com` or `2468`) if recording forms or login flows.

---

## 2. How to Record on Your Device

### macOS (Built-in Screen Recorder)
1. Press **`Shift + Command + 5`**.
2. Click **Record Selected Portion** (the dashed rectangle with a small circle).
3. Drag the frame tightly around the UI component you want to capture.
4. Click **Record**, trigger the animation once or twice cleanly, then click the **Stop** button in the top menu bar.
5. macOS saves a `.mov` file (usually to your Desktop). You can feed that `.mov` straight into the converter — no manual conversion needed.

### Windows 11 (Built-in Snipping Tool)
1. Press **`Win + Shift + R`** to open Snipping Tool in video mode.
2. Drag a tight box around the UI component.
3. Click **Start**, trigger the animation, and click **Stop**.
4. Click **Save** to export an `.mp4` file.

### iPhone / iPad
1. Open **Control Center** (swipe down from top-right) and tap **Screen Recording** (the bullseye icon).
2. Switch to the app or web animation and trigger the motion cleanly.
3. Tap the red timer pill at the top and choose **Stop**.
4. Optional: Open the clip in **Photos → Edit** to trim the start/end and crop tightly around the component, then AirDrop or transfer the `.mov`/`.mp4` to your computer.

### Android
1. Swipe down from the top to open **Quick Settings** and tap **Screen Record**.
2. Record the UI interaction and tap **Stop** in the notification bar.
3. Trim any extra seconds at the beginning or end, then copy the `.mp4` to your computer.

### Optional: Trim Extra Dead Time With `ffmpeg`
If your clip has a few idle seconds at the start or end, trim it cleanly in one command:
```bash
ffmpeg -ss 00:00:02 -to 00:00:10 -i raw-clip.mov -c copy trimmed-clip.mp4
```

---

## 3. How to Feed the Video Into Motion Converter

### Step 1: Drop the clip into a local folder
Put your recording in a local folder such as `./inbox/card-flip.mp4` (keep raw recordings out of Git).

### Step 2: Extract keyframes (automatically skips duplicates)
Run the frame extractor script from the repository root:
```bash
python3 skills/motion-video-to-component/scripts/extract_frames.py \
  --video ./inbox/card-flip.mp4 \
  --name "Card Flip Reveal" \
  --category "Cards / Transitions" \
  --frames 14 \
  --out-dir ./designs \
  --registry ./registry.json
```

**What this does automatically:**
- Checks the video's SHA-256 fingerprint and normalized title against `registry.json` so duplicate clips are skipped cleanly instead of creating duplicate designs.
- Extracts evenly spaced PNG keyframes (default `14`; bump to `--frames 20` for very fast micro-animations) plus video duration, dimensions, and FPS metadata.
- Creates a structured folder (`./designs/MV-001/`) with `frames/`, `spec.json`, and a starter `DESIGN.md`.

### Step 3: Hand the extracted frames to your AI coding CLI
Open your preferred AI coding CLI (**Claude Code**, **Codex CLI**, **Cursor**, **Antigravity**, **GitHub Copilot CLI**, or any agent that supports `SKILL.md`) inside this repository and paste a prompt like one of the examples below.

**Option A — If you already ran `extract_frames.py`:**
> Follow `skills/motion-video-to-component/SKILL.md` and `workflows/video-to-motion-component.md` to inspect the extracted frames in `./designs/MV-001/frames/` and build a zero-dependency React TSX + CSS component with all 8 `--mv-*` color tokens, `@media (prefers-reduced-motion: reduce)` support, and a completed `DESIGN.md`. Then run `verify_submission.py` on `./designs/MV-001`.

**Option B — One-shot prompt (let the AI CLI extract frames AND build):**
> Use `skills/motion-video-to-component/SKILL.md` to convert `./inbox/card-flip.mp4` (name: "Card Flip Reveal", category: "Cards / Transitions") into a reusable React + CSS component under `./designs`, then verify it with `skills/motion-video-to-component/scripts/verify_submission.py`.

### Step 4: Run the automated quality, privacy & duplicate check
```bash
python3 skills/motion-video-to-component/scripts/verify_submission.py \
  --dir ./designs/MV-001 \
  --catalog ./registry.json
```
This verifies:
- All 8 swappable `--mv-*` color custom properties are declared in real CSS and wired in real TSX (comment-only stubs are rejected).
- An active `@media (prefers-reduced-motion: reduce)` block disables animations cleanly.
- Zero personal file paths, secrets, inline `<script>` tags, or outbound network calls appear in code or metadata.
- No duplicate component fingerprint already exists in the catalog.

### Step 5: Optional (Strictly Opt-In) — Share & Earn Free Tokens
Nothing is ever uploaded automatically, and **raw videos or extracted frame images are never included**. If you choose to share your finished MIT-licensed component to the Motion Vault gallery (**https://motion.protorx.ai**) to earn **+2 free unlock tokens** once verified:

```bash
# Preview what will be included (dry run — sends nothing):
python3 skills/motion-video-to-component/scripts/submit_to_vault.py \
  --dir ./designs/MV-001 \
  --name "Card Flip Reveal" \
  --category "Cards / Transitions" \
  --contributor "@yourhandle"

# Explicitly opt in to package a clean MIT submission bundle:
python3 skills/motion-video-to-component/scripts/submit_to_vault.py \
  --dir ./designs/MV-001 \
  --name "Card Flip Reveal" \
  --category "Cards / Transitions" \
  --contributor "@yourhandle" \
  --confirm-share \
  --output ./submission.json
```

---

## 4. Quick Troubleshooting

| Issue | Fix |
| --- | --- |
| `ffmpeg` or `ffprobe` not found | Install via Homebrew (`brew install ffmpeg`), winget (`winget install Gyan.FFmpeg`), or apt (`sudo apt install ffmpeg`). |
| Fast animation beats were missed between frames | Re-run `extract_frames.py` with `--frames 20` or `--frames 24` on a tightly trimmed clip. |
| Extractor says `"duplicate": true` and skips | That exact video (or normalized name) is already indexed in `registry.json` — check `existing_design_id` in the output instead of re-creating it. |
| Verifier rejects a privacy check | Remove any local file paths, secrets, or inline scripts from your TSX, CSS, `DESIGN.md`, or metadata fields and re-run `verify_submission.py`. |

---

Back to [README.md](README.md).
