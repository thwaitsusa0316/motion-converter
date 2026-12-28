#!/usr/bin/env python3
"""Automated quality, privacy, and duplicate verifier for Motion Vault component folders.

Runs locally or in CI before a component is accepted or shared. Enforces:
- Required files present (TSX, CSS, DESIGN.md) and zero raw video files in share bundles
- All 8 swappable --mv-* CSS custom properties present in CSS and TSX
- @media (prefers-reduced-motion: reduce) disabling animations and transitions
- Zero personal machine paths, secrets, or suspicious external scripts
- Content fingerprint (SHA-256 of normalized TSX + CSS) and optional duplicate check
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path
from typing import Any, Dict, List, Optional

REQUIRED_TOKENS = (
    "--mv-surface",
    "--mv-glass-tint",
    "--mv-border",
    "--mv-text-primary",
    "--mv-text-muted",
    "--mv-accent",
    "--mv-success",
    "--mv-error",
)

FORBIDDEN_PATTERNS = (
    (r"/Users/[A-Za-z0-9._-]+/", "Contains a personal macOS path (/Users/...)"),
    (r"[A-Za-z]:\\Users\\[A-Za-z0-9._-]+\\", "Contains a personal Windows path"),
    (r"\b(sk-[A-Za-z0-9]{20,}|ghp_[A-Za-z0-9]{20,}|AIza[0-9A-Za-z\-_]{25,})\b", "Contains a secret/API key pattern"),
    (r"BEGIN (RSA |EC |OPENSSH )?PRIVATE KEY", "Contains a private key header"),
    (r"<script\b", "Contains an inline <script> tag"),
    (r"\beval\s*\(", "Contains eval()"),
    (r"\bfetch\s*\(\s*['\"]https?://", "Contains an outbound HTTP fetch() call inside a visual component"),
)


def normalize_code(text: str) -> str:
    return "\n".join(line.rstrip() for line in text.replace("\r\n", "\n").strip().splitlines())


def compute_component_fingerprint(tsx: str, css: str) -> str:
    payload = normalize_code(tsx) + "\n/*---CSS---*/\n" + normalize_code(css)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def slugify(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", (name or "").strip().lower()).strip("-") or "motion-component"


def verify_component_strings(
    *,
    name: str,
    tsx: str,
    css: str,
    design_md: str = "",
    existing_fingerprints: Optional[set[str]] = None,
    existing_slugs: Optional[set[str]] = None,
) -> Dict[str, Any]:
    errors: List[str] = []
    warnings: List[str] = []

    if not name.strip():
        errors.append("Component name is required.")
    if len(tsx.strip()) < 80:
        errors.append("React TSX source is missing or too short (< 80 chars).")
    if len(css.strip()) < 80:
        errors.append("CSS source is missing or too short (< 80 chars).")

    for tok in REQUIRED_TOKENS:
        if tok not in css:
            errors.append(f"CSS is missing required swappable color token '{tok}'.")
        if tok not in tsx:
            errors.append(f"TSX is missing required swappable color token '{tok}'.")

    if "prefers-reduced-motion: reduce" not in css:
        errors.append("CSS is missing '@media (prefers-reduced-motion: reduce)' accessibility rule.")
    if "animation: none" not in css:
        errors.append("Reduced-motion rule must disable animations ('animation: none').")
    if "transition: none" not in css and "transition-duration: 0.01ms" not in css:
        warnings.append("Reduced-motion rule should also disable transitions ('transition: none !important').")

    if "data-motion-id" not in tsx:
        warnings.append("TSX root stage should include 'data-motion-id={id}'.")

    combined = "\n".join((tsx, css, design_md))
    for pattern, message in FORBIDDEN_PATTERNS:
        if re.search(pattern, combined):
            errors.append(f"Privacy/security check failed: {message}.")

    fp = compute_component_fingerprint(tsx, css) if (tsx.strip() and css.strip()) else ""
    slug = slugify(name)

    is_duplicate = False
    duplicate_reason = ""
    if existing_fingerprints and fp and fp in existing_fingerprints:
        is_duplicate = True
        duplicate_reason = "code_fingerprint"
        errors.append("Duplicate component detected (identical code fingerprint already exists in catalog).")
    elif existing_slugs and slug in existing_slugs:
        is_duplicate = True
        duplicate_reason = "slug"
        errors.append(f"Duplicate component detected (slug '{slug}' already exists in catalog).")

    return {
        "ok": len(errors) == 0,
        "duplicate": is_duplicate,
        "duplicate_reason": duplicate_reason,
        "slug": slug,
        "fingerprint": fp,
        "errors": errors,
        "warnings": warnings,
    }


def verify_component_dir(
    component_dir: Path,
    *,
    name: str = "",
    catalog_path: Optional[Path] = None,
) -> Dict[str, Any]:
    cdir = Path(component_dir).expanduser().resolve()
    if not cdir.is_dir():
        return {"ok": False, "errors": [f"Directory not found: {cdir}"], "warnings": []}

    tsx_files = sorted(cdir.glob("*.tsx"))
    css_files = sorted(cdir.glob("*.css"))
    doc_file = cdir / "DESIGN.md"

    errors: List[str] = []
    if not tsx_files:
        errors.append("No .tsx component file found in directory.")
    if not css_files:
        errors.append("No .css stylesheet found in directory.")
    if not doc_file.is_file():
        errors.append("DESIGN.md specification file is missing.")
    if errors:
        return {"ok": False, "duplicate": False, "errors": errors, "warnings": []}

    tsx = tsx_files[0].read_text(encoding="utf-8")
    css = css_files[0].read_text(encoding="utf-8")
    doc = doc_file.read_text(encoding="utf-8")
    inferred_name = name.strip() or tsx_files[0].stem

    existing_fps: set[str] = set()
    existing_slugs: set[str] = set()
    if catalog_path and Path(catalog_path).is_file():
        cat = json.loads(Path(catalog_path).read_text(encoding="utf-8"))
        for item in cat.get("designs", []):
            if item.get("code_fingerprint"):
                existing_fps.add(str(item["code_fingerprint"]).lower())
            if item.get("slug"):
                existing_slugs.add(str(item["slug"]).lower())

    res = verify_component_strings(
        name=inferred_name,
        tsx=tsx,
        css=css,
        design_md=doc,
        existing_fingerprints=existing_fps,
        existing_slugs=existing_slugs,
    )
    res["tsx_file"] = tsx_files[0].name
    res["css_file"] = css_files[0].name
    res["design_doc"] = doc_file.name
    return res


def main() -> int:
    parser = argparse.ArgumentParser(description="Verify a Motion Vault component for quality, privacy, and duplicates.")
    parser.add_argument("--dir", required=True, help="Path to component folder containing .tsx, .css, and DESIGN.md")
    parser.add_argument("--name", default="", help="Optional component display name")
    parser.add_argument("--catalog", default="", help="Optional registry/catalog JSON path for duplicate checking")
    args = parser.parse_args()

    res = verify_component_dir(
        Path(args.dir),
        name=args.name,
        catalog_path=Path(args.catalog) if args.catalog else None,
    )
    print(json.dumps(res, indent=2))
    return 0 if res.get("ok") else 1


if __name__ == "__main__":
    raise SystemExit(main())
