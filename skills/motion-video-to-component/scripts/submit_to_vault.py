#!/usr/bin/env python3
"""Explicitly OPT-IN contributor submission tool for Motion Vault (https://motion.protorx.ai).

Privacy guarantee:
- NEVER transmits anything without the user explicitly passing --confirm-share.
- NEVER includes raw video files (.mp4/.mov/.webm), extracted frames, or local machine paths.
- Always runs verify_submission.py first to block secrets, personal paths, or missing tokens.
- Verified, non-duplicate contributions earn free unlock tokens on https://motion.protorx.ai.
"""
from __future__ import annotations

import argparse
import json
import sys
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any, Dict

SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import verify_submission  # noqa: E402

DEFAULT_SUBMISSION_ENDPOINT = "https://motion.protorx.ai/api/vault/submissions"


def build_submission_payload(
    *,
    component_dir: Path,
    name: str,
    category: str = "UI Component",
    summary: str = "",
    contributor: str = "",
) -> Dict[str, Any]:
    cdir = Path(component_dir).expanduser().resolve()
    check = verify_submission.verify_component_dir(cdir, name=name)
    if not check.get("ok"):
        raise ValueError("Verification failed: " + "; ".join(check.get("errors", [])))

    tsx_path = cdir / check["tsx_file"]
    css_path = cdir / check["css_file"]
    doc_path = cdir / check["design_doc"]

    return {
        "schema_version": "1.0",
        "opt_in_license": "MIT",
        "name": name.strip() or tsx_path.stem,
        "slug": check["slug"],
        "category": category.strip() or "UI Component",
        "summary": summary.strip() or f"Community-contributed animated React + CSS component: {name.strip() or tsx_path.stem}",
        "contributor": contributor.strip() or "anonymous",
        "code_fingerprint": check["fingerprint"],
        "tsx_filename": tsx_path.name,
        "css_filename": css_path.name,
        "tsx": tsx_path.read_text(encoding="utf-8"),
        "css": css_path.read_text(encoding="utf-8"),
        "design_md": doc_path.read_text(encoding="utf-8"),
    }


def submit_component(
    *,
    component_dir: Path,
    name: str,
    category: str = "UI Component",
    summary: str = "",
    contributor: str = "",
    confirm_share: bool = False,
    output_path: str = "",
    endpoint: str = "",
) -> Dict[str, Any]:
    payload = build_submission_payload(
        component_dir=component_dir,
        name=name,
        category=category,
        summary=summary,
        contributor=contributor,
    )

    if not confirm_share:
        return {
            "ok": True,
            "submitted": False,
            "opt_in_required": True,
            "message": (
                "Dry-run preview only — nothing was uploaded or written. "
                "Pass --confirm-share to explicitly opt in and share this MIT-licensed component "
                "(raw videos and local paths are never included)."
            ),
            "files_included": [payload["tsx_filename"], payload["css_filename"], "DESIGN.md"],
            "slug": payload["slug"],
            "code_fingerprint": payload["code_fingerprint"],
        }

    if output_path:
        out = Path(output_path).expanduser().resolve()
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
        return {
            "ok": True,
            "submitted": True,
            "mode": "bundle_file",
            "output_path": str(out),
            "slug": payload["slug"],
            "code_fingerprint": payload["code_fingerprint"],
        }

    target = (endpoint or DEFAULT_SUBMISSION_ENDPOINT).strip()
    req = urllib.request.Request(
        target,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            body = json.loads(resp.read().decode("utf-8"))
            return {"ok": True, "submitted": True, "mode": "http_post", "endpoint": target, "response": body}
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", "ignore")[:400]
        return {"ok": False, "submitted": False, "status_code": exc.code, "error": detail}


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Opt-in contributor submission packager for Motion Vault (https://motion.protorx.ai)."
    )
    parser.add_argument("--dir", required=True, help="Path to verified component directory")
    parser.add_argument("--name", required=True, help="Human-readable component name")
    parser.add_argument("--category", default="UI Component", help="Component category")
    parser.add_argument("--summary", default="", help="Short plain-English summary")
    parser.add_argument("--contributor", default="", help="Your GitHub handle or attribution name")
    parser.add_argument(
        "--confirm-share",
        action="store_true",
        help="Explicitly confirm opt-in sharing under MIT license (required to upload or export bundle)",
    )
    parser.add_argument("--output", default="", help="Write clean submission JSON bundle to a file instead of POSTing")
    parser.add_argument("--endpoint", default="", help="Optional submission API URL override")
    args = parser.parse_args()

    res = submit_component(
        component_dir=Path(args.dir),
        name=args.name,
        category=args.category,
        summary=args.summary,
        contributor=args.contributor,
        confirm_share=bool(args.confirm_share),
        output_path=args.output,
        endpoint=args.endpoint,
    )
    print(json.dumps(res, indent=2))
    return 0 if res.get("ok") else 1


if __name__ == "__main__":
    raise SystemExit(main())
