"""T-748: the network_assessment wheel carries every data file the package tracks.

The CLI image installs the package as a wheel and imports it from site-packages, so a
data file missing from the wheel is missing at run time (report templates, the shape
catalogue, module definitions). This builds the wheel and compares it with git.
"""

from __future__ import annotations

import shutil
import subprocess
import zipfile
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]


def _tracked_data_files() -> set[str]:
    out = subprocess.run(
        ["git", "ls-files", "network_assessment"],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        check=True,
    ).stdout.split()
    return {p for p in out if not p.endswith(".py")}


@pytest.mark.skipif(
    shutil.which("git") is None or shutil.which("uv") is None,
    reason="needs git to list tracked files and uv to build the wheel",
)
def test_every_tracked_data_file_is_in_the_wheel(tmp_path: Path) -> None:
    tracked = _tracked_data_files()
    assert tracked, "expected the package to track data files"
    subprocess.run(
        ["uv", "build", "--wheel", "--out-dir", str(tmp_path), str(REPO_ROOT)],
        check=True,
        capture_output=True,
    )
    wheels = list(tmp_path.glob("network_assessment-*.whl"))
    assert len(wheels) == 1, wheels
    with zipfile.ZipFile(wheels[0]) as wheel:
        names = set(wheel.namelist())
    missing = sorted(tracked - names)
    assert not missing, f"data files missing from the wheel: {missing}"
