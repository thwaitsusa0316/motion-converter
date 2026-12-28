# Motion Converter (`motion-video-to-component`)

Turn any UI screen recording or motion clip into a reusable, zero-dependency React + CSS component with an 8-token swappable color system, `prefers-reduced-motion` accessibility, duplicate-skip extraction, and automated quality/privacy checks.

Works with any AI coding CLI (Claude Code, Codex, Cursor, Antigravity, Copilot CLI, etc.) — 100% local, zero API keys required.

## Quick Start

> **New to recording UI clips?** Read the full step-by-step recording and AI-CLI intake guide first: **[readme-video-record.md](readme-video-record.md)** (macOS, Windows, iPhone, Android, framing tips, copy-paste prompts, and troubleshooting).

### 1. Prerequisites
- Python 3.9+
- `ffmpeg` and `ffprobe` on `PATH`

### 2. Extract evenly spaced frames (automatically skips duplicates)
```bash
python3 skills/motion-video-to-component/scripts/extract_frames.py \
  --video /path/to/recording.mp4 \
  --name "Card Flip Demo" \
  --category "Cards / Transitions" \
  --out-dir ./designs \
  --registry ./registry.json
```

### 3. Let your AI CLI build the component
Point your AI assistant at:
- Skill instructions: `skills/motion-video-to-component/SKILL.md`
- Step-by-step workflow: `workflows/video-to-motion-component.md`

### 4. Verify quality, privacy & duplicates
```bash
python3 skills/motion-video-to-component/scripts/verify_submission.py \
  --dir ./examples/pulse-cta-button
```

### 5. Optional (Strictly Opt-In): Share to Motion Vault & Earn Free Tokens
Nothing is ever uploaded without your explicit confirmation (`--confirm-share`), and raw videos or local file paths are **never** included.

If you want to contribute a finished, verified MIT-licensed component to the public Motion Vault gallery at **https://motion.protorx.ai** and earn **2 free unlock tokens** once verified:
```bash
# Dry-run preview (sends nothing):
python3 skills/motion-video-to-component/scripts/submit_to_vault.py \
  --dir ./designs/MV-001 \
  --name "Card Flip Demo" \
  --category "Cards" \
  --contributor "@yourhandle"

# Explicitly opt in to export a clean submission bundle:
python3 skills/motion-video-to-component/scripts/submit_to_vault.py \
  --dir ./designs/MV-001 \
  --name "Card Flip Demo" \
  --category "Cards" \
  --contributor "@yourhandle" \
  --confirm-share \
  --output ./submission.json
```

## Repository Structure
- `readme-video-record.md` — Step-by-step guide to recording clean UI motion clips on Mac, Windows, iPhone, and Android and feeding them into your AI coding CLI
- `skills/motion-video-to-component/` — Portable AI skill (`SKILL.md`), checklists, frame extractor, quality/duplicate verifier, and opt-in contributor submission packager
- `workflows/video-to-motion-component.md` — Repeatable step-by-step pipeline playbook
- `examples/pulse-cta-button/` — Minimal synthetic starter example demonstrating the 8-token contract
- `tests/` — Automated privacy, duplicate-skip, verifier, and opt-in safety tests

## License
MIT — see [LICENSE](LICENSE).
