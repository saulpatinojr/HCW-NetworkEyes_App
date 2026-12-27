"""The Azure deployment names no real tenant, subscription, person or domain (TODO.md T-750).

The repository is public. Real values belong in ``terraform.tfvars``, which git ignores.
"""

from __future__ import annotations

import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FOLDER = "infrastructure"
GUID = re.compile(
    r"\b[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\b", re.IGNORECASE
)
EMAIL = re.compile(r"\b[\w.+-]+@[\w-]+\.[\w.]+\b")
#: Microsoft Graph's own application id: the same public value in every tenant.
PUBLIC_IDS = {"00000003-0000-0000-c000-000000000000"}
LOCAL_FILES = (
    "terraform.tfvars",
    "generated.auto.tfvars.json",
    "terraform.tfstate",
    "terraform.tfstate.backup",
    "local-admin-password.txt",
    "appliance.tfplan",
    ".terraform/x",
)


def _files() -> list[Path]:
    """Tracked files plus new ones git would add, so the check also bites before the first commit."""
    out = subprocess.run(
        ["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard", FOLDER],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    ).stdout
    return [ROOT / name for name in out.split("\0") if name]


def _made_up(guid: str) -> bool:
    """Example ids count up from zero (00000000-0000-0000-0000-000000000001); a real one never looks like that."""
    return guid.startswith("00000000-0000-0000-0000-")


def test_the_deployment_is_found() -> None:
    names = {path.name for path in _files()}
    assert {"main.tf", "deploy.ps1", "cleanup.ps1", "terraform.tfvars.example"} <= names


def test_no_real_id_or_address_is_committed() -> None:
    found = []
    for path in _files():
        text = path.read_text(encoding="utf-8")
        found += [
            f"{path.name}: {g}"
            for g in GUID.findall(text)
            if g.lower() not in PUBLIC_IDS and not _made_up(g)
        ]
        found += [
            f"{path.name}: {e}"
            for e in EMAIL.findall(text)
            if not e.endswith(("example.com", "example.org"))
        ]
    assert found == []


def test_files_with_real_values_or_secrets_are_ignored() -> None:
    base = f"{FOLDER}/terraform/appliance-azure"
    for name in LOCAL_FILES:
        result = subprocess.run(
            ["git", "check-ignore", "-q", f"{base}/{name}"], cwd=ROOT, check=False
        )
        assert result.returncode == 0, f"{name} is not ignored by git"
