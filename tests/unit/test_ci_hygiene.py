"""CI hygiene: hadolint, actionlint and dependency review stay wired in, pinned, and justified (tickets #247, #252, #253).

What is pinned here and why:

* The job names in `300-test-codebase.yml` are required checks of the "Protect main" ruleset. Renaming one
  leaves a check that never reports, which blocks every pull request; the existing names are listed below and
  the new ones are asserted to exist so nobody removes them quietly.
* The tool images (hadolint, actionlint, Trivy) are pinned by digest. A tag can be moved to different content
  (Trivy's was, on 2026-03-19, GHSA-69fq-xp46-6x23); a digest cannot.
* `.hadolint.yaml` may ignore only the rules approved below, each with a written reason beside it.
* The `image-scan` job (TODO.md T-737) builds the migrator and web runner images in every pull request and scans
  them with the same Trivy digest as the local script; `.trivyignore.yaml` suppresses only what it names, by rule
  id and path, with the reason written beside it.
* The three Dockerfiles keep the properties the lint fixes gave them, so a later edit cannot undo them without a
  test failing: digests on every base image, numeric `USER`, exec-form `CMD`/`ENTRYPOINT`/`HEALTHCHECK`, and
  `pipefail` wherever a `RUN` has a pipe.
* The uv every workflow installs (`uv==`) is the version the Dockerfiles' `uv` stage copies in, so CI checks and
  builds the lock with the same uv as the images. Dependabot moves only the `FROM` line; on 2026-11-12 it moved the
  stage to 0.13.8 while the workflows stayed on 0.13.7 (HCW-HybridCloudWorks#1707).
"""

import re
import shutil
import subprocess
from pathlib import Path

import pytest
import yaml

REPO_ROOT = Path(__file__).resolve().parents[2]
WORKFLOWS_DIR = REPO_ROOT / ".github" / "workflows"
WORKFLOW_300 = REPO_ROOT / ".github" / "workflows" / "300-test-codebase.yml"
LOCAL_CHECKS = REPO_ROOT / "scripts" / "ci" / "local-container-checks.sh"
HARDEN_FLAGS = REPO_ROOT / "scripts" / "ci" / "harden-flags.sh"
HADOLINT_CONFIG = REPO_ROOT / ".hadolint.yaml"
TRIVY_IGNORE = REPO_ROOT / ".trivyignore.yaml"

# Job names that exist today and are required checks of the "Protect main" ruleset (read 2026-10-25).
# `Unit Tests (Python ...)` is a template in the workflow; the ruleset holds the rendered 3.15 form.
REQUIRED_CHECK_JOB_NAMES = {
    "Lint & Format",
    "Unit Tests (Python ${{ matrix.python-version }})",
    "Web lint, typecheck & tests",
    "Python Lockfile Consistency",
    "Python Dependency Audit (pip-audit)",
    "Secret Scanning (detect-secrets, gating)",
    "Repository Guardrails",
}
# Jobs this change added. They are required checks of the ruleset now; `test_repository_admin_required_checks.py`
# pins the full list against `390-repository-admin.yml`.
NEW_JOB_NAMES = {
    "dockerfile-lint": "Dockerfile Lint (hadolint)",
    "workflow-lint": "Workflow Lint (actionlint)",
    "dependency-review": "Dependency Review",
    "image-scan": "Image Scan (Trivy)",
}

# The only rules `.hadolint.yaml` may ignore; adding to this set is a reviewed decision.
APPROVED_HADOLINT_IGNORES = {"DL3008"}
# Inline pragmas allowed in Dockerfiles: (file, rule).
APPROVED_INLINE_PRAGMAS = {("Dockerfile", "DL3006")}
# The stages 200-build-images.yml pushes, scans and tags, by Dockerfile. Each one applies the distribution's
# security updates before its own packages (TODO.md T-741): a Debian security upload reaches the mirrors
# days before the official base image is rebuilt with it, and on 2026-11-05 no python:3.14-slim digest existed
# without CVE-2026-109518, so the Scout gate refused every build on main until the upgrade came back. The build-only
# lab stage of the root Dockerfile is never pushed or scanned and is not listed.
SHIPPED_STAGES = {
    "Dockerfile": {"final-appliance"},
    "apps/network-assessment-api/Dockerfile": {"final"},
    "apps/network-assessment-web/Dockerfile": {"migrator", "runner"},
}
SECURITY_UPGRADE = re.compile(r"(?:^|\s)apt-get(?: -o \S+)* upgrade(?:\s|$)")

DIGEST = re.compile(r"@sha256:[0-9a-f]{64}\b")


def workflow() -> dict:
    return yaml.safe_load(WORKFLOW_300.read_text(encoding="utf-8"))


def workflow_text() -> str:
    return WORKFLOW_300.read_text(encoding="utf-8")


def script_text() -> str:
    return LOCAL_CHECKS.read_text(encoding="utf-8")


def script_pin(variable: str) -> str:
    match = re.search(rf'^{variable}="([^"]+)"', script_text(), re.MULTILINE)
    assert match, f"{variable} is not set in local-container-checks.sh"
    return match.group(1)


def tracked_dockerfiles() -> list[Path]:
    result = subprocess.run(
        ["git", "-C", str(REPO_ROOT), "ls-files", "--", "Dockerfile", "*/Dockerfile"],
        capture_output=True,
        text=True,
        check=True,
    )
    return [REPO_ROOT / line for line in result.stdout.splitlines() if line]


def instructions(path: Path) -> list[tuple[int, str, str]]:
    """(line number, KEYWORD, arguments) for each Dockerfile instruction, continuations joined, comments dropped."""
    result: list[tuple[int, str, str]] = []
    pending, start = "", 0
    for number, raw in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        line = raw.strip()
        if not pending and (not line or line.startswith("#")):
            continue
        if not pending:
            start = number
        if pending and line.startswith("#"):
            continue  # a comment line inside a continued instruction
        if line.endswith("\\"):
            pending += line[:-1].strip() + " "
            continue
        full = (pending + line).strip()
        pending = ""
        keyword, _, arguments = full.partition(" ")
        result.append((start, keyword.upper(), arguments.strip()))
    return result


# --- workflow 300: job names ---


def test_existing_required_check_job_names_are_unchanged() -> None:
    names = {job["name"] for job in workflow()["jobs"].values()}
    missing = REQUIRED_CHECK_JOB_NAMES - names
    assert not missing, f"required-check job name(s) renamed or removed: {sorted(missing)}"


def test_new_jobs_exist_with_their_documented_names() -> None:
    jobs = workflow()["jobs"]
    for job_id, name in NEW_JOB_NAMES.items():
        assert job_id in jobs, job_id
        assert jobs[job_id]["name"] == name


def test_job_names_are_unique() -> None:
    names = [job["name"] for job in workflow()["jobs"].values()]
    assert len(names) == len(set(names))


def test_every_job_in_300_has_a_timeout() -> None:
    for job_id, job in workflow()["jobs"].items():
        assert "timeout-minutes" in job, job_id


# --- workflow 300: the new jobs ---


def test_no_workflow_checkout_leaves_the_token_on_disk() -> None:
    """By default `actions/checkout` stores GITHUB_TOKEN in .git/config, where every later step can read it (zizmor
    `artipacked`). No workflow here pushes with git or needs the stored credential: `gh` calls pass GH_TOKEN, and the
    image builds in 200 use the checked-out files as their build context. So every checkout in every workflow turns
    it off. 300 was done on 2026-11-04 (#345); 200's build jobs and 320 followed (issue #346). Owner and repository
    names are case-insensitive on GitHub, so the action is matched without regard to case."""
    found = 0
    for path in sorted((REPO_ROOT / ".github" / "workflows").glob("*.y*ml")):
        jobs = (yaml.safe_load(path.read_text(encoding="utf-8")) or {}).get("jobs") or {}
        for job_id, job in jobs.items():
            for step in job.get("steps") or []:
                if str(step.get("uses", "")).lower().startswith("actions/checkout@"):
                    found += 1
                    assert (step.get("with") or {}).get("persist-credentials") is False, (
                        f"{path.name}: {job_id}"
                    )
    assert found >= 20, f"only {found} checkouts found; the workflow glob or the YAML shape changed"


def test_every_cached_image_build_passes_a_per_run_cache_bust() -> None:
    """200's image builds import the Actions BuildKit cache (`cache-from: type=gha`). The shipped stages' security
    upgrade layers (T-741) name `PUBLISH_CACHE_BUST` in their command so that a rebuild of the same commit cannot reuse
    an older upgrade result after a newer security upload reached the mirrors; that only works when every cached
    build passes a value that differs per run. The run id plus attempt is unique per build."""
    path = REPO_ROOT / ".github" / "workflows" / "200-build-images.yml"
    jobs = (yaml.safe_load(path.read_text(encoding="utf-8")) or {}).get("jobs") or {}
    found = 0
    for job_id, job in jobs.items():
        for step in job.get("steps") or []:
            with_ = step.get("with") or {}
            if not str(step.get("uses", "")).lower().startswith("docker/build-push-action@"):
                continue
            if "cache-from" not in with_:
                continue
            found += 1
            build_args = str(with_.get("build-args", ""))
            assert (
                "PUBLISH_CACHE_BUST=${{ github.run_id }}-${{ github.run_attempt }}"
                in build_args.split("\n")
            ), (
                f"200-build-images.yml: {job_id} builds with the Actions cache but passes no per-run PUBLISH_CACHE_BUST"
            )
    assert found == 3, (
        f"{found} cached build steps found; expected the CLI/API matrix, runner and migrator builds"
    )


def test_dependency_review_is_pull_request_only_least_privilege_and_sha_pinned() -> None:
    job = workflow()["jobs"]["dependency-review"]
    assert job["if"] == "github.event_name == 'pull_request'"
    assert job["permissions"] == {"contents": "read"}
    steps = [s for s in job["steps"] if "dependency-review-action" in s.get("uses", "")]
    assert len(steps) == 1
    assert re.fullmatch(r"actions/dependency-review-action@[0-9a-f]{40}", steps[0]["uses"])
    assert steps[0]["with"]["fail-on-severity"] in {"moderate", "high", "critical"}
    # persist-credentials: false on the checkout, the repo's other new jobs do the same.
    checkout = job["steps"][0]
    assert checkout["with"]["persist-credentials"] is False


def test_hadolint_job_uses_the_digest_pinned_image_and_the_reviewed_config() -> None:
    run = "\n".join(s.get("run", "") for s in workflow()["jobs"]["dockerfile-lint"]["steps"])
    assert script_pin("HADOLINT_IMAGE") in run, (
        "the workflow and local-container-checks.sh pin different hadolint images"
    )
    assert "--config .hadolint.yaml" in run
    assert "git ls-files" in run, (
        "hadolint must find Dockerfiles from git, not from a list that goes stale"
    )
    assert "--network none" in run
    assert_hardened(run)


def test_actionlint_job_uses_the_digest_pinned_image() -> None:
    run = "\n".join(s.get("run", "") for s in workflow()["jobs"]["workflow-lint"]["steps"])
    assert script_pin("ACTIONLINT_IMAGE") in run, (
        "the workflow and local-container-checks.sh pin different actionlint images"
    )
    assert ".github/workflows/*.yml" in run
    assert "--network none" in run
    assert_hardened(run)


def assert_hardened(run: str) -> None:
    """A CI tool container gets the shared hardening flags, not a copy of them."""
    assert "source ./scripts/ci/harden-flags.sh" in run
    assert re.search(r'docker run "\$\{HARDEN\[@\]\}"', run), (
        "docker run must use the shared HARDEN flags"
    )
    assert not re.search(r"docker run[^\n]*--(?:rm|read-only|cap-drop|security-opt)", run), (
        "the hardening flags are written once, in scripts/ci/harden-flags.sh"
    )


@pytest.mark.parametrize("job_id", ("dockerfile-lint", "workflow-lint"))
def test_the_lint_jobs_hold_only_the_checkout_permission(job_id: str) -> None:
    # The workflow grants `pull-requests: read` for other jobs; these two only check out and run a container.
    assert workflow()["jobs"][job_id]["permissions"] == {"contents": "read"}


def test_the_shared_hardening_flags_are_the_complete_set() -> None:
    text = HARDEN_FLAGS.read_text(encoding="utf-8")
    assert "HARDEN=(--rm --read-only --cap-drop ALL --security-opt no-new-privileges)" in text
    assert "source ./scripts/ci/harden-flags.sh" in script_text()
    assert "HARDEN=(" not in script_text(), "local-container-checks.sh must not define its own copy"


def image_scan_runs() -> dict[str, str]:
    return {
        s.get("name", s.get("uses", "")): s.get("run", "")
        for s in workflow()["jobs"]["image-scan"]["steps"]
    }


def test_image_scan_job_is_least_privilege_and_does_not_keep_credentials() -> None:
    job = workflow()["jobs"]["image-scan"]
    assert job["permissions"] == {"contents": "read"}
    checkout = job["steps"][0]
    assert re.fullmatch(r"actions/checkout@[0-9a-f]{40}", checkout["uses"])
    assert checkout["with"]["persist-credentials"] is False


def test_image_scan_job_uses_the_trivy_pin_of_the_local_script() -> None:
    job = workflow()["jobs"]["image-scan"]
    assert job["env"]["TRIVY_IMAGE"] == script_pin("TRIVY_IMAGE"), (
        "the workflow and local-container-checks.sh pin different Trivy images"
    )
    assert DIGEST.search(job["env"]["TRIVY_IMAGE"])
    for name, run in image_scan_runs().items():
        if "trivy" in run.lower() and "TRIVY_IMAGE" not in run:
            raise AssertionError(f"step {name!r} names Trivy without the pinned $TRIVY_IMAGE")


def test_image_scan_job_builds_the_migrator_and_runner_targets() -> None:
    run = "\n".join(image_scan_runs().values())
    assert "docker build --target migrator" in run
    assert "docker build --target runner" in run
    assert "apps/network-assessment-web" in run


def test_image_scan_job_scans_with_the_gating_flags_and_the_hardened_container() -> None:
    runs = image_scan_runs()
    scan = next(run for name, run in runs.items() if name.startswith("Trivy"))
    for flag in (
        "--severity HIGH,CRITICAL",
        "--ignore-unfixed",
        "--exit-code 1",
        "--ignorefile /work/.trivyignore.yaml",
        "--scanners vuln,secret",
        "--skip-db-update",
        "--network none",
        "--read-only",
        "--cap-drop ALL",
        "--security-opt no-new-privileges",
        ":/scan:ro",
        ":/work:ro",
    ):
        assert flag in scan, f"the Trivy scan step lacks {flag}"
    assert "migrator runner" in scan, "both images are scanned"
    # The database download is the only step that reaches the network, and it is hardened too.
    download = next(run for name, run in runs.items() if name.startswith("Export"))
    assert "--download-db-only" in download
    assert "--cap-drop ALL" in download and "--security-opt no-new-privileges" in download
    assert "--network none" not in download


def test_image_scan_job_never_widens_the_sandbox() -> None:
    text = "\n".join(image_scan_runs().values())
    for forbidden in (
        "docker login",
        "docker push",
        "--privileged",
        "docker.sock",
        "--network host",
    ):
        assert forbidden not in text, forbidden


def test_image_scan_job_checks_the_migrator_tree_inside_the_built_image() -> None:
    run = image_scan_runs()[
        "The migrator holds Prisma and no build tooling, and the runner holds no Prisma CLI"
    ]
    for banned in ("typescript", "@typescript", "eslint", "vitest", "vite", "tailwindcss", "next"):
        assert banned in run, banned
    for required in ("node_modules/.bin/prisma", ".prisma", "@prisma"):
        assert required in run, required
    assert "prisma validate" in run
    assert "package-lock.json" in run, "the installed tree is compared with the lockfile"
    assert "network-assessment-scan-runner:ci" in run, (
        "the runner is checked for the absence of the Prisma CLI"
    )


MIGRATOR_OWNERSHIP_STEP = (
    "The migrator's files belong to root and its user can write nothing in them"
)
MIGRATE_DEPLOY_STEP = (
    "The migrator applies every migration to a throwaway database as uid 1001, read-only"
)


def test_image_scan_job_checks_that_the_migrator_user_owns_nothing() -> None:
    """Issue 367: the built migrator is run as its own user and fails on any file uid 1001 owns or can write."""
    runs = image_scan_runs()
    run = runs[MIGRATOR_OWNERSHIP_STEP]
    assert "network-assessment-scan-migrator:ci" in run
    assert "find /app -xdev" in run
    for condition in ("-user 1001", "-group 1001", "-perm /022"):
        assert condition in run, condition
    assert "! -path" not in run, "the migrator has no writable exception, unlike the runner's cache"
    assert "--read-only" not in run, "a read-only root file system would hide a writable path"
    assert "--user" not in run, "the check runs as the image's own user"
    for path in ("prisma/migrate.sh", "prisma/migrations", "node_modules/@prisma/engines"):
        assert f"test ! -w {path}" in run, path
    names = list(runs)
    assert names.index(MIGRATOR_OWNERSHIP_STEP) > names.index(
        "Build the migrator and web runner images"
    )


def test_image_scan_job_proves_migrate_deploy_against_a_pinned_throwaway_database() -> None:
    """Issue 367: `prisma migrate deploy` runs from the root-owned image, as uid 1001, read-only."""
    image = workflow()["jobs"]["image-scan"]["env"]["MIGRATE_TEST_POSTGRES_IMAGE"]
    assert re.fullmatch(r"postgres:\d+\.\d+-trixie@sha256:[0-9a-f]{64}", image), (
        "the test database is the official Debian trixie PostgreSQL image, pinned by version and digest"
    )
    run = image_scan_runs()[MIGRATE_DEPLOY_STEP]
    assert '"$MIGRATE_TEST_POSTGRES_IMAGE"' in run
    assert "postgres:" not in run, "the image is named once, in the job's env"
    assert "docker network create --internal" in run, (
        "the two containers reach each other and nothing else"
    )
    assert "trap cleanup EXIT" in run
    migrator = re.search(r"migrator=\(([^)]*)\)", run)
    assert migrator, run
    for flag in ("--read-only", "--cap-drop ALL", "--security-opt no-new-privileges"):
        assert flag in migrator.group(1), flag
    assert "--user" not in migrator.group(1), "the migrator runs as the image's own user (1001)"
    # The image's own command (prisma/migrate.sh), the count of applied migrations, and a second, idempotent run.
    assert re.search(
        r'docker run "\$\{migrator\[@\]\}" network-assessment-scan-migrator:ci\s', run
    ), "the migrator's own command runs, with no --entrypoint"
    assert "_prisma_migrations" in run
    assert "apps/network-assessment-web/prisma/migrations" in run
    assert "migrate deploy" in run
    assert "POSTGRES_PASSWORD" not in run, (
        "the throwaway database trusts its internal network; no password"
    )


def trivy_ignore() -> dict:
    return yaml.safe_load(TRIVY_IGNORE.read_text(encoding="utf-8")) or {}


def test_trivy_ignore_file_suppresses_only_secrets_by_rule_id_and_path() -> None:
    config = trivy_ignore()
    assert set(config) == {"secrets"}, (
        "only secret rules may be suppressed here; a fixable vulnerability is fixed, not ignored"
    )
    assert config["secrets"], "an empty suppression list should be a deleted file"
    for entry in config["secrets"]:
        assert set(entry) == {"id", "paths", "statement"}, entry
        assert re.fullmatch(r"[a-z0-9-]+", entry["id"]), entry
        assert entry["statement"].strip()
        assert entry["paths"], entry
        for path in entry["paths"]:
            assert path.startswith("/app/"), f"{path}: a glob must start at the image's /app"
            literal = re.sub(r"\*+", "", path).strip("/.")
            assert literal.count("/") >= 3, f"{path}: too broad to be a narrow suppression"


def test_every_trivy_secret_suppression_has_a_written_reason_above_it() -> None:
    lines = TRIVY_IGNORE.read_text(encoding="utf-8").splitlines()
    checked = set()
    for index, line in enumerate(lines):
        match = re.match(r"\s*-\s+id:\s+(\S+)\s*$", line)
        if not match:
            continue
        block: list[str] = []
        cursor = index - 1
        while cursor >= 0 and lines[cursor].lstrip().startswith("#"):
            block.insert(0, lines[cursor])
            cursor -= 1
        comment = " ".join(part.lstrip("# ").strip() for part in block)
        assert "Why suppressed" in comment, (
            f"{match.group(1)}: start the reason with 'Why suppressed'"
        )
        assert len(comment) > 300, (
            f"{match.group(1)}: the reason is too short to be a justification"
        )
        assert match.group(1) in comment or "Trivy's `" + match.group(1) + "`" in comment
        checked.add(match.group(1))
    assert checked == {entry["id"] for entry in trivy_ignore()["secrets"]}


@pytest.mark.parametrize("variable", ("HADOLINT_IMAGE", "ACTIONLINT_IMAGE", "TRIVY_IMAGE"))
def test_tool_images_are_pinned_by_digest(variable: str) -> None:
    assert DIGEST.search(script_pin(variable)), f"{variable} has no sha256 digest"


def test_trivy_is_new_enough_for_the_known_advisories() -> None:
    """GHSA-69fq-xp46-6x23 (malicious 0.69.4 to 0.69.6) and the plugin path-traversal fix in 0.72.0."""
    version = re.search(r"trivy:(\d+)\.(\d+)\.(\d+)@", script_pin("TRIVY_IMAGE"))
    assert version, "the Trivy image must be pinned by version and digest"
    assert tuple(int(part) for part in version.groups()) >= (0, 72, 0)


def test_every_tool_image_named_in_300_is_pinned_by_digest() -> None:
    """The gitleaks, hadolint and actionlint images all carry a digest, wherever they appear."""
    references = re.findall(
        r"(?:zricethezav/gitleaks|hadolint/hadolint|rhysd/actionlint):[\w.-]+(?:@sha256:[0-9a-f]{64})?",
        workflow_text(),
    )
    assert len(references) >= 3, "the gitleaks, hadolint and actionlint images should all be found"
    for reference in references:
        assert DIGEST.search(reference), f"{reference} is pinned by tag only"


def test_tools_installed_with_pip_in_300_are_pinned_to_an_exact_version() -> None:
    """ruff, pre-commit, pip-audit, uv and pyyaml are installed with an exact version, so a run is repeatable."""
    pinned = ("pip-audit", "ruff", "pre-commit", "uv", "pyyaml")
    for line in workflow_text().splitlines():
        code = line.split("#", 1)[0]
        if "pip install" not in code or "pip install -e" in code or "uv pip install" in code:
            continue
        for name in pinned:
            if re.search(rf"(?<![\w-]){re.escape(name)}(?![\w-])", code):
                assert re.search(rf'"{re.escape(name)}==\d', code), (
                    f"{name} is not pinned to an exact version in: {line.strip()}"
                )


def test_pip_audit_accepts_only_the_imagemath_finding_and_the_code_does_not_use_imagemath() -> None:
    """The one ignored CVE (TODO.md T-749) is unreachable only while nothing here uses Pillow's ImageMath."""
    assert re.findall(r"--ignore-vuln[ =](\S+)", workflow_text()) == ["CVE-2026-137940"]
    tracked = subprocess.run(
        ["git", "ls-files", "*.py"], cwd=REPO_ROOT, capture_output=True, text=True, check=True
    ).stdout.splitlines()
    assert tracked
    this_file = Path(__file__).resolve()
    users = [
        name
        for name in tracked
        if (REPO_ROOT / name).resolve() != this_file
        and "ImageMath" in (REPO_ROOT / name).read_text(encoding="utf-8")
    ]
    assert users == [], "ImageMath is used, so CVE-2026-137940 applies: remove the exception"


def test_shell_in_300_quotes_the_extras_glob() -> None:
    """actionlint's shellcheck flagged `.[dev,...]` (SC2102): unquoted, the shell may treat it as a glob."""
    assert 'pip install -e ".[dev,enrichment,api,aws]"' in workflow_text()
    assert "pip install -e .[" not in workflow_text()


# --- the local script ---


def test_local_script_never_logs_in_pushes_or_widens_the_sandbox() -> None:
    text = script_text()
    for forbidden in (
        "docker login",
        "docker push",
        "--privileged",
        "docker.sock",
        "--network host",
        "--pid host",
        "--ipc host",
    ):
        assert forbidden not in text, forbidden
    # Every tool container is disposable and runs with the shared hardening flags.
    assert 'docker run "${HARDEN[@]}"' in text
    assert text.count("docker run ") == text.count('docker run "${HARDEN[@]}"'), (
        "every docker run is hardened"
    )


def test_local_image_scan_follows_the_ci_policy() -> None:
    """trivy-image reports fixable findings only and reads the same suppressions as the CI job."""
    text = script_text()
    assert "--ignore-unfixed" in text
    assert "--ignorefile /work/.trivyignore.yaml" in text
    assert "TRIVY_IGNORE_UNFIXED" in text


def test_local_script_with_no_check_named_stops_with_exit_code_2() -> None:
    bash = shutil.which("bash")
    if bash is None:
        pytest.skip("bash is not available")
    result = subprocess.run(
        [bash, str(LOCAL_CHECKS)],
        capture_output=True,
        text=True,
        cwd=REPO_ROOT,
        timeout=120,
        check=False,
    )
    # 2 whether docker is missing, the engine is down, the context is not allowed, or no check was named.
    assert result.returncode == 2, (result.returncode, result.stdout, result.stderr)
    assert "ERROR:" in result.stderr


def test_local_script_is_valid_bash() -> None:
    bash = shutil.which("bash")
    if bash is None:
        pytest.skip("bash is not available")
    result = subprocess.run(
        [bash, "-n", str(LOCAL_CHECKS)], capture_output=True, text=True, check=False
    )
    assert result.returncode == 0, result.stderr


# --- .hadolint.yaml ---


def hadolint_ignores() -> list[str]:
    return (yaml.safe_load(HADOLINT_CONFIG.read_text(encoding="utf-8")) or {}).get("ignored", [])


def test_hadolint_ignores_only_approved_rules() -> None:
    ignored = hadolint_ignores()
    assert set(ignored) <= APPROVED_HADOLINT_IGNORES, (
        f"unapproved ignore(s): {sorted(set(ignored) - APPROVED_HADOLINT_IGNORES)}"
    )
    assert len(ignored) == len(set(ignored))


def test_every_ignored_hadolint_rule_has_a_written_reason_above_it() -> None:
    """The comment block directly above a run of ignored rules must name each rule and give a reason."""
    lines = HADOLINT_CONFIG.read_text(encoding="utf-8").splitlines()
    checked: set[str] = set()
    for index, line in enumerate(lines):
        match = re.match(r"\s*-\s+(DL\d{4})\s*$", line)
        if not match:
            continue
        # Walk up over the other ignored rules in the same group, then collect the comment block above them.
        top = index
        while top > 0 and re.match(r"\s*-\s+DL\d{4}\s*$", lines[top - 1]):
            top -= 1
        block: list[str] = []
        cursor = top - 1
        while cursor >= 0 and lines[cursor].lstrip().startswith("#"):
            block.insert(0, lines[cursor])
            cursor -= 1
        comment = " ".join(part.lstrip("# ").strip() for part in block)
        rule = match.group(1)
        assert rule in comment, f"{rule} is not named in the comment above it"
        assert "Why ignored" in comment, (
            f"{rule}: the comment must start its reason with 'Why ignored'"
        )
        assert len(comment) > 300, f"{rule}: the reason is too short to be a justification"
        checked.add(rule)
    assert checked == set(hadolint_ignores())


def test_hadolint_fails_on_every_severity() -> None:
    config = yaml.safe_load(HADOLINT_CONFIG.read_text(encoding="utf-8"))
    assert config["failure-threshold"] in {"style", "info"}


# --- Dockerfiles ---


def test_the_three_dockerfiles_are_tracked() -> None:
    # The worker's Dockerfile is gone on purpose (REVIEW.md R-016, owner decision 2026-10-27): the list is exact, so
    # one that comes back, or a new one nobody listed here, fails.
    names = sorted(p.relative_to(REPO_ROOT).as_posix() for p in tracked_dockerfiles())
    assert names == [
        "Dockerfile",
        "apps/network-assessment-api/Dockerfile",
        "apps/network-assessment-web/Dockerfile",
    ]


UV_STAGE = re.compile(
    r"^FROM\s+ghcr\.io/astral-sh/uv:([^@\s]+)@sha256:[0-9a-f]{64}\s+AS\s+uv\s*$", re.IGNORECASE
)
# A version is digits and dots only, so punctuation after it in prose ("(uv==0.13.8)", "uv==0.13.8,") is not
# read as part of it. The four forms a workflow uses to name a uv version: a pip pin, a uvx/npx-style `uv@X`, the
# image reference, and a `UV_VERSION:` env value.
_UV_VERSION = r"(\d+(?:\.\d+)+)"
WORKFLOW_UV_PIN = re.compile(
    rf"(?<![\w.-])uv=={_UV_VERSION}"
    rf"|(?<![\w.-])uv@{_UV_VERSION}"
    rf"|ghcr\.io/astral-sh/uv:{_UV_VERSION}"
    rf"|\bUV_VERSION:\s*[\"']?{_UV_VERSION}"
)


def test_workflow_uv_pins_match_the_dockerfile_uv_stage() -> None:
    """Every `uv==X` (and `ghcr.io/astral-sh/uv:X`) in a workflow is the version the Dockerfiles' uv stage copies in.

    Dependabot's docker ecosystem moves the `FROM ghcr.io/astral-sh/uv:... AS uv` line and nothing else, so the
    workflow pins have to follow by hand (CLAUDE.md). This fails the pull request that leaves them behind.

    Read in `.github/workflows/` and `.github/actions/`: `uv==X`, `uv@X`, `ghcr.io/astral-sh/uv:X` and
    `UV_VERSION: X`, in comments too (a comment naming an old version is drift as well). Only a pin outside a
    comment counts towards "at least one pin exists". Not read: a range (`uv>=X`), `astral-sh/setup-uv`'s
    `version:` input, and scripts outside `.github/` (none of these pins uv here today).
    """
    stage_versions: dict[str, str] = {}
    for path in tracked_dockerfiles():
        name = path.relative_to(REPO_ROOT).as_posix()
        for number, keyword, arguments in instructions(path):
            match = UV_STAGE.match(f"{keyword} {arguments}")
            if match:
                stage_versions[f"{name}:{number}"] = match.group(1)
    assert stage_versions, (
        "no Dockerfile has a digest-pinned `FROM ghcr.io/astral-sh/uv:<version>@sha256:... AS uv` stage"
    )
    assert len(set(stage_versions.values())) == 1, (
        f"the Dockerfiles' uv stages disagree: {stage_versions}"
    )
    expected = next(iter(stage_versions.values()))

    found = 0
    mismatches = []
    github_dir = WORKFLOWS_DIR.parent
    workflow_files = sorted(
        path
        for path in github_dir.glob("**/*")
        if path.suffix in {".yml", ".yaml"}
        and path.relative_to(github_dir).parts[0] in {"workflows", "actions"}
    )
    for workflow_file in workflow_files:
        name = workflow_file.relative_to(github_dir).as_posix()
        lines = workflow_file.read_text(encoding="utf-8").splitlines()
        for number, line in enumerate(lines, start=1):
            for match in WORKFLOW_UV_PIN.finditer(line):
                if not line[: match.start()].lstrip().startswith("#"):
                    found += 1
                version = next(group for group in match.groups() if group)
                if version != expected:
                    mismatches.append(f"{name}:{number} names uv {version}")
    assert found, "no workflow pins uv outside a comment; the test would pass on nothing"
    assert not mismatches, (
        f"the Dockerfiles' uv stage is {expected}, but: "
        + "; ".join(mismatches)
        + ". Move the workflow pins with the stage."
    )


@pytest.mark.parametrize(
    "path", tracked_dockerfiles(), ids=lambda p: p.relative_to(REPO_ROOT).as_posix()
)
class TestDockerfileHygiene:
    def test_every_external_base_image_is_pinned_by_digest(self, path: Path) -> None:
        stages = set()
        for number, keyword, arguments in instructions(path):
            if keyword != "FROM":
                continue
            parts = arguments.split()
            image = parts[0]
            if len(parts) >= 3 and parts[1].upper() == "AS":
                stages.add(parts[2])
            if image in stages or image.startswith("final-"):
                continue  # a reference to an earlier stage, not an external image
            assert DIGEST.search(image), f"{path.name}:{number} FROM {image} has no digest"

    def test_every_runtime_base_image_is_debian_trixie(self, path: Path) -> None:
        # One distribution for every image (owner decision 2026-11-07, TODO.md T-741): the web image left
        # node:24-alpine when a HIGH musl finding (CVE-2026-107891) had its fix only in Alpine edge. Every external
        # base names trixie in its tag, so a Dependabot bump stays on Debian 13 and a floating tag that moves to the
        # next Debian release cannot change one image's distribution unnoticed. The one exception is the uv stage,
        # which no image runs on: its binary is copied into a Python stage.
        stages: set[str] = set()
        for number, keyword, arguments in instructions(path):
            if keyword != "FROM":
                continue
            parts = arguments.split()
            image = parts[0]
            if len(parts) >= 3 and parts[1].upper() == "AS":
                stages.add(parts[2])
            if image in stages or image.startswith("final-"):
                continue
            if image.startswith("ghcr.io/astral-sh/uv:") and parts[2:3] == ["uv"]:
                continue
            assert "alpine" not in image.lower(), f"{path.name}:{number} FROM {image} is Alpine"
            assert re.match(r"(?:node|python):[^@]*-trixie[^@]*@sha256:", image), (
                f"{path.name}:{number} FROM {image} is not a node or python image tagged for Debian trixie"
            )

    def test_no_dockerfile_uses_apk(self, path: Path) -> None:
        for number, keyword, arguments in instructions(path):
            if keyword == "RUN":
                assert not re.search(r"\bapk\b", arguments), f"line {number}: apk in a Debian image"

    def test_user_is_numeric(self, path: Path) -> None:
        users = [(n, a) for n, k, a in instructions(path) if k == "USER"]
        assert users, "every Dockerfile drops root"
        for number, value in users:
            assert re.fullmatch(r"\d+(:\d+)?", value), f"line {number}: USER {value} is not numeric"
            assert not value.startswith("0"), f"line {number}: USER {value} is root"

    def test_each_numeric_user_is_the_uid_its_stage_created(self, path: Path) -> None:
        # `USER 1001` is only meaningful if that uid is the account the same stage made with --uid.
        stage_uids: set[str] = set()
        for number, keyword, arguments in instructions(path):
            if keyword == "FROM":
                stage_uids = set()
            elif keyword == "RUN":
                for command in re.finditer(r"\b(?:useradd|adduser)\b([^&|;]*)", arguments):
                    stage_uids.update(re.findall(r"--uid\s+(\d+)", command.group(1)))
            elif keyword == "USER":
                uid = arguments.split(":")[0]
                assert uid in stage_uids, (
                    f"line {number}: USER {arguments} is not the --uid of a useradd/adduser in the same stage "
                    f"(found {sorted(stage_uids) or 'none'})"
                )

    def test_cmd_entrypoint_and_healthcheck_use_the_exec_form(self, path: Path) -> None:
        for number, keyword, arguments in instructions(path):
            if keyword in {"CMD", "ENTRYPOINT"}:
                command = arguments
            elif keyword == "HEALTHCHECK":
                if arguments.upper().startswith("NONE"):
                    continue
                command = re.sub(r"^(?:--[\w-]+=\S+\s+)*CMD\s+", "", arguments)
            else:
                continue
            assert command.startswith("[") and command.endswith("]"), (
                f"line {number}: {keyword} is in shell form"
            )
            assert command.count('"') >= 2, (
                f"line {number}: {keyword} must use double quotes (JSON)"
            )

    def test_a_pipe_in_a_run_instruction_has_pipefail(self, path: Path) -> None:
        pipefail_shell = False
        for number, keyword, arguments in instructions(path):
            if keyword == "FROM":
                pipefail_shell = False
            elif keyword == "SHELL":
                pipefail_shell = "pipefail" in arguments
            elif keyword == "RUN" and re.search(r"(?<!\|)\|(?!\|)", arguments):
                assert pipefail_shell or "pipefail" in arguments, (
                    f"line {number}: RUN has a pipe without pipefail"
                )

    def test_every_shipped_stage_applies_the_distribution_security_updates(
        self, path: Path
    ) -> None:
        # T-741: the stages that reach Docker Hub run `apt-get upgrade` in a RUN of their own
        # stage, after an `apt-get update` where apt is used. The stage list is exact, so a renamed or new
        # shipped stage must be added here with the upgrade in place.
        expected = SHIPPED_STAGES[path.relative_to(REPO_ROOT).as_posix()]
        stages: dict[str, list[tuple[int, str]]] = {}
        declared: dict[str, int] = {}  # stage -> line of its `ARG PUBLISH_CACHE_BUST`
        current = ""
        for number, keyword, arguments in instructions(path):
            if keyword == "FROM":
                parts = arguments.split()
                current = parts[2] if len(parts) >= 3 and parts[1].upper() == "AS" else ""
                stages.setdefault(current, [])
            elif keyword == "RUN" and current:
                stages[current].append((number, arguments))
            elif (
                keyword == "ARG"
                and current
                and arguments.split("=")[0].strip() == "PUBLISH_CACHE_BUST"
            ):
                declared[current] = number
        missing = expected - set(stages)
        assert not missing, f"shipped stage(s) not found as a named FROM: {sorted(missing)}"
        for stage in sorted(expected):
            upgrades = [(n, a) for n, a in stages[stage] if SECURITY_UPGRADE.search(a)]
            assert upgrades, f"stage {stage} has no apt-get upgrade in any RUN"
            for number, arguments in upgrades:
                # The publish workflow builds with the Actions cache, so a rebuild of the same commit would reuse
                # an older upgrade layer after a newer security upload reached the mirrors. PUBLISH_CACHE_BUST is
                # a per-run value; naming it in the command changes the layer's cache key on every run. An ARG
                # declared but not used in the command would not do that.
                assert stage in declared and declared[stage] < number, (
                    f"line {number}: the upgrade RUN has no `ARG PUBLISH_CACHE_BUST` earlier in stage {stage}"
                )
                assert "${PUBLISH_CACHE_BUST}" in arguments, (
                    f"line {number}: the upgrade RUN does not name PUBLISH_CACHE_BUST, so its cache key never changes"
                )
                if "apt-get" in arguments:
                    assert arguments.index(" update") < arguments.index(" upgrade"), (
                        f"line {number}: apt-get upgrade runs without apt-get update before it in the same RUN"
                    )
                    # The apt doing the upgrade is still the base image's. While that apt is below 3.0.4 it has
                    # CVE-2026-109518, whose exploit needs a download retry, so the update and the upgrade both
                    # run with retries off (a mirror hiccup fails the build instead of retrying).
                    assert "apt-get -o Acquire::Retries=0 update --error-on=any" in arguments, (
                        f"line {number}: the apt-get update before the upgrade runs with retries on, or can succeed"
                        " with a warning when an index (trixie-security) cannot be fetched (missing --error-on=any)"
                    )
                    assert "apt-get -o Acquire::Retries=0 upgrade" in arguments, (
                        f"line {number}: apt-get upgrade runs with retries on"
                    )
                    # The install in the same RUN keeps retries off too: if the upgrade had nothing to do, the apt
                    # installing the packages is still the base's.
                    assert "apt-get install" not in arguments, (
                        f"line {number}: an apt-get install after the upgrade runs with retries on"
                    )
                    assert "rm -rf /var/lib/apt/lists/*" in arguments, (
                        f"line {number}: the apt lists are left in the layer"
                    )

    def test_every_apt_get_runs_with_retries_off(self, path: Path) -> None:
        # CVE-2026-109518 (apt below 3.0.4) needs a download retry to slip an unverified package in, and a stage
        # that never ships can still hand files to one that does (drawio-webapp's checkout writes what the runner
        # copies). So every apt-get in every stage runs with retries off, and every update refuses to carry on
        # past an index it could not fetch.
        for number, keyword, arguments in instructions(path):
            if keyword != "RUN":
                continue
            for match in re.finditer(r"apt-get\s+(?!-o Acquire::Retries=0\s)(\S+)", arguments):
                raise AssertionError(
                    f"line {number}: `apt-get {match.group(1)}` runs with download retries on"
                )
            assert not re.search(
                r"apt-get -o Acquire::Retries=0 update(?! --error-on=any)", arguments
            ), f"line {number}: apt-get update can succeed with an index it could not fetch"

    def test_the_shipped_web_stages_install_no_packages(self, path: Path) -> None:
        # The web runner and migrator take only the base image and its security updates; everything else they
        # hold is copied from a build stage. An install there would add packages (and scanner surface) to a
        # shipped image without anything else noticing.
        if path.relative_to(REPO_ROOT).as_posix() != "apps/network-assessment-web/Dockerfile":
            return
        current = ""
        for number, keyword, arguments in instructions(path):
            if keyword == "FROM":
                parts = arguments.split()
                current = parts[2] if len(parts) >= 3 and parts[1].upper() == "AS" else ""
            elif keyword == "RUN" and current in {"runner", "migrator"}:
                assert not re.search(r"apt-get(?:\s+-o\s+\S+)*\s+install\b", arguments), (
                    f"line {number}: stage {current} installs a package"
                )

    def test_inline_hadolint_pragmas_are_the_approved_ones_with_a_reason(self, path: Path) -> None:
        lines = path.read_text(encoding="utf-8").splitlines()
        relative = path.relative_to(REPO_ROOT).as_posix()
        for index, line in enumerate(lines):
            match = re.match(r"\s*#\s*hadolint\s+ignore=([\w,]+)", line)
            if not match:
                continue
            for rule in match.group(1).split(","):
                assert (relative, rule) in APPROVED_INLINE_PRAGMAS, (
                    f"{relative}:{index + 1} ignores {rule}"
                )
            assert index > 0 and lines[index - 1].lstrip().startswith("#"), (
                "an inline ignore needs a reason above it"
            )


# --- three base-image findings with no Debian fix (scripts/ci/check_unfixed_base_findings.sh) ---
#
# CVE-2026-119586 (sqlite3 program), CVE-2026-91094 (dpkg-source) and CVE-2026-146838 (a yi_US, CP1255 or CP1258
# locale) are HIGH findings in the Debian 13 base that Debian will not fix there. Scout (only-fixed) and Trivy
# (--ignore-unfixed) never show them, so every shipped image is run through the script that proves it has none of
# the three, where that image is built: 300 on every pull request (CLI, migrator, web runner, on local tags with
# CHECK_PULL_NEVER=1) and 200 before signing (all four pushed digests, and the only place the API image is built).
# The tests below fail when a call disappears, and run the script against a stand-in `docker` to show each check
# fails when it should; the mutation test proves those cases bite. The script is byte-identical in the
# MigrateOrchestrator App and AddOn, whose tests/security/unreachable-findings.test.mjs runs the same cases.

UNFIXED_SCRIPT = REPO_ROOT / "scripts" / "ci" / "check_unfixed_base_findings.sh"
UNFIXED_CALL = "bash scripts/ci/check_unfixed_base_findings.sh"
WORKFLOW_200 = WORKFLOWS_DIR / "200-build-images.yml"
ALL_CVES = ("CVE-2026-119586", "CVE-2026-91094", "CVE-2026-146838")


def _steps(path: Path, job: str) -> list[dict]:
    return yaml.safe_load(path.read_text(encoding="utf-8"))["jobs"][job]["steps"]


def _unfixed_step(steps: list[dict]) -> tuple[int, dict]:
    found = [(i, s) for i, s in enumerate(steps) if UNFIXED_CALL in s.get("run", "")]
    assert len(found) == 1, f"expected one step that runs {UNFIXED_CALL}, found {len(found)}"
    index, step = found[0]
    assert "continue-on-error" not in step, "the check may not fail quietly"
    assert "if" not in step, "the check runs whenever the job runs"
    return index, step


@pytest.mark.parametrize(
    ("job", "images", "after"),
    [
        (
            "docker-build",
            ["network-assessment:ci-test"],
            "docker build -t network-assessment:ci-test .",
        ),
        (
            "image-scan",
            ["network-assessment-scan-migrator:ci", "network-assessment-scan-runner:ci"],
            "docker build --target runner",
        ),
    ],
)
def test_300_checks_the_unfixed_base_findings_in_each_image_it_builds(
    job: str, images: list[str], after: str
) -> None:
    steps = _steps(WORKFLOW_300, job)
    index, step = _unfixed_step(steps)
    run = step["run"]
    for image in images:
        assert image in run, f"{job}: the check does not run against {image}"
    assert step.get("env", {}).get("CHECK_PULL_NEVER") == "1", (
        f'{job}: the images are local tags, so the check must not pull (CHECK_PULL_NEVER: "1")'
    )
    built = next(i for i, s in enumerate(steps) if after in s.get("run", ""))
    assert built < index, f"{job}: the check runs before the image is built"


def test_200_checks_the_unfixed_base_findings_before_scout_and_signing() -> None:
    steps = _steps(WORKFLOW_200, "build-images")
    index, step = _unfixed_step(steps)
    assert step["env"]["DIGEST"] == "${{ steps.build.outputs.digest }}"
    assert "CHECK_PULL_NEVER" not in step["env"], "a pushed digest must be pulled"
    assert '"docker.io/${DOCKERHUB_NAMESPACE}/${IMAGE_REPOSITORY}@${DIGEST}"' in step["run"]
    names = [s.get("name", "") for s in steps]
    build = names.index("Build and push ${{ matrix.name }} image by digest")
    scout = next(i for i, n in enumerate(names) if n.startswith("Docker Scout"))
    sign = next(i for i, n in enumerate(names) if n.startswith("Sign and attest"))
    assert build < index < scout < sign, "CLI/API: build, then this check, then Scout, then signing"


def test_200_checks_the_unfixed_base_findings_in_web_and_migrator_before_signing() -> None:
    steps = _steps(WORKFLOW_200, "build-web")
    index, step = _unfixed_step(steps)
    assert step["env"]["DIGEST_WEB"] == "${{ steps.build_web.outputs.digest }}"
    assert step["env"]["DIGEST_MIGRATOR"] == "${{ steps.build_migrator.outputs.digest }}"
    assert "CHECK_PULL_NEVER" not in step["env"], "a pushed digest must be pulled"
    for variable in ("DIGEST_WEB", "DIGEST_MIGRATOR"):
        assert (
            f'"docker.io/${{DOCKERHUB_NAMESPACE}}/${{IMAGE_REPOSITORY}}@${{{variable}}}"'
            in step["run"]
        )
    names = [s.get("name", "") for s in steps]
    migrator = names.index("Build and push Migrator image by digest")
    sign = names.index("Sign and attest Web and Migrator images")
    assert migrator < index < sign, "Web and Migrator: both built, then this check, then signing"


def test_200_path_filter_leaves_the_unfixed_base_findings_script_out_on_purpose() -> None:
    paths = yaml.safe_load(WORKFLOW_200.read_text(encoding="utf-8"))[True]["push"]["paths"]
    assert "scripts/ci/check_unfixed_base_findings.sh" not in paths
    text = WORKFLOW_200.read_text(encoding="utf-8")
    assert "# scripts/ci/check_unfixed_base_findings.sh is left out on purpose" in text


# A stand-in for `docker run [options] --entrypoint sh <image> -c '<probe>'`. The image name picks a directory under
# FAKE_IMAGES: its bin/ is the whole PATH the probe sees, its env file holds the image's ENV lines, a drop file lists
# output lines to swallow (a run cut short), and an exit file overrides docker's exit code (a container killed after
# it printed, exit 137). A name with no directory fails like an image that is not there. Every call is logged.
FAKE_DOCKER = r"""#!/usr/bin/env bash
all="$*"
printf '%s -c\n' "${all%% -c *}" >> "$FAKE_DOCKER_LOG"
[ "${1:-}" = run ] || { echo "fake docker: unexpected command: $*" >&2; exit 99; }
shift
while [ "$#" -gt 0 ]; do
  case "$1" in
    --rm) shift ;;
    --network|--cap-drop|--security-opt|--pull) shift 2 ;;
    --entrypoint) [ "${2:-}" = sh ] || { echo "fake docker: entrypoint is not sh" >&2; exit 99; }; shift 2 ;;
    -*) echo "fake docker: unknown option $1" >&2; exit 99 ;;
    *) break ;;
  esac
done
image=$1
[ "${2:-}" = -c ] || { echo "fake docker: expected -c" >&2; exit 99; }
dir=$FAKE_IMAGES/$image
[ -d "$dir" ] || { echo "Unable to find image '$image'" >&2; exit 125; }
out=$(env -i PATH="$dir/bin" $(cat "$dir/env" 2>/dev/null) /bin/sh -c "$3")
status=$?
if [ -f "$dir/drop" ]; then out=$(printf '%s\n' "$out" | grep -vxF -f "$dir/drop"); fi
printf '%s\n' "$out"
if [ -f "$dir/exit" ]; then exit "$(cat "$dir/exit")"; fi
exit "$status"
"""

NOT_INSTALLED = 'echo "dpkg-query: no packages found matching $3" >&2; exit 1'
CLEAN = {"locale": r"printf 'C\nC.utf8\nPOSIX\n'", "dpkg-query": NOT_INSTALLED}


def _installed(package: str, status: str = "installed") -> str:
    return f'if [ "$3" = {package} ]; then printf {status}; exit 0; fi; {NOT_INSTALLED}'


def _fake_image(
    root: Path,
    name: str,
    programs: dict[str, str],
    env: str = "",
    grep: bool = True,
    drop: str = "",
    exit_code: int | None = None,
) -> None:
    bin_dir = root / name / "bin"
    bin_dir.mkdir(parents=True)
    if grep:
        real_grep = shutil.which("grep")
        assert real_grep, "grep is not available"
        (bin_dir / "grep").symlink_to(real_grep)
    for program, body in programs.items():
        path = bin_dir / program
        path.write_text(f"#!/bin/sh\n{body}\n", encoding="utf-8")
        path.chmod(0o755)
    (root / name / "env").write_text(env, encoding="utf-8")
    if drop:
        (root / name / "drop").write_text(drop + "\n", encoding="utf-8")
    if exit_code is not None:
        (root / name / "exit").write_text(str(exit_code), encoding="utf-8")


class _Harness:
    def __init__(self, tmp_path: Path) -> None:
        bash = shutil.which("bash")
        if bash is None:
            pytest.skip("bash is not available")
        self.bash = bash
        tools = tmp_path / "tools"
        tools.mkdir()
        (tools / "docker").write_text(FAKE_DOCKER, encoding="utf-8")
        (tools / "docker").chmod(0o755)
        self.images = tmp_path / "images"
        self.images.mkdir()
        self.log = tmp_path / "docker.log"
        self.environment = {
            "PATH": f"{tools}:/usr/bin:/bin",
            "FAKE_IMAGES": str(self.images),
            "FAKE_DOCKER_LOG": str(self.log),
        }
        _fake_image(self.images, "clean", CLEAN)

    def run(
        self, *names: str, script: Path = UNFIXED_SCRIPT, **env: str
    ) -> subprocess.CompletedProcess:
        return subprocess.run(
            [self.bash, str(script), *names],
            capture_output=True,
            text=True,
            env={**self.environment, **env},
            timeout=60,
            check=False,
        )


# Each case: how the fake image differs from a clean one, and the CVEs every ::error:: line may name.
FINDING_CASES = {
    "sqlite3 program": ({"programs": {**CLEAN, "sqlite3": "exit 0"}}, {"CVE-2026-119586"}),
    "sqlite3 package": (
        {"programs": {**CLEAN, "dpkg-query": _installed("sqlite3")}},
        {"CVE-2026-119586"},
    ),
    "dpkg-source program": ({"programs": {**CLEAN, "dpkg-source": "exit 0"}}, {"CVE-2026-91094"}),
    "dpkg-dev package": (
        {"programs": {**CLEAN, "dpkg-query": _installed("dpkg-dev")}},
        {"CVE-2026-91094"},
    ),
    "dpkg-dev unpacked only": (
        {"programs": {**CLEAN, "dpkg-query": _installed("dpkg-dev", "unpacked")}},
        {"CVE-2026-91094"},
    ),
    "yi_US in locale -a": (
        {"programs": {**CLEAN, "locale": r"printf 'C\nyi_US.cp1255\n'"}},
        {"CVE-2026-146838"},
    ),
    "CP1258 in locale -a": (
        {"programs": {**CLEAN, "locale": r"printf 'C\nvi_VN.CP1258\n'"}},
        {"CVE-2026-146838"},
    ),
    "LANG names yi_US": ({"programs": CLEAN, "env": "LANG=yi_US.UTF-8"}, {"CVE-2026-146838"}),
    "LC_ALL names CP1258": ({"programs": CLEAN, "env": "LC_ALL=vi_VN.cp1258"}, {"CVE-2026-146838"}),
    "LC_CTYPE names CP1255": (
        {"programs": CLEAN, "env": "LC_CTYPE=he_IL.cp1255"},
        {"CVE-2026-146838"},
    ),
    "locale -a fails": ({"programs": {**CLEAN, "locale": "exit 1"}}, {"CVE-2026-146838"}),
    "no locale program": ({"programs": {"dpkg-query": NOT_INSTALLED}}, {"CVE-2026-146838"}),
    "no grep": ({"programs": CLEAN, "grep": False}, {"CVE-2026-146838"}),
    "no dpkg-query": (
        {"programs": {"locale": CLEAN["locale"]}},
        {"CVE-2026-119586", "CVE-2026-91094"},
    ),
    "dpkg-query fails": (
        {"programs": {**CLEAN, "dpkg-query": "exit 2"}},
        {"CVE-2026-119586", "CVE-2026-91094"},
    ),
    "one answer missing": (
        {"programs": CLEAN, "drop": "sqlite3-package absent"},
        {"CVE-2026-119586"},
    ),
    "no PROBES-DONE": ({"programs": CLEAN, "drop": "PROBES-DONE"}, set(ALL_CVES)),
    "killed after it printed": ({"programs": CLEAN, "exit_code": 137}, set(ALL_CVES)),
}


@pytest.mark.parametrize("case", sorted(FINDING_CASES))
def test_the_unfixed_base_findings_script_fails_on_each_finding(tmp_path: Path, case: str) -> None:
    setup, cves = FINDING_CASES[case]
    harness = _Harness(tmp_path)
    _fake_image(harness.images, "bad", **setup)
    clean = harness.run("clean")
    assert clean.returncode == 0, (clean.stdout, clean.stderr)
    assert "::error::" not in clean.stdout
    bad = harness.run("clean", "bad")
    assert bad.returncode == 1, (bad.stdout, bad.stderr)
    errors = [line for line in bad.stdout.splitlines() if line.startswith("::error::")]
    assert errors, bad.stdout
    for line in errors:
        assert " bad" in line, line
        named = {cve for cve in ALL_CVES if cve in line}
        assert named and named <= cves, line
    assert {cve for cve in ALL_CVES if cve in bad.stdout} == cves, bad.stdout


def test_the_unfixed_base_findings_script_passes_a_package_left_only_as_config_files(
    tmp_path: Path,
) -> None:
    harness = _Harness(tmp_path)
    _fake_image(
        harness.images, "removed", {**CLEAN, "dpkg-query": _installed("dpkg-dev", "config-files")}
    )
    result = harness.run("removed")
    assert result.returncode == 0, (result.stdout, result.stderr)


def test_the_unfixed_base_findings_script_runs_each_image_once_with_its_hardening(
    tmp_path: Path,
) -> None:
    harness = _Harness(tmp_path)
    harness.run("clean", "clean")
    calls = harness.log.read_text(encoding="utf-8").splitlines()
    assert len(calls) == 2, calls
    for call in calls:
        assert call.startswith(
            "run --rm --network none --cap-drop ALL --security-opt no-new-privileges "
        )
        assert "--pull" not in call
        assert call.endswith(" --entrypoint sh clean -c"), call
    harness.log.unlink()
    harness.run("clean", CHECK_PULL_NEVER="1")
    (call,) = harness.log.read_text(encoding="utf-8").splitlines()
    assert call.endswith(" --pull never --entrypoint sh clean -c"), call


def test_the_unfixed_base_findings_script_refuses_bad_arguments(tmp_path: Path) -> None:
    harness = _Harness(tmp_path)
    missing = harness.run("missing")
    assert missing.returncode == 1
    assert "::error::docker run failed for missing (exit 125)" in missing.stdout
    harness.log.unlink()
    assert harness.run().returncode == 2
    for name in ("-v/:/host", "--privileged", ""):
        refused = harness.run("clean", name)
        assert refused.returncode == 2, (name, refused.stdout, refused.stderr)
        assert not harness.log.exists(), "docker was called although an argument was refused"


# Each mutant breaks one guard of the script; the case it names must then pass (or, for the argument check, reach
# docker), which proves the case above really depends on that guard.
MUTANTS = [
    ('if [ "$done_seen" -ne 1 ]; then', "if false; then", "no PROBES-DONE"),
    ('if [ "$status" -ne 0 ]; then', "if false; then", "killed after it printed"),
    (
        'case "${answer[$name]:-missing}" in',
        'case "${answer[$name]:-absent}" in',
        "one answer missing",
    ),
    (
        'if ! command -v dpkg-query >/dev/null 2>&1; then say "$p-package" error; continue; fi',
        'if ! command -v dpkg-query >/dev/null 2>&1; then say "$p-package" absent; continue; fi',
        "no dpkg-query",
    ),
    ("elif ! l=$(locale -a); then", "elif ! l=$(locale -a) && false; then", "locale -a fails"),
    ("*[Cc][Pp]125[58]*) found=present", "*[Cc][Pp]1255*) found=present", "LC_ALL names CP1258"),
    ("grep -qiE 'yi_us|cp125[58]'", "grep -qiE 'yi_us|cp1255'", "CP1258 in locale -a"),
    ("if command -v sqlite3 >/dev/null", "if false >/dev/null", "sqlite3 program"),
    ("if command -v dpkg-source >/dev/null", "if false >/dev/null", "dpkg-source program"),
]


@pytest.mark.parametrize(("original", "replacement", "case"), MUTANTS, ids=[m[2] for m in MUTANTS])
def test_the_unfixed_base_findings_cases_bite(
    tmp_path: Path, original: str, replacement: str, case: str
) -> None:
    text = UNFIXED_SCRIPT.read_text(encoding="utf-8")
    assert text.count(original) == 1, f"the mutation target {original!r} is in the script once"
    mutant = tmp_path / "mutant.sh"
    mutant.write_text(text.replace(original, replacement), encoding="utf-8")
    harness = _Harness(tmp_path)
    setup, _ = FINDING_CASES[case]
    _fake_image(harness.images, "bad", **setup)
    assert harness.run("bad").returncode == 1, "the real script fails this case"
    assert harness.run("bad", script=mutant).returncode == 0, (
        f"with {original!r} broken, {case} passes"
    )


def test_the_unfixed_base_findings_argument_and_pull_guards_bite(tmp_path: Path) -> None:
    text = UNFIXED_SCRIPT.read_text(encoding="utf-8")
    harness = _Harness(tmp_path)
    for original in ('"" | -*)', "run+=(--pull never)"):
        assert text.count(original) == 1, original
    no_dash = tmp_path / "no-dash.sh"
    no_dash.write_text(text.replace('"" | -*)', '"")'), encoding="utf-8")
    assert harness.run("-v/:/host", script=no_dash).returncode != 2
    assert harness.log.exists(), "without the guard the option reaches docker"
    harness.log.unlink()
    no_pull = tmp_path / "no-pull.sh"
    no_pull.write_text(text.replace("run+=(--pull never)", ":"), encoding="utf-8")
    harness.run("clean", script=no_pull, CHECK_PULL_NEVER="1")
    assert "--pull never" not in harness.log.read_text(encoding="utf-8")
