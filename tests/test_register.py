"""The register must be self-consistent, and the checker must actually be able to fail.

The register's footer was hand-written once and was wrong. These tests pin the machine
count, and the second test proves the checker is not vacuously passing.
"""
from __future__ import annotations

import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
REGISTER = ROOT / "docs" / "RESEARCH.md"
SCRIPT = ROOT / "scripts" / "verify_register.py"


def _run(path: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(SCRIPT)], cwd=path.parent.parent, capture_output=True, text=True
    )


def _repo_with_register(tmp_path: Path, text: str) -> Path:
    repo = tmp_path / "repo"
    (repo / "docs").mkdir(parents=True)
    (repo / "scripts").mkdir()
    shutil.copy(SCRIPT, repo / "scripts" / "verify_register.py")
    (repo / "docs" / "RESEARCH.md").write_text(text)
    return repo


def test_register_footer_matches_tables() -> None:
    result = _run(REGISTER)
    assert result.returncode == 0, result.stderr
    assert "rows:" in result.stdout


def test_register_has_no_status_outside_enum() -> None:
    body = REGISTER.read_text().split("## 11. Register footer")[0]
    seen = set(re.findall(r"^\| `([a-z ]+)` \|", body, re.M))
    allowed = {"confirmed", "limited", "inference", "corrected", "conflicted", "not verified", "rejected"}
    assert seen <= allowed, f"unexpected status values: {seen - allowed}"


def test_checker_detects_a_wrong_count(tmp_path: Path) -> None:
    # Derive the current count rather than hard-coding it: the footer changes whenever
    # rows are added, and a test that pins the number breaks for a reason unrelated to
    # what it is checking.
    source = REGISTER.read_text()
    match = re.search(r"^\| `confirmed` \| (\d+) \|$", source, re.M)
    assert match, "footer has no confirmed row"
    wrong = int(match.group(1)) + 1
    text = source[: match.start()] + f"| `confirmed` | {wrong} |" + source[match.end() :]
    repo = _repo_with_register(tmp_path, text)
    result = subprocess.run(
        [sys.executable, str(repo / "scripts" / "verify_register.py")],
        cwd=repo, capture_output=True, text=True
    )
    assert result.returncode == 1
    assert f"footer says {wrong}" in result.stderr


def test_checker_detects_a_bad_status(tmp_path: Path) -> None:
    text = REGISTER.read_text().replace("| `confirmed` | Subtitle tracks", "| `probably` | Subtitle tracks", 1)
    repo = _repo_with_register(tmp_path, text)
    result = subprocess.run(
        [sys.executable, str(repo / "scripts" / "verify_register.py")],
        cwd=repo, capture_output=True, text=True
    )
    assert result.returncode == 1
    assert "outside the enum" in result.stderr
