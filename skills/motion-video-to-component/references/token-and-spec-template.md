# Token Contract, Spec Template & Registry Schema

## 1. Mandatory 8-Token `--mv-*` Contract

Every component exposes these exact eight CSS custom properties on its root element (`data-motion-id={id}`), allows overriding any of them via a `theme` prop, and documents all eight in `DESIGN.md`.

| CSS Variable | Prop Key | Role |
|---|---|---|
| `--mv-surface` | `surface` | Main stage / card background base |
| `--mv-glass-tint` | `glassTint` | Elevated card, frosted glass, highlight, or dark-mode ink |
| `--mv-border` | `border` | Hairline borders and dividers |
| `--mv-text-primary` | `textPrimary` | Primary headings, labels, values, active ink |
| `--mv-text-muted` | `textMuted` | Secondary labels, subtitles, idle icons/tabs |
| `--mv-accent` | `accent` | Primary action, active indicator, focus ring, highlight sweep |
| `--mv-success` | `success` | Completed/verified state, check marks, positive badges |
| `--mv-error` | `error` | Validation errors, shake outlines, destructive states |

### Color-derivation rules

- Derive tints, glows, and hover shades with `color-mix(in srgb, var(--mv-accent) 20%, transparent)` instead of hardcoding extra brand colors.
- Ensure `--mv-surface`, `--mv-accent`, and `--mv-text-primary` are visibly consumed via `var(...)` in CSS rules that paint pixels.
- If a component supports both light and dark schemes, derive dark tones from the same 8 tokens so every custom skin automatically receives a harmonious dark mode.

## 2. React Prop Pattern (Minimal Example)

```tsx
export interface MyMotionTheme {
  surface?: string;
  glassTint?: string;
  border?: string;
  textPrimary?: string;
  textMuted?: string;
  accent?: string;
  success?: string;
  error?: string;
}

export interface MyMotionProps {
  id?: string;
  theme?: MyMotionTheme;
}

const cssVars = {
  '--mv-surface': theme.surface ?? '#111827',
  '--mv-glass-tint': theme.glassTint ?? '#1f2937',
  '--mv-border': theme.border ?? '#ffffff2e',
  '--mv-text-primary': theme.textPrimary ?? '#f8fafc',
  '--mv-text-muted': theme.textMuted ?? '#cbd5e1',
  '--mv-accent': theme.accent ?? '#38bdf8',
  '--mv-success': theme.success ?? '#22c55e',
  '--mv-error': theme.error ?? '#ef4444',
} as React.CSSProperties;
```

## 3. `DESIGN.md` Template (`v1.1`)

Keep the auto-extracted starter file as `DESIGN_v1.0.md` before writing `DESIGN.md`.

```markdown
# MV-XXX · <Human Title> — Design & Integration Specification (`v1.1`)

- **Unique ID:** `MV-XXX`
- **Category:** <Category / Subcategory>
- **Source Recording:** `designs/MV-XXX/source.mp4` (<duration>s) — 6 keyframes in `designs/MV-XXX/frames/`
- **Drop-In Component:** `designs/MV-XXX/<ComponentName>.tsx` + `designs/MV-XXX/<ComponentName>.css`
- **Supersedes:** `DESIGN_v1.0.md` (auto-import stub, kept unchanged)

**Source note:** Note any surrounding app/social chrome intentionally omitted.

## 1. Visual Look & Feel
Describe layout, geometry, depth, typography, and visual elements.

## 2. Animation Choreography
Numbered list of states, transitions, durations, easing curves, triggers, and reset behavior.
State explicitly that `prefers-reduced-motion: reduce` disables keyframes and transitions.

## 3. Tokenized Color System
Table listing all 8 `--mv-*` CSS variables, prop keys, roles, and default values.

## 4. Plug-and-Play Usage
Minimal TSX import and usage snippet including a `theme={{ accent: ... }}` override example.

## 5. Verification
List static/typecheck test file and real-browser test file plus interactive flows covered.
```

## 4. `registry.json` Entry Schema

```json
{
  "id": "MV-XXX",
  "slug": "kebab-case-slug",
  "name": "Human Readable Title",
  "category": "Category / Subcategory",
  "version": "v1.1",
  "status": "READY",
  "keyframes_extracted": 6,
  "created_mt": "YYYY-MM-DD HH:MM:SS MST",
  "source_video": "designs/MV-XXX/source.mp4",
  "design_doc": "designs/MV-XXX/DESIGN.md",
  "component_tsx": "designs/MV-XXX/<ComponentName>.tsx",
  "component_css": "designs/MV-XXX/<ComponentName>.css",
  "summary": "One-sentence plain-English summary of what the component does.",
  "animation_beats": [
    "Key animation beat 1",
    "Key animation beat 2",
    "Key animation beat 3"
  ],
  "default_theme": {
    "surface": "#e6e9ef",
    "glassTint": "#ffffff",
    "border": "#1b1f2a14",
    "textPrimary": "#161a24",
    "textMuted": "#7b8191",
    "accent": "#0f8a5f",
    "success": "#22c39a",
    "error": "#e5484d"
  },
  "presets": [
    {
      "name": "Midnight Sapphire",
      "theme": {
        "surface": "#0b1220",
        "glassTint": "#16243d",
        "border": "#93c5fd38",
        "textPrimary": "#f8fafc",
        "textMuted": "#cbd5e1",
        "accent": "#38bdf8",
        "success": "#34d399",
        "error": "#fb7185"
      }
    },
    {
      "name": "Clean Light",
      "theme": {
        "surface": "#eef2f6",
        "glassTint": "#ffffff",
        "border": "#0f172a20",
        "textPrimary": "#0f172a",
        "textMuted": "#475569",
        "accent": "#1B7AC8",
        "success": "#1E9E6A",
        "error": "#dc2626"
      }
    },
    {
      "name": "Warm Glass",
      "theme": {
        "surface": "#1c1714",
        "glassTint": "#3b2f28",
        "border": "#ffffff33",
        "textPrimary": "#ffffff",
        "textMuted": "#d6cdc7",
        "accent": "#f97316",
        "success": "#22c55e",
        "error": "#ef4444"
      }
    },
    {
      "name": "Emerald Dark",
      "theme": {
        "surface": "#091815",
        "glassTint": "#123029",
        "border": "#6ee7b738",
        "textPrimary": "#ecfdf5",
        "textMuted": "#a7f3d0",
        "accent": "#10b981",
        "success": "#22c55e",
        "error": "#f87171"
      }
    }
  ]
}
```
