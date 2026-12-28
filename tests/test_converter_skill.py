"""Hygiene, duplicate-skip, submission verifier, and opt-in safety tests for motion-converter."""
from __future__ import annotations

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
    forbidden = (
        re.compile(r"/Users/[A-Za-z0-9._-]+/"),
        re.compile(r"\bsmt2\b", re.IGNORECASE),
        re.compile(r"\bmaixo\b", re.IGNORECASE),
        re.compile(r"\bquickietrips\b", re.IGNORECASE),
        re.compile(r"1sjAZGkVJUCJnz"),
        re.compile(r"\bPROTOR\b"),
    )
    for path in REPO.rglob("*"):
        if not path.is_file():
            continue
        rel = path.relative_to(REPO)
        if any(part in {".git", "__pycache__", ".pytest_cache"} for part in rel.parts):
            continue
        if rel == Path("tests/test_converter_skill.py"):
            continue
        text = path.read_text(encoding="utf-8", errors="replace")
        for rx in forbidden:
            assert not rx.search(text), f"Private/internal token matched {rx.pattern!r} in {rel}"

    # Zero private paid catalog folders (MV-003..MV-056) exist in this public skill repo
    assert not (REPO / "designs").exists()
    assert not (REPO / "registry.json").exists()


def test_verify_submission_accepts_starter_and_rejects_bad_or_duplicate_components(tmp_path: Path):
    starter = REPO / "examples" / "pulse-cta-button"
    ok_res = verify_submission.verify_component_dir(starter, name="Pulse CTA Button")
    assert ok_res["ok"] is True and ok_res["fingerprint"]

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
    (bad_dir / "Bad.tsx").write_text("export const Bad = () => <div>/Users/alice/secret</div>;" + " " * 80, encoding="utf-8")
    (bad_dir / "Bad.css").write_text(".bad { color: red; }" + " " * 80, encoding="utf-8")
    (bad_dir / "DESIGN.md").write_text("# Bad\n", encoding="utf-8")
    bad_res = verify_submission.verify_component_dir(bad_dir, name="Bad")
    assert bad_res["ok"] is False
    assert any("prefers-reduced-motion" in e for e in bad_res["errors"])
    assert any("personal macOS path" in e for e in bad_res["errors"])


def test_submit_to_vault_is_strictly_opt_in_and_strips_raw_videos(tmp_path: Path):
    starter = REPO / "examples" / "pulse-cta-button"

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
        [sys.executable, str(SCRIPTS / "extract_frames.py"), "--video", str(clip), "--name", "Demo", "--out-dir", str(out_dir), "--registry", str(reg)],
        capture_output=True, text=True, check=True, timeout=60,
    )
    j1 = json.loads(p1.stdout)
    assert j1["ok"] is True and j1["skipped"] is False and j1["entry"]["id"] == "MV-001"

    p2 = subprocess.run(
        [sys.executable, str(SCRIPTS / "extract_frames.py"), "--video", str(dup_clip), "--name", "Demo Duplicate", "--out-dir", str(out_dir), "--registry", str(reg)],
        capture_output=True, text=True, check=True, timeout=60,
    )
    j2 = json.loads(p2.stdout)
    assert j2["ok"] is True and j2["duplicate"] is True and j2["skipped"] is True and j2["existing_design_id"] == "MV-001"
