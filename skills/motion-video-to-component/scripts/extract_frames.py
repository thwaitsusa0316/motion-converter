#!/usr/bin/env python3
"""Portable video-to-keyframe extractor for the motion-video-to-component skill.

No personal paths, cloud drives, or ticket-system dependencies. Requires ffmpeg + ffprobe
on PATH. Checks for existing duplicates (by SHA-256 content hash, original filename, or
normalized slug) before minting an MV-XXX folder, extracts evenly spaced PNG keyframes,
writes a starter DESIGN.md, and optionally updates a registry.json file.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import subprocess
import time
from pathlib import Path
from typing import Any, Dict, Optional, Tuple

try:
    import fcntl
except ImportError:  # Windows fallback (no fcntl)
    fcntl = None  # type: ignore[assignment]

_GENERIC_SLUGS = {"design", "uploaded-motion", "motion-video", "untitled"}
_MV_ID_RE = re.compile(r"^MV-(\d+)$")


def _slugify(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", name.strip().lower()).strip("-") or "design"


def _compute_file_sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _normalize_video_filename(filename: str) -> str:
    raw = (filename or "").strip()
    if not raw or raw.startswith("spec:"):
        return ""
    base = Path(raw).name.strip().lower()
    if not base or Path(base).stem == "source":
        return ""
    return base


def _is_meaningful_slug(slug: str) -> bool:
    s = (slug or "").strip().lower()
    return bool(s) and s not in _GENERIC_SLUGS and not re.fullmatch(r"motion-video-\d+", s)


def _load_registry(reg_path: Path) -> Dict[str, Any]:
    if not reg_path.is_file():
        return {"schema_version": "1.0", "next_id_number": 1, "designs": []}
    return json.loads(reg_path.read_text(encoding="utf-8"))


def _save_registry(reg_path: Path, reg: Dict[str, Any]) -> None:
    reg_path.parent.mkdir(parents=True, exist_ok=True)
    tmp = reg_path.with_suffix(".tmp")
    tmp.write_text(json.dumps(reg, indent=2) + "\n", encoding="utf-8")
    tmp.replace(reg_path)


def _find_duplicate_in_registry(
    reg: Dict[str, Any],
    out_dir: Path,
    reg_path: Optional[Path],
    *,
    sha256: str,
    filename: str,
    slug: str,
) -> Tuple[Optional[Dict[str, Any]], str, bool]:
    designs = reg.get("designs", [])
    dirty = False
    base_root = reg_path.parent.resolve() if reg_path else out_dir.parent.resolve()

    if sha256:
        for d in designs:
            existing_hash = str(d.get("source_video_sha256") or "").strip().lower()
            if not existing_hash:
                src_rel = str(d.get("source_video") or "").strip()
                candidates = []
                if src_rel and not src_rel.startswith("spec:"):
                    candidates.append((base_root / src_rel).resolve())
                did = str(d.get("id") or "").strip()
                if did:
                    candidates.extend(sorted((out_dir / did).glob("source.*")))
                for cand in candidates:
                    if cand.is_file():
                        try:
                            existing_hash = _compute_file_sha256(cand)
                            d["source_video_sha256"] = existing_hash
                            dirty = True
                            break
                        except OSError:
                            continue
            if existing_hash and existing_hash == sha256:
                return d, "sha256", dirty

    norm_name = _normalize_video_filename(filename)
    if norm_name:
        for d in designs:
            names = {
                _normalize_video_filename(str(d.get("source_original_filename") or "")),
                _normalize_video_filename(str(d.get("original_filename") or "")),
                _normalize_video_filename(str(d.get("source_video") or "")),
            }
            names.discard("")
            if norm_name in names:
                return d, "filename", dirty

    if _is_meaningful_slug(slug):
        for d in designs:
            existing_slug = str(d.get("slug") or _slugify(str(d.get("name") or ""))).strip().lower()
            if existing_slug and existing_slug == slug:
                return d, "slug", dirty

    return None, "", dirty


def _find_duplicate_on_disk(out_dir: Path, sha256: str) -> Optional[str]:
    if not sha256 or not out_dir.is_dir():
        return None
    for child in sorted(out_dir.iterdir()):
        if not child.is_dir() or not _MV_ID_RE.match(child.name):
            continue
        for src_file in sorted(child.glob("source.*")):
            if src_file.is_file():
                try:
                    if _compute_file_sha256(src_file) == sha256:
                        return child.name
                except OSError:
                    continue
    return None


def _max_existing_mv_num(out_dir: Path, reg: Optional[Dict[str, Any]]) -> int:
    highest = 0
    if reg is not None:
        for d in reg.get("designs", []):
            m = _MV_ID_RE.match(str(d.get("id") or "").strip())
            if m:
                highest = max(highest, int(m.group(1)))
    if out_dir.is_dir():
        for p in out_dir.iterdir():
            if p.is_dir():
                m = _MV_ID_RE.match(p.name)
                if m:
                    highest = max(highest, int(m.group(1)))
    return highest


def _next_design_id(
    out_dir: Path, reg: Optional[Dict[str, Any]], explicit_id: str
) -> str:
    if explicit_id:
        design_id = explicit_id.strip().upper()
        if not re.fullmatch(r"MV-\d{3,}", design_id):
            raise ValueError(f"Invalid --id '{explicit_id}'. Expected format like MV-033.")
        return design_id

    max_existing = _max_existing_mv_num(out_dir, reg)
    if reg is not None:
        declared = int(reg.get("next_id_number") or 1)
        num = max(declared, max_existing + 1)
        reg["next_id_number"] = num + 1
        return f"MV-{num:03d}"

    return f"MV-{max_existing + 1:03d}"


def _probe_duration(video_path: Path) -> float:
    out = subprocess.check_output(
        [
            "ffprobe",
            "-v",
            "error",
            "-show_entries",
            "format=duration",
            "-of",
            "default=noprint_wrappers=1:nokey=1",
            str(video_path),
        ],
        text=True,
        timeout=30,
    ).strip()
    return max(0.5, float(out))


def _grab_frame(video_path: Path, timestamp_s: float, out_png: Path, width: int) -> bool:
    subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-ss",
            f"{timestamp_s:.2f}",
            "-i",
            str(video_path),
            "-frames:v",
            "1",
            "-vf",
            f"scale={width}:-1",
            str(out_png),
        ],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        check=False,
        timeout=60,
    )
    return out_png.is_file() and out_png.stat().st_size > 0


def _fractions(count: int) -> list[float]:
    if count <= 1:
        return [0.5]
    return [0.05 + (0.89 * i / (count - 1)) for i in range(count)]


def extract_video(
    *,
    video_path: Path,
    name: str,
    out_dir: Path,
    category: str = "UI Component",
    notes: str = "",
    frames: int = 6,
    width: int = 720,
    registry_path: Optional[Path] = None,
    explicit_id: str = "",
    skip_duplicates: bool = True,
) -> Dict[str, Any]:
    if shutil.which("ffmpeg") is None or shutil.which("ffprobe") is None:
        raise RuntimeError("ffmpeg and ffprobe must be installed and on PATH.")
    src = video_path.expanduser().resolve()
    if not src.is_file():
        raise FileNotFoundError(f"Video file not found: {src}")
    if frames < 1 or frames > 24:
        raise ValueError("--frames must be between 1 and 24.")

    out_dir = out_dir.expanduser().resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    reg_path = registry_path.expanduser().resolve() if registry_path else None
    sha256 = _compute_file_sha256(src)
    orig_filename = src.name
    slug = _slugify(name)

    lock_fh = None
    try:
        if reg_path and fcntl is not None:
            reg_path.parent.mkdir(parents=True, exist_ok=True)
            lock_fh = open(reg_path.parent / ".registry.lock", "w", encoding="utf-8")
            fcntl.flock(lock_fh.fileno(), fcntl.LOCK_EX)

        reg = _load_registry(reg_path) if reg_path else None

        if skip_duplicates:
            if reg is not None:
                dup, reason, dirty = _find_duplicate_in_registry(
                    reg, out_dir, reg_path, sha256=sha256, filename=orig_filename, slug=slug
                )
                if dirty and reg_path is not None:
                    _save_registry(reg_path, reg)
                if dup is not None:
                    return {
                        "ok": True,
                        "duplicate": True,
                        "skipped": True,
                        "existing_design_id": dup["id"],
                        "match_reason": reason,
                        "design_dir": str(out_dir / dup["id"]),
                        "entry": dup,
                        "message": f"Duplicate video skipped — already exists as {dup['id']}",
                    }
            else:
                dup_id = _find_duplicate_on_disk(out_dir, sha256)
                if dup_id is not None:
                    return {
                        "ok": True,
                        "duplicate": True,
                        "skipped": True,
                        "existing_design_id": dup_id,
                        "match_reason": "sha256",
                        "design_dir": str(out_dir / dup_id),
                        "entry": {"id": dup_id},
                        "message": f"Duplicate video skipped — already exists as {dup_id}",
                    }

        design_id = _next_design_id(out_dir, reg, explicit_id)
        design_dir = out_dir / design_id
        frames_dir = design_dir / "frames"
        if design_dir.exists() and any(design_dir.iterdir()):
            raise FileExistsError(f"Target design folder already exists and is not empty: {design_dir}")
        frames_dir.mkdir(parents=True, exist_ok=True)

        dest_video = design_dir / f"source{src.suffix.lower() or '.mp4'}"
        shutil.copy2(src, dest_video)

        dur = 4.0
        try:
            dur = _probe_duration(dest_video)
        except Exception:
            pass

        for idx, frac in enumerate(_fractions(frames), 1):
            t = max(0.0, min(dur * frac, dur - 0.15))
            out_png = frames_dir / f"frame_{idx}.png"
            if not _grab_frame(dest_video, t, out_png, width) and t > 0:
                _grab_frame(dest_video, max(0.0, t - min(0.5, dur * 0.1)), out_png, width)

        frame_count = sum(1 for f in frames_dir.glob("frame_*.png") if f.stat().st_size > 0)
        if frame_count == 0:
            shutil.rmtree(design_dir, ignore_errors=True)
            raise RuntimeError(
                f"Could not extract any keyframes from {src.name}; check that it is a readable video."
            )

        now_ts = time.strftime("%Y-%m-%d %H:%M:%S %Z")
        doc_path = design_dir / "DESIGN.md"
        doc_path.write_text(
            f"# {design_id} · {name.strip()} — Design & Integration Specification (`v1.0`)\n\n"
            f"- **Unique ID:** `{design_id}`\n"
            f"- **Category:** {category.strip() or 'UI Component'}\n"
            f"- **Status:** Queued for component extraction\n"
            f"- **Source Recording:** `{design_id}/{dest_video.name}` ({dur:.1f}s)\n"
            f"- **Created:** {now_ts}\n\n"
            f"## Notes\n{notes.strip() or 'Extract look, feel, animation choreography, and 8 swappable --mv-* CSS tokens.'}\n\n"
            f"## Extracted Keyframes\n{frame_count} of {frames} keyframes saved in `frames/`.\n",
            encoding="utf-8",
        )

        entry: Dict[str, Any] = {
            "id": design_id,
            "slug": slug,
            "name": name.strip(),
            "category": category.strip() or "UI Component",
            "version": "v1.0",
            "status": "QUEUED",
            "keyframes_extracted": frame_count,
            "created_mt": now_ts,
            "source_video": f"designs/{design_id}/{dest_video.name}",
            "source_video_sha256": sha256,
            "design_doc": f"designs/{design_id}/DESIGN.md",
            "component_tsx": "",
            "component_css": "",
            "summary": notes.strip() or f"Queued video extraction for {name.strip()} ({dur:.1f}s recording).",
            "animation_beats": ["Keyframes extracted — awaiting component generation"],
            "default_theme": {
                "surface": "#111827",
                "glassTint": "#1f2937",
                "border": "#ffffff2e",
                "textPrimary": "#ffffff",
                "textMuted": "#cbd5e1",
                "accent": "#38bdf8",
                "success": "#22c55e",
                "error": "#ef4444",
            },
            "presets": [],
        }
        if _normalize_video_filename(orig_filename):
            entry["source_original_filename"] = orig_filename

        if reg is not None and reg_path is not None:
            reg.setdefault("designs", []).append(entry)
            _save_registry(reg_path, reg)

        return {"ok": True, "duplicate": False, "skipped": False, "design_dir": str(design_dir), "entry": entry}
    finally:
        if lock_fh is not None:
            try:
                if fcntl is not None:
                    fcntl.flock(lock_fh.fileno(), fcntl.LOCK_UN)
            finally:
                lock_fh.close()


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Extract evenly spaced keyframes and a starter DESIGN.md from a UI motion video."
    )
    parser.add_argument("--video", required=True, help="Path to the input video file (.mp4, .mov, .webm, etc.)")
    parser.add_argument("--name", required=True, help="Human-readable component title")
    parser.add_argument("--category", default="UI Component", help="Component category label")
    parser.add_argument("--notes", default="", help="Optional notes about focus states or interactions")
    parser.add_argument("--out-dir", default="./designs", help="Directory where MV-XXX folders are created")
    parser.add_argument("--registry", default="", help="Optional path to registry.json to update")
    parser.add_argument("--id", default="", dest="explicit_id", help="Optional explicit ID (e.g. MV-033)")
    parser.add_argument("--frames", type=int, default=6, help="Number of keyframes to extract (default: 6)")
    parser.add_argument("--width", type=int, default=720, help="Frame width in pixels (default: 720)")
    parser.add_argument("--allow-duplicate", action="store_true", help="Create a new entry even if a duplicate exists")
    args = parser.parse_args()

    result = extract_video(
        video_path=Path(args.video),
        name=args.name,
        out_dir=Path(args.out_dir),
        category=args.category,
        notes=args.notes,
        frames=args.frames,
        width=args.width,
        registry_path=Path(args.registry) if args.registry else None,
        explicit_id=args.explicit_id,
        skip_duplicates=not args.allow_duplicate,
    )
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
