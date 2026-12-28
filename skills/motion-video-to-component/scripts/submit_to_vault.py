#!/usr/bin/env python3
"""Explicitly OPT-IN contributor submission tool for Motion Vault (https://motion.protorx.ai).

Privacy guarantee:
- NEVER transmits anything without the user explicitly passing --confirm-share.
- NEVER includes raw video files (.mp4/.mov/.webm), extracted frames, or local machine paths.
- Always runs verify_submission.py across code AND all metadata fields to block secrets,
  personal paths, script tags, or missing tokens before exporting or uploading.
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
    clean_name = name.strip()
    clean_category = category.strip() or "UI Component"
    clean_summary = summary.strip()
    clean_contributor = contributor.strip() or "anonymous"

    check = verify_submission.verify_component_dir(
        cdir,
        name=clean_name,
        category=clean_category,
        summary=clean_summary,
        contributor=clean_contributor,
    )
    if not check.get("ok"):
        raise ValueError("Verification failed: " + "; ".join(check.get("errors", [])))

    tsx_path = cdir / check["tsx_file"]
    css_path = cdir / check["css_file"]
    doc_path = cdir / check["design_doc"]
    final_name = clean_name or tsx_path.stem
    final_summary = clean_summary or f"Community-contributed animated React + CSS component: {final_name}"

    meta_errors = verify_submission.check_metadata_privacy(
        {
            "name": final_name,
            "category": clean_category,
            "summary": final_summary,
            "contributor": clean_contributor,
            "tsx_filename": tsx_path.name,
            "css_filename": css_path.name,
        }
    )
    if meta_errors:
        raise ValueError("Metadata privacy check failed: " + "; ".join(meta_errors))

    return {
        "schema_version": "1.0",
        "opt_in_license": "MIT",
        "name": final_name,
        "slug": check["slug"],
        "category": clean_category,
        "summary": final_summary,
        "contributor": clean_contributor,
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
    session_token: str = "",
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
    headers = {"Content-Type": "application/json"}
    if session_token.strip():
        headers["X-Vault-Session"] = session_token.strip()
    req = urllib.request.Request(
        target,
        data=json.dumps(payload).encode("utf-8"),
        headers=headers,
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
    parser.add_argument("--session-token", default="", help="Optional Motion Vault session token for attribution")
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
        session_token=args.session_token,
    )
    print(json.dumps(res, indent=2))
    return 0 if res.get("ok") else 1


if __name__ == "__main__":
    raise SystemExit(main())
