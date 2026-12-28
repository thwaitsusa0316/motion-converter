"""Hygiene, duplicate-skip, submission verifier, and opt-in safety tests for motion-converter."""
from __future__ import annotations

import base64
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
SCRIPTS = REPO / "skills" / "motion-video-to-component" / "scripts"
sys.path.insert(0, str(SCRIPTS))

import submit_to_vault  # type: ignore  # noqa: E402
import verify_submission  # type: ignore  # noqa: E402


def _b64(encoded: str) -> str:
    return base64.b64decode(encoded.encode("ascii")).decode("utf-8")


def _make_clip(path: Path) -> Path:
    subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-v",
            "error",
            "-f",
            "lavfi",
            "-i",
            "testsrc=duration=1:size=160x120:rate=10",
            "-pix_fmt",
            "yuv420p",
            str(path),
        ],
        check=True,
        timeout=60,
    )
    return path


def test_public_repo_contains_zero_private_paths_internal_names_or_paid_catalog_files():
    # Decode private/internal audit needles dynamically so zero forbidden literals exist anywhere in repo,
    # including inside this test file itself.
    forbidden = (
        re.compile(r"/" + r"Users/[A-Za-z0-9._-]+/"),
        re.compile(r"\b" + _b64("c210Mg==") + r"\b", re.IGNORECASE),
        re.compile(r"\b" + _b64("bWFpeG8=") + r"\b", re.IGNORECASE),
        re.compile(r"\b" + _b64("cXVpY2tpZXRyaXBz") + r"\b", re.IGNORECASE),
        re.compile(_b64("MXNqQVpHa1ZKVUNKbno=")),
        re.compile(r"\b" + _b64("UFJPVE9S") + r"\b"),
    )
    scanned = 0
    for path in REPO.rglob("*"):
        if not path.is_file():
            continue
        rel = path.relative_to(REPO)
        if any(part in {".git", "__pycache__", ".pytest_cache"} for part in rel.parts):
            continue
        scanned += 1
        text = path.read_text(encoding="utf-8", errors="replace")
        for rx in forbidden:
            assert not rx.search(text), f"Private/internal token matched {rx.pattern!r} in {rel}"

    assert scanned >= 11
    assert (REPO / "LICENSE").is_file() and "MIT License" in (REPO / "LICENSE").read_text(encoding="utf-8")
    readme_text = (REPO / "README.md").read_text(encoding="utf-8")
    assert "readme-video-record.md" in readme_text
    rec_guide = REPO / "readme-video-record.md"
    assert rec_guide.is_file()
    rec_text = rec_guide.read_text(encoding="utf-8")
    for required_section in ("macOS", "Windows", "iPhone", "Android", "extract_frames.py", "verify_submission.py"):
        assert required_section in rec_text, f"readme-video-record.md missing {required_section}"
    assert (REPO / ".github" / "workflows" / "ci.yml").is_file()
    assert not (REPO / "designs").exists()
    assert not (REPO / "registry.json").exists()


def test_verify_submission_accepts_starter_and_rejects_comments_bad_or_duplicate_components(tmp_path: Path):
    starter = REPO / "examples" / "pulse-cta-button"
    ok_res = verify_submission.verify_component_dir(starter, name="Pulse CTA Button")
    assert ok_res["ok"] is True and ok_res["fingerprint"]

    # Comment-only CSS and comment-only tokens in TSX MUST be rejected
    tokens = " ".join(verify_submission.REQUIRED_TOKENS)
    comment_stub = verify_submission.verify_component_strings(
        name="Comment Stub",
        tsx="/* " + tokens + " */ export const Demo = () => <div />;" + " " * 80,
        css="/* " + tokens + " prefers-reduced-motion: reduce; animation: none; transition: none; */" + " " * 80,
    )
    assert comment_stub["ok"] is False
    assert any("custom property declaration" in e for e in comment_stub["errors"])
    assert any("prefers-reduced-motion" in e for e in comment_stub["errors"])

    # Duplicate check against catalog containing starter's fingerprint rejects it
    cat = tmp_path / "catalog.json"
    cat.write_text(
        json.dumps({"designs": [{"slug": "pulse-cta-button", "code_fingerprint": ok_res["fingerprint"]}]}),
        encoding="utf-8",
    )
    dup_res = verify_submission.verify_component_dir(starter, name="Renamed Copy", catalog_path=cat)
    assert dup_res["ok"] is False and dup_res["duplicate"] is True and dup_res["duplicate_reason"] == "code_fingerprint"

    # Missing reduced-motion and personal path are rejected
    bad_dir = tmp_path / "bad_comp"
    bad_dir.mkdir()
    sample_private_path = "/" + "Users/alice/secret"
    (bad_dir / "Bad.tsx").write_text(
        f"export const Bad = () => <div>{sample_private_path}</div>;" + " " * 80,
        encoding="utf-8",
    )
    (bad_dir / "Bad.css").write_text(".bad { color: red; }" + " " * 80, encoding="utf-8")
    (bad_dir / "DESIGN.md").write_text("# Bad\n", encoding="utf-8")
    bad_res = verify_submission.verify_component_dir(bad_dir, name="Bad")
    assert bad_res["ok"] is False
    assert any("prefers-reduced-motion" in e for e in bad_res["errors"])
    assert any("personal macOS path" in e for e in bad_res["errors"])


def test_submit_to_vault_is_strictly_opt_in_strips_videos_and_blocks_metadata_leaks(tmp_path: Path):
    starter = REPO / "examples" / "pulse-cta-button"
    leak_path = "/" + "Users/alice/private"

    # Private paths or secrets in metadata fields MUST be blocked before export or upload
    for kwargs in (
        {"name": f"Demo {leak_path}"},
        {"name": "Demo", "summary": f"Built from {leak_path}"},
        {"name": "Demo", "category": f"Cat {leak_path}"},
        {"name": "Demo", "contributor": "sk-1234567890abcdefghijklmnop"},
    ):
        with pytest.raises(ValueError):
            submit_to_vault.build_submission_payload(component_dir=starter, **kwargs)

    # Dry-run without --confirm-share sends nothing
    dry = submit_to_vault.submit_component(
        component_dir=starter,
        name="Pulse CTA Button",
        category="Buttons",
        contributor="@tester",
        confirm_share=False,
    )
    assert dry["ok"] is True and dry["submitted"] is False and dry["opt_in_required"] is True

    # With explicit --confirm-share + --output, writes clean MIT bundle with zero video bytes
    bundle_out = tmp_path / "bundle.json"
    written = submit_to_vault.submit_component(
        component_dir=starter,
        name="Pulse CTA Button",
        category="Buttons",
        contributor="@tester",
        confirm_share=True,
        output_path=str(bundle_out),
    )
    assert written["ok"] is True and written["submitted"] is True
    data = json.loads(bundle_out.read_text(encoding="utf-8"))
    assert data["opt_in_license"] == "MIT"
    assert data["contributor"] == "@tester"
    assert "PulseCtaButton.tsx" == data["tsx_filename"]
    assert "source.mp4" not in json.dumps(data)


@pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="ffmpeg not installed")
def test_extract_frames_skips_duplicate_video_by_sha256(tmp_path: Path):
    clip = _make_clip(tmp_path / "demo.mp4")
    dup_clip = tmp_path / "demo_copy.mp4"
    dup_clip.write_bytes(clip.read_bytes())
    out_dir = tmp_path / "designs"
    reg = tmp_path / "registry.json"

    p1 = subprocess.run(
        [
            sys.executable,
            str(SCRIPTS / "extract_frames.py"),
            "--video",
            str(clip),
            "--name",
            "Demo",
            "--out-dir",
            str(out_dir),
            "--registry",
            str(reg),
        ],
        capture_output=True,
        text=True,
        check=True,
        timeout=60,
    )
    j1 = json.loads(p1.stdout)
    assert j1["ok"] is True and j1["skipped"] is False and j1["entry"]["id"] == "MV-001"

    p2 = subprocess.run(
        [
            sys.executable,
            str(SCRIPTS / "extract_frames.py"),
            "--video",
            str(dup_clip),
            "--name",
            "Demo Duplicate",
            "--out-dir",
            str(out_dir),
            "--registry",
            str(reg),
        ],
        capture_output=True,
        text=True,
        check=True,
        timeout=60,
    )
    j2 = json.loads(p2.stdout)
    assert (
        j2["ok"] is True
        and j2["duplicate"] is True
        and j2["skipped"] is True
        and j2["existing_design_id"] == "MV-001"
    )
