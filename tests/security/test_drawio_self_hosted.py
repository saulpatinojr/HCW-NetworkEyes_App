"""The diagram editor is served by this deployment: customer topology never goes to a public draw.io host.

``REVIEW.md`` R-019 / issue NE-9. The editor on the Diagram page is the draw.io web app, fetched at image build
(stage ``drawio-webapp`` of ``apps/network-assessment-web/Dockerfile``) and served under ``/drawio/`` with a Content-Security-Policy
that lets it talk to nothing but this origin and runs it in a sandbox. These checks keep that from coming back:

* ``TestTheEditorIsPinned`` — the editor is pinned by version, tag commit and sha256 at the top of the Dockerfile; the
  files come from the pinned commit of jgraph/drawio's tagged source (``src/main/webapp`` only), the commit and the
  checksum are both verified before the files move to ``/out``, in one ``&&`` chain; the trim fails closed (the server
  side and the service worker are deleted and checked to be gone), the files are read-only, the licence travels with
  them, and the runner records the version and commit in image labels.
* ``TestTheChecksumScript`` — ``scripts/drawio-webapp-sha256.sh`` gives the same value as an independent Python
  version, and refuses a symbolic link or an empty folder.
* ``TestOneVersionOnEveryImage`` — the CLI and API images install the draw.io desktop app at the same version as the
  web image's editor (owner instruction 2026-12-21), from one checksummed drawio-desktop ``.deb``.
* ``TestTheWeeklyPinCheck`` — the scheduled workflow that reads all three pins, fails when they differ, checks the
  desktop ``.deb``, accepts a pin ahead of jgraph's stable channel, reminds the owner when the pin is behind, and hands
  over the five new values.
* ``TestNoLiveFileNamesAPublicDrawioHost`` — no code, configuration, test or workflow file names a public draw.io,
  diagrams.net or drawio.com host. The only thing not read is the vendored editor itself (``public/drawio``), which
  is third-party code. The web tier has the same check in ``apps/network-assessment-web/lib/drawio-embed.test.ts``, next to the CSP,
  sandbox, header and embed-URL assertions.
* ``TestTheWebCspFramesOnlyThisOrigin`` — the application's own CSP has no draw.io host in ``frame-src`` or anywhere.

All of them are static reads of files. They do not prove what the running image serves; the vitest suite covers the
headers and a browser run against the built image is the proof that the editor loads and stays sandboxed
(``CHANGELOG.md``).
"""

from __future__ import annotations

import hashlib
import os
import re
import shutil
import subprocess
from pathlib import Path

import pytest
import yaml

REPO_ROOT = Path(__file__).resolve().parents[2]
THIS_FILE = Path(__file__).resolve()
DOCKERFILE = REPO_ROOT / "apps" / "network-assessment-web" / "Dockerfile"
#: The two images that install the draw.io desktop app (for headless diagram export) from a drawio-desktop .deb.
DESKTOP_DOCKERFILES = (
    REPO_ROOT / "Dockerfile",
    REPO_ROOT / "apps" / "network-assessment-api" / "Dockerfile",
)
MIDDLEWARE = REPO_ROOT / "apps" / "network-assessment-web" / "middleware.ts"
WORKFLOW = REPO_ROOT / ".github" / "workflows" / "380-drawio-pin-check.yml"
CHECKSUM_SCRIPT = (
    REPO_ROOT / "apps" / "network-assessment-web" / "scripts" / "drawio-webapp-sha256.sh"
)

#: A URL, or a well-known bare host such as ``embed.<domain>``, under draw.io's, diagrams.net's or drawio.com's
#: domains. The product name written as prose ("the draw.io editor") is not a host and does not match.
PUBLIC_HOST = re.compile(
    r"(?://|\b(?:embed|viewer|app|www|icons|log|test)\.)(?:[a-z0-9-]+\.)*"
    r"(?:diagrams\.net|draw\.io|drawio\.com)(?![a-z0-9-])",
    re.IGNORECASE,
)

#: Where code, configuration and tests live. Documentation and history (markdown) are not scanned: they may name a
#: host to explain it.
SCANNED_ROOTS = ("apps", "network_assessment", "packages", "scripts", ".github", "infra", "tests")
SCANNED_FILES = ("Dockerfile", "docker-compose.yml", "pyproject.toml", ".env.example")
SKIPPED_DIRECTORIES = frozenset(
    {"node_modules", ".next", "__pycache__", ".ruff_cache", ".pytest_cache", ".mypy_cache", ".venv"}
)
#: The vendored editor (fetched at image build, git-ignored) names its own hosts; skipped at this path and nowhere else.
VENDORED_EDITOR = "apps/network-assessment-web/public/drawio"
#: The guards themselves spell hosts out to prove their matchers.
GUARD_FILES = frozenset({"apps/network-assessment-web/lib/drawio-embed.test.ts"})
MAX_BYTES = 2_000_000

VERSION = re.compile(r"^\d+\.\d+\.\d+$")
SHA256 = re.compile(r"^[0-9a-f]{64}$")
COMMIT = re.compile(r"^[0-9a-f]{40}$")
#: The three pins at the top of the Dockerfile, with the shape each must have.
PINS = {"DRAWIO_WEBAPP_VERSION": VERSION, "DRAWIO_COMMIT": COMMIT, "DRAWIO_SOURCE_SHA256": SHA256}
#: The two pins of each desktop image's drawio-fetch stage.
DESKTOP_PINS = {"DRAWIO_VERSION": VERSION, "DRAWIO_SHA256": SHA256}


def _dockerfile() -> str:
    return DOCKERFILE.read_text(encoding="utf-8")


def _stage(text: str, name: str) -> str:
    """The instructions of one build stage, from its FROM line to the next FROM."""
    match = re.search(
        rf"^FROM\s+\S+\s+AS\s+{re.escape(name)}\s*$(.*?)(?=^FROM\s|\Z)",
        text,
        re.MULTILINE | re.DOTALL,
    )
    assert match, f"no stage named {name}"
    return match.group(1)


def _pin(text: str, name: str) -> str:
    """The value of the one ``ARG name=value`` line of a Dockerfile."""
    values = re.findall(rf"^ARG {name}=(\S+)\s*$", text, re.MULTILINE)
    assert len(values) == 1, f"expected one 'ARG {name}=' line, found {len(values)}"
    return values[0]


def _runs(stage: str) -> list[str]:
    """Each RUN instruction of a stage as one line: backslash continuations joined, comments dropped."""
    lines = [line for line in stage.splitlines() if not line.lstrip().startswith("#")]
    joined = re.sub(r"\\\s*\n\s*", " ", "\n".join(lines) + "\n")
    return [line.strip()[4:].strip() for line in joined.splitlines() if line.startswith("RUN ")]


def _run_containing(stage: str, needle: str) -> str:
    matches = [run for run in _runs(stage) if needle in run]
    assert len(matches) == 1, f"expected exactly one RUN with {needle!r}, found {len(matches)}"
    return matches[0]


def _scanned_files() -> list[Path]:
    files: list[Path] = [REPO_ROOT / name for name in SCANNED_FILES if (REPO_ROOT / name).is_file()]
    for root in SCANNED_ROOTS:
        base = REPO_ROOT / root
        for directory, subdirectories, names in os.walk(base):
            here = Path(directory).relative_to(REPO_ROOT).as_posix()
            subdirectories[:] = sorted(
                d
                for d in subdirectories
                if d not in SKIPPED_DIRECTORIES and f"{here}/{d}" != VENDORED_EDITOR
            )
            for filename in sorted(names):
                path = Path(directory) / filename
                relative = path.relative_to(REPO_ROOT).as_posix()
                if (
                    relative in GUARD_FILES
                    or path.resolve() == THIS_FILE
                    or path.stat().st_size > MAX_BYTES
                ):
                    continue
                files.append(path)
    return files


class TestTheEditorIsPinned:
    def test_the_pin_is_a_version_a_commit_and_a_sha256_declared_before_the_first_stage(self):
        text = _dockerfile()
        head = text[: re.search(r"^FROM\s", text, re.MULTILINE).start()]
        for name, shape in PINS.items():
            value = re.search(rf"^ARG {name}=(\S+)\s*$", head, re.MULTILINE)
            assert value and shape.fullmatch(value.group(1)), f"{name} is missing or malformed"
            assert len(re.findall(rf"^ARG {name}=", text, re.MULTILINE)) == 1, name

    def test_the_release_asset_pin_is_gone(self):
        # Releases carry no draw.war after 33.0.2 (REVIEW.md R-019); the old pin must not linger next to the new ones.
        text = _dockerfile()
        assert "DRAWIO_WEBAPP_SHA256" not in text
        assert "draw.war" not in "\n".join(_runs(_stage(text, "drawio-webapp")))

    def test_the_stage_and_the_runner_take_the_pin_from_the_top_without_redefining_it(self):
        stage = _stage(_dockerfile(), "drawio-webapp")
        for name in PINS:
            assert re.search(rf"^ARG {name}\s*$", stage, re.MULTILINE), name
        runner = _stage(_dockerfile(), "runner")
        for name in ("DRAWIO_WEBAPP_VERSION", "DRAWIO_COMMIT"):
            assert re.search(rf"^ARG {name}\s*$", runner, re.MULTILINE), name

    def test_the_source_is_the_pinned_commit_of_jgraphs_repository(self):
        run = _run_containing(_stage(_dockerfile(), "drawio-webapp"), "git -C /src fetch")
        steps = [step.strip() for step in run.split("&&")]
        fetch = next(s for s in steps if " fetch " in s)
        assert "https://github.com/jgraph/drawio.git" in fetch
        assert fetch.endswith('"${DRAWIO_COMMIT}"'), (
            "the fetch must ask for the pinned commit, not a branch or tag"
        )
        assert "--depth 1" in fetch and "--filter=blob:none" in fetch
        assert "git -C /src sparse-checkout set --no-cone /src/main/webapp/" in steps

    def test_the_commit_and_the_checksum_are_verified_before_the_files_move_in_one_and_chain(self):
        stage = _stage(_dockerfile(), "drawio-webapp")
        assert "COPY scripts/drawio-webapp-sha256.sh /usr/local/bin/drawio-webapp-sha256" in stage
        run = _run_containing(stage, "DRAWIO_SOURCE_SHA256")
        steps = [step.strip() for step in run.split("&&")]

        def at(predicate) -> int:
            return next(i for i, s in enumerate(steps) if predicate(s))

        positions = {
            "fetch": at(lambda s: " fetch " in s),
            "commit": at(
                lambda s: s == 'test "$(git -C /src rev-parse FETCH_HEAD)" = "${DRAWIO_COMMIT}"'
            ),
            "checkout": at(lambda s: " checkout " in s and "FETCH_HEAD" in s),
            "checksum": at(
                lambda s: (
                    s
                    == 'test "$(drawio-webapp-sha256 /src/src/main/webapp)" = "${DRAWIO_SOURCE_SHA256}"'
                )
            ),
            "move": at(lambda s: s == "mv /src/src/main/webapp /out"),
        }
        order = ["fetch", "commit", "checkout", "checksum", "move"]
        assert [positions[k] for k in order] == sorted(positions.values()), positions
        # `;` or `||` would let the build carry on after a failed check.
        assert ";" not in run, "no `;` in the fetch and verify step"
        assert "||" not in run, "no `||` in the fetch and verify step"
        # pipefail is on for the stage, so a failure inside the checksum's pipes fails the build.
        assert 'SHELL ["/bin/bash", "-o", "pipefail", "-c"]' in stage

    def test_the_trim_fails_closed(self):
        run = _run_containing(_stage(_dockerfile(), "drawio-webapp"), "rm -rf WEB-INF")
        assert ";" not in run and "||" not in run, "no `;` or `||` in the trim step"
        steps = [step.strip() for step in run.split("&&")]
        # What must be deleted ...
        for gone in ("WEB-INF", "META-INF", "service-worker.js", "workbox-*.js"):
            assert any(s.startswith(("rm -rf", "rm -f")) and gone in s for s in steps), gone
        # ... is also checked to be gone, and what the editor needs is checked to be there.
        for absent in ("test ! -e WEB-INF", "test ! -e META-INF", "test ! -e service-worker.js"):
            assert absent in steps, absent
        assert any(s.startswith("test -z") and "workbox-" in s for s in steps)
        for needed in (
            "test -f index.html",
            "test -f js/app.min.js",
            "test -f resources/dia.txt",
            "test -f mxgraph/css/common.css",
        ):
            assert needed in steps, needed
        # The checks come last, after every deletion.
        last_delete = max(i for i, s in enumerate(steps) if s.startswith(("rm ", "find ")))
        first_check = min(i for i, s in enumerate(steps) if s.startswith("test "))
        assert last_delete < first_check

    def test_the_files_are_read_only_and_the_licence_travels_with_them(self):
        stage = _stage(_dockerfile(), "drawio-webapp")
        assert "COPY third-party/drawio/LICENSE /out/LICENSE" in stage
        run = _run_containing(stage, "chmod 444")
        assert "chmod 555" in run and "find /out -type f" in run and "find /out -type d" in run
        # The chmod comes after the licence is copied, so the licence is read-only too.
        assert stage.index("COPY third-party/drawio/LICENSE") < stage.index("chmod 444")
        licence = (
            REPO_ROOT / "apps" / "network-assessment-web" / "third-party" / "drawio" / "LICENSE"
        )
        assert "Apache License" in licence.read_text(encoding="utf-8")[:200]

    def test_the_runner_serves_the_editor_from_its_own_files_and_labels_the_version(self):
        runner = _stage(_dockerfile(), "runner")
        # No --chown: the files stay owned by root, so the app's user cannot chmod them back to writable (issue 358).
        assert "COPY --from=drawio-webapp /out ./app/public/drawio" in runner
        assert not re.search(r"COPY --from=drawio-webapp[^\n]*--chown", runner)
        assert 'io.github.saulpatinojr.drawio-webapp.version="${DRAWIO_WEBAPP_VERSION}"' in runner
        assert 'io.github.saulpatinojr.drawio-webapp.commit="${DRAWIO_COMMIT}"' in runner

    def test_the_downloaded_files_are_not_committed(self):
        ignored = (REPO_ROOT / ".gitignore").read_text(encoding="utf-8").splitlines()
        assert "apps/network-assessment-web/public/drawio/" in ignored
        dockerignore = (
            (REPO_ROOT / "apps" / "network-assessment-web" / ".dockerignore")
            .read_text(encoding="utf-8")
            .splitlines()
        )
        assert "public/drawio" in dockerignore


class TestOneVersionOnEveryImage:
    """The owner asked for one draw.io version on all three images (2026-12-21, REVIEW.md R-019)."""

    @pytest.mark.parametrize(
        "dockerfile", DESKTOP_DOCKERFILES, ids=lambda p: p.relative_to(REPO_ROOT).as_posix()
    )
    def test_the_desktop_pin_is_a_version_and_a_sha256_in_the_fetch_stage(self, dockerfile):
        text = dockerfile.read_text(encoding="utf-8")
        stage = _stage(text, "drawio-fetch")
        for name, shape in DESKTOP_PINS.items():
            value = _pin(text, name)
            assert shape.fullmatch(value), f"{name} is malformed in {dockerfile.name}"
            assert f"ARG {name}={value}" in stage, (
                f"{name} must be declared in the drawio-fetch stage"
            )

    @pytest.mark.parametrize(
        "dockerfile", DESKTOP_DOCKERFILES, ids=lambda p: p.relative_to(REPO_ROOT).as_posix()
    )
    def test_the_desktop_deb_is_the_pinned_release_checked_before_it_moves(self, dockerfile):
        run = _run_containing(
            _stage(dockerfile.read_text(encoding="utf-8"), "drawio-fetch"), "drawio.deb"
        )
        steps = [step.strip() for step in run.split("&&")]
        download = next(i for i, s in enumerate(steps) if s.startswith("curl "))
        assert (
            '"https://github.com/jgraph/drawio-desktop/releases/download/v${DRAWIO_VERSION}/'
            'drawio-amd64-${DRAWIO_VERSION}.deb"' in steps[download]
        )
        assert "-f" in steps[download].split()[1], "curl must fail on an HTTP error"
        check = steps.index('echo "${DRAWIO_SHA256}  /tmp/drawio.deb" | sha256sum -c -')
        assert download < check
        assert ";" not in run and "||" not in run

    def test_all_three_images_carry_the_same_version(self):
        web = _pin(_dockerfile(), "DRAWIO_WEBAPP_VERSION")
        desktop = {
            path.relative_to(REPO_ROOT).as_posix(): _pin(
                path.read_text(encoding="utf-8"), "DRAWIO_VERSION"
            )
            for path in DESKTOP_DOCKERFILES
        }
        assert set(desktop.values()) == {web}, (
            f"the web image pins draw.io {web}, the desktop images pin {desktop}: move them together"
        )

    def test_both_desktop_images_install_the_same_deb(self):
        shas = {
            _pin(path.read_text(encoding="utf-8"), "DRAWIO_SHA256") for path in DESKTOP_DOCKERFILES
        }
        assert len(shas) == 1, shas


def _python_tree_sha256(root: Path) -> str:
    """The checksum the script makes, written again in Python: sha256 of each file, listed as `<hex>  ./<path>`,
    sorted by path bytes, then the sha256 of that list."""
    rows = sorted(
        (
            ("./" + path.relative_to(root).as_posix()).encode(),
            hashlib.sha256(path.read_bytes()).hexdigest(),
        )
        for path in root.rglob("*")
        if path.is_file()
    )
    listing = b"".join(digest.encode() + b"  " + name + b"\n" for name, digest in rows)
    return hashlib.sha256(listing).hexdigest()


def _script(folder: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["bash", str(CHECKSUM_SCRIPT), str(folder)],
        capture_output=True,
        text=True,
        check=False,
        env={"PATH": os.environ.get("PATH", "/usr/bin:/bin")},
    )


@pytest.mark.skipif(
    not all(shutil.which(tool) for tool in ("bash", "sha256sum", "find", "sort", "xargs")),
    reason="needs bash and GNU coreutils",
)
class TestTheChecksumScript:
    def _tree(self, tmp_path: Path) -> Path:
        root = tmp_path / "webapp"
        (root / "js" / "deep").mkdir(parents=True)
        (root / "index.html").write_bytes(b"<!doctype html>\n")
        (root / "js" / "app.min.js").write_bytes(b"var a=1;\n")
        (root / "js" / "deep" / "b c.txt").write_bytes(b"space in the name")
        (root / "Z-upper.txt").write_bytes(b"sorted by bytes, so before lower case")
        (root / "empty-folder").mkdir()
        return root

    def test_it_matches_an_independent_python_version(self, tmp_path):
        root = self._tree(tmp_path)
        result = _script(root)
        assert result.returncode == 0, result.stderr
        assert result.stdout.strip() == _python_tree_sha256(root)
        assert SHA256.fullmatch(result.stdout.strip())

    def test_a_changed_byte_or_name_changes_it(self, tmp_path):
        root = self._tree(tmp_path)
        before = _script(root).stdout
        (root / "js" / "app.min.js").write_bytes(b"var a=2;\n")
        changed = _script(root).stdout
        (root / "js" / "app.min.js").rename(root / "js" / "app2.min.js")
        renamed = _script(root).stdout
        assert len({before, changed, renamed}) == 3

    def test_it_refuses_a_symbolic_link(self, tmp_path):
        root = self._tree(tmp_path)
        (root / "link.js").symlink_to(tmp_path / "outside.js")
        result = _script(root)
        assert result.returncode != 0 and result.stdout == ""

    def test_it_refuses_an_empty_or_missing_folder(self, tmp_path):
        (tmp_path / "empty").mkdir()
        assert _script(tmp_path / "empty").returncode != 0
        assert _script(tmp_path / "missing").returncode != 0

    def test_it_is_executable_and_strict(self):
        text = CHECKSUM_SCRIPT.read_text(encoding="utf-8")
        assert text.startswith("#!/usr/bin/env bash\n")
        assert "set -euo pipefail" in text
        assert os.access(CHECKSUM_SCRIPT, os.X_OK)


class TestTheWeeklyPinCheck:
    def _text(self) -> str:
        return WORKFLOW.read_text(encoding="utf-8")

    def test_it_runs_weekly_and_on_demand(self):
        text = self._text()
        assert re.search(r"^\s*schedule:\s*\n\s*- cron: '[^']+'", text, re.MULTILINE)
        assert re.search(r"^\s*workflow_dispatch:", text, re.MULTILINE)

    def test_it_can_read_the_repository_and_write_issues_and_nothing_else(self):
        document = yaml.safe_load(self._text())
        assert document["permissions"] == {"contents": "read"}
        assert list(document["jobs"]) == ["check"]
        assert document["jobs"]["check"]["permissions"] == {"contents": "read", "issues": "write"}

    def test_it_uses_no_secret_and_only_a_pinned_checkout_action(self):
        text = self._text()
        assert "secrets." not in text
        uses = re.findall(r"^\s*-?\s*uses:\s*(\S+)", text, re.MULTILINE)
        assert len(uses) == 1 and re.fullmatch(r"actions/checkout@[0-9a-f]{40}", uses[0]), uses
        assert "persist-credentials: false" in text

    def _run(self) -> str:
        return yaml.safe_load(self._text())["jobs"]["check"]["steps"][-1]["run"]

    def test_it_reads_all_three_pins_from_the_dockerfile(self):
        run = self._run()
        assert "dockerfile=apps/network-assessment-web/Dockerfile" in run
        for name in PINS:
            assert f"pin {name})" in run, name
        assert "DRAWIO_WEBAPP_SHA256" not in self._text()
        assert "draw.war" not in run, "the check must not depend on a release asset any more"

    def test_it_reads_the_desktop_pins_and_fails_when_the_versions_differ(self):
        run = self._run()
        assert "desktop_dockerfiles=(Dockerfile apps/network-assessment-api/Dockerfile)" in run
        for path in DESKTOP_DOCKERFILES:
            assert path.is_file(), path
        assert 'version="$(pin DRAWIO_VERSION "$file")"' in run
        assert 'sha="$(pin DRAWIO_SHA256 "$file")"' in run
        # A different version, or a different checksum for the one .deb, stops the run.
        assert 'test "$version" = "$pinned" || {' in run
        assert 'test -z "$desktop_sha" || test "$sha" = "$desktop_sha" || {' in run

    def test_it_checks_that_the_desktop_pin_is_a_release_with_the_pinned_deb(self):
        run = self._run()
        assert 'gh api "repos/jgraph/drawio-desktop/releases/tags/v${pinned}"' in run
        assert '--arg deb "drawio-amd64-${pinned}.deb"' in run
        assert "(.draft | not) and (.prerelease | not)" in run
        # The .deb is downloaded from the URL the Dockerfiles use and compared with the pinned checksum.
        assert (
            '"https://github.com/jgraph/drawio-desktop/releases/download/v$1/drawio-amd64-$1.deb"'
            in run
        )
        assert 'pinned_deb_sha="$(deb_sha "$pinned")"' in run
        assert 'test "$pinned_deb_sha" = "$desktop_sha" || {' in run
        # The desktop app's drawio submodule is compared with the web pin's commit (a warning, not a failure).
        assert "repos/jgraph/drawio-desktop/contents/drawio?ref=v${pinned}" in run

    def test_it_checks_that_the_pinned_commit_is_the_commit_of_the_pinned_tag(self):
        run = self._run()
        assert 'pinned_tag_commit="$(tag_commit "v${pinned}")"' in run
        assert 'test "$pinned_tag_commit" = "$pinned_commit" || {' in run
        # An annotated tag is followed to its commit.
        assert 'gh api "repos/jgraph/drawio/git/ref/tags/$1"' in run
        assert 'gh api "repos/jgraph/drawio/git/tags/${sha}"' in run
        assert "shopt -s inherit_errexit" in run, "a failed gh api inside $(...) must stop the run"

    def test_it_compares_with_the_stable_channel_of_the_newest_published_release(self):
        run = self._run()
        assert "gh api 'repos/jgraph/drawio/releases?per_page=100'" in run
        assert "select(.draft | not)" in run and "select(.prerelease | not)" in run
        assert "contents/ChangeLog?ref=${latest_tag}" in run
        assert "(Moves|Updates) (the )?stable channel to" in run
        # No stable line is a warning, never a silent "current".
        assert "::warning::no stable channel" in run
        # Behind the stable channel counts as behind ...
        assert 'version_lt "$pinned" "$stable"' in run and "behind_stable=true" in run
        # ... ahead of it is reported, not counted (desktop has no release for every version).
        assert (
            'version_lt "$stable" "$pinned"' in run and "is ahead of jgraph's stable channel" in run
        )
        assert "That is accepted, not a failure" in run

    def test_the_target_is_the_newest_release_all_three_images_can_share(self):
        run = self._run()
        assert "gh api 'repos/jgraph/drawio-desktop/releases?per_page=30'" in run
        assert 'index("drawio-amd64-\\($t | ltrimstr("v")).deb")' in run, (
            "a target must have the amd64 .deb"
        )
        assert 'gh api "repos/jgraph/drawio/git/ref/tags/v${candidate}"' in run, (
            "and a jgraph/drawio tag"
        )
        assert 'version_lt "$pinned" "$target" && behind=true' in run
        # A newer jgraph/drawio release that desktop has not built is named, not counted.
        assert "printf '%s\\n\\n' \"${notes[@]}\"" in run

    def test_versions_are_compared_as_versions(self):
        run = self._run()
        assert "sort -V" in run
        version_lt = re.search(r"^version_lt\(\) \{.*\}$", run, re.MULTILINE)
        assert version_lt, "version_lt must be one line"
        script = version_lt.group(0) + '\nversion_lt "$1" "$2"'
        for a, b, expected in (
            ("33.0.2", "33.0.6", 0),
            ("33.0.6", "33.0.2", 1),
            ("33.0.6", "33.0.6", 1),
            ("33.0.9", "33.0.10", 0),
        ):
            result = subprocess.run(["bash", "-c", script, "_", a, b], check=False)
            assert result.returncode == expected, (a, b)

    def test_it_hands_over_the_commit_and_checksum_of_the_new_version(self):
        run = self._run()
        assert 'target_commit="$(tag_commit "v${target}")"' in run
        assert 'target_deb_sha="$(deb_sha "$target")"' in run
        assert 'echo "ARG DRAWIO_VERSION=${target}"' in run
        assert 'echo "ARG DRAWIO_SHA256=${target_deb_sha}"' in run
        # The checksum is made the way the image build makes it: the pinned commit, src/main/webapp only, same script.
        assert "fetch -q --depth 1 --filter=blob:none https://github.com/jgraph/drawio.git" in run
        assert "sparse-checkout set --no-cone /src/main/webapp/" in run
        assert "bash apps/network-assessment-web/scripts/drawio-webapp-sha256.sh" in run
        for line in (
            'echo "ARG DRAWIO_WEBAPP_VERSION=${target}"',
            'echo "ARG DRAWIO_COMMIT=${target_commit}"',
            'echo "ARG DRAWIO_SOURCE_SHA256=${target_sha}"',
        ):
            assert line in run, line

    def test_it_lists_the_advisories_since_the_pinned_release(self):
        run = self._run()
        assert "repos/jgraph/drawio/security-advisories" in run
        assert "repos/jgraph/drawio-desktop/security-advisories" in run
        assert 'gh api "repos/jgraph/drawio/releases/tags/v${pinned}" --jq .published_at' in run

    def test_the_fetch_matches_the_dockerfile(self):
        # The workflow computes the checksum the image build checks, so both must fetch the same way.
        stage_run = _run_containing(_stage(_dockerfile(), "drawio-webapp"), "git -C /src fetch")
        for fragment in (
            "fetch -q --depth 1 --filter=blob:none https://github.com/jgraph/drawio.git",
            "sparse-checkout set --no-cone /src/main/webapp/",
            "-c advice.detachedHead=false checkout -q FETCH_HEAD",
        ):
            assert fragment in stage_run and fragment in self._run(), fragment

    def test_every_reviewed_advisory_has_its_reason_in_review_md(self):
        # An advisory the check stops counting must be named in REVIEW.md R-019, so the list cannot hide one.
        steps = yaml.safe_load(self._text())["jobs"]["check"]["steps"]
        values = [
            step["env"]["REVIEWED_ADVISORIES"]
            for step in steps
            if "REVIEWED_ADVISORIES" in step.get("env", {})
        ]
        assert len(values) == 1, "REVIEWED_ADVISORIES must be set once, on the step that compares"
        assert "REVIEWED_ADVISORIES" in steps[-1]["run"], (
            "the compare step must read REVIEWED_ADVISORIES"
        )
        ids = str(values[0] or "").split()
        assert all(re.fullmatch(r"GHSA(-[23456789cfghjmpqrvwx]{4}){3}", ghsa) for ghsa in ids), ids
        text = (REPO_ROOT / "REVIEW.md").read_text(encoding="utf-8")
        start = text.index("\n## R-019")
        review = text[start : text.index("\n## ", start + 1)]
        for ghsa in ids:
            assert ghsa in review, (
                f"{ghsa} is skipped by the weekly check but not explained in REVIEW.md R-019"
            )

    def test_it_keeps_one_issue_with_a_fixed_title(self):
        text = self._text()
        assert "ISSUE_TITLE: draw.io editor pin is out of date" in text
        assert text.count("gh issue create") == 1
        assert "gh issue edit" in text and "gh issue close" in text


class TestNoLiveFileNamesAPublicDrawioHost:
    @pytest.mark.parametrize(
        ("text", "named"),
        [
            ("https://embed.diagrams.net/?embed=1", True),
            ("src: 'https://viewer.diagrams.net'", True),
            ("href=https://app.diagrams.net/", True),
            ("http://www.draw.io/", True),
            ("embed.diagrams.net", True),
            ("//test.draw.io/x", True),
            ("https://www.drawio.com/doc/faq/self-hosting", True),
            ("//app.drawio.com", True),
            ("the draw.io editor", False),
            ("drawio-desktop release", False),
            ("/drawio/index.html?embed=1&proto=json", False),
            ("https://github.com/jgraph/drawio/releases/download/v1/draw.war", False),
            ("https://github.com/jgraph/drawio.git", False),
        ],
    )
    def test_the_matcher(self, text, named):
        assert bool(PUBLIC_HOST.search(text)) is named

    def test_the_scan_reads_the_places_it_guards(self):
        names = {p.relative_to(REPO_ROOT).as_posix() for p in _scanned_files()}
        for expected in (
            "apps/network-assessment-web/components/diagrams/DrawioEmbed.tsx",
            "apps/network-assessment-web/components/diagrams/DrawioEmbed.test.tsx",
            "apps/network-assessment-web/middleware.ts",
            "apps/network-assessment-web/next.config.ts",
            "apps/network-assessment-web/lib/drawio-embed.ts",
            "apps/network-assessment-web/lib/drawio-mcp/server.ts",
            "apps/network-assessment-web/Dockerfile",
            "network_assessment/ai_engine/mcp_client/drawio_mcp_client.py",
            "tests/unit/test_drawio_mcp_client.py",
            ".github/workflows/380-drawio-pin-check.yml",
        ):
            assert expected in names, expected
        assert len(names) > 100
        assert not [n for n in names if n.startswith(VENDORED_EDITOR + "/")]

    def test_only_the_vendored_editor_is_skipped(self, tmp_path):
        # A directory called `drawio` anywhere else is scanned like any other.
        assert "drawio" not in SKIPPED_DIRECTORIES
        assert VENDORED_EDITOR == "apps/network-assessment-web/public/drawio"

    def test_no_live_file_names_a_public_draw_io_host(self):
        offenders: list[str] = []
        for path in _scanned_files():
            raw = path.read_bytes()
            if b"\x00" in raw:
                continue
            for number, line in enumerate(
                raw.decode("utf-8", errors="replace").splitlines(), start=1
            ):
                if PUBLIC_HOST.search(line):
                    offenders.append(
                        f"{path.relative_to(REPO_ROOT).as_posix()}:{number}: {line.strip()[:100]}"
                    )
        assert offenders == []


class TestTheWebCspFramesOnlyThisOrigin:
    def test_frame_src_is_self(self):
        text = MIDDLEWARE.read_text(encoding="utf-8")
        match = re.search(r"frame-src ([^;]+);", text)
        assert match, "the middleware CSP has no frame-src"
        assert match.group(1).strip() == "'self'"

    def test_the_csp_names_no_draw_io_host(self):
        assert not PUBLIC_HOST.search(MIDDLEWARE.read_text(encoding="utf-8"))

    def test_the_editor_path_is_outside_the_middleware_matcher(self):
        text = MIDDLEWARE.read_text(encoding="utf-8")
        assert re.search(r"matcher:\s*\[[^\]]*\(\?!api\|drawio/", text), (
            "/drawio/ carries its own CSP (next.config.ts); a second one from the middleware would be enforced too"
        )
