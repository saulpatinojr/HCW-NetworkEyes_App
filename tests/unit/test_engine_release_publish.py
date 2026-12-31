"""scripts/ci/publish_engine_release.py: the step that turns an `engine-v*` tag into a public release.

A published release is locked, and the tag of a deleted one can never be used for a release again, so a wrong step here
is permanent. `gh` is replaced by a small fake of the parts of GitHub the script uses; nothing is contacted."""

from __future__ import annotations

import hashlib
import importlib.util
import json
import subprocess
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[2] / "scripts" / "ci" / "publish_engine_release.py"
REPO = "owner/repo"
TAG = "engine-v0.2.0"
SHA = "0123456789abcdef0123456789abcdef01234567"
OTHER_SHA = "e" * 40
TAG_OBJECT = "f" * 40
STEM = "network_assessment_azure_engine-0.2.0"
WHEEL, SDIST, PROVENANCE = f"{STEM}-py3-none-any.whl", f"{STEM}.tar.gz", f"{STEM}.intoto.jsonl"
RELEASE_PATH = f"repos/{REPO}/releases/77"


def _load():
    spec = importlib.util.spec_from_file_location("publish_engine_release", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


er = _load()


class FakeGitHub:
    """The releases and the one tag of a repository, and the calls made. Each option is one way GitHub can behave."""

    def __init__(self, **options):
        self.releases = options.pop("releases", [])
        self.calls: list[tuple[str, ...]] = []
        self.options = options
        self.stale_reads = options.get("stale_reads", 0)
        self.slow_reads = options.get("slow_reads", 0)
        self.hidden_lists = options.get("hidden_lists", 0)

    def __call__(self, *args):
        self.calls.append(args)
        code, out, err = self.answer(args)
        return subprocess.CompletedProcess(["gh", *args], code, out, err)

    def verbs(self) -> list[str]:
        names = []
        for call in self.calls:
            if call[0] == "release":
                names.append(call[1])
            elif "PATCH" in call:
                names.append("PATCH")
            elif "--paginate" in call:
                names.append("list")
            else:
                names.append("tag" if "/git/" in call[1] else "get")
        return names

    def answer(self, args):
        if args[0] == "release":
            assert args[1] == "create", "the script never deletes, edits or uploads to a release"
            return self.create(args)
        assert args[0] == "api"
        if "--method" in args:
            assert args == ("api", "--method", "PATCH", RELEASE_PATH, "-F", "draft=false")
            return self.patch()
        if "--paginate" in args:
            return self.listing()
        return self.tag(args[1]) if "/git/" in args[1] else self.read(args[1])

    def listing(self):
        if self.options.get("list_fails"):
            return 1, "", "HTTP 502"
        rows = self.releases
        if rows and rows[-1].get("id") == 77 and self.hidden_lists > 0:
            self.hidden_lists -= 1
            rows = rows[:-1]
        other = [{"id": 1, "tag_name": "v0.10.0", "draft": False}]
        return 0, json.dumps(other) + "\n" + json.dumps(rows), ""

    def create(self, args):
        assert {"--draft", "--verify-tag", "--notes-from-tag"} <= set(args) and "--repo" not in args
        files = [Path(a) for a in args[3:] if not a.startswith("--")]
        digest = self.options.get("digest", "real")
        assets = [
            {
                "name": f.name,
                "state": "uploaded",
                "digest": f"sha256:{hashlib.sha256(f.read_bytes()).hexdigest()}"
                if digest == "real"
                else digest,
            }
            for f in files
        ]
        if self.options.get("stray"):
            assets.append({"name": "stray.txt", "state": "uploaded", "digest": "sha256:0"})
        failure = self.options.get("create_error")
        if failure is None or self.options.get("partial_draft"):
            if failure:
                assets = assets[:1]
            draft = not self.options.get(
                "by_hand"
            )  # a person pressed Publish while the script waited
            self.releases.append({"id": 77, "tag_name": args[2], "draft": draft, "assets": assets})
            if self.options.get("twice"):
                self.releases.append({"id": 78, "tag_name": args[2], "draft": True, "assets": []})
        return (1, "", failure) if failure else (0, "https://example.test/draft", "")

    def patch(self):
        if refused := self.options.get("patch_error"):
            return 1, "", refused
        self.releases[-1]["draft"] = False
        return (1, "", "HTTP 502") if self.options.get("answer_lost") else (0, "{}", "")

    def read(self, path):
        assert path == RELEASE_PATH
        release = dict(self.releases[-1])
        if not release["draft"]:
            if self.options.get("final_read_fails"):
                return 1, "", "HTTP 502"
            if self.stale_reads > 0:
                self.stale_reads -= 1
                release["draft"] = True
        elif self.slow_reads > 0:
            self.slow_reads -= 1
            release["assets"] = [dict(release["assets"][0], state="open", digest=None)]
        release["tag_name"] = self.options.get("shown_tag", release["tag_name"])
        return 0, json.dumps(release), ""

    def tag(self, path):
        points_at = self.options.get("points_at", SHA)
        if points_at is None:
            return 1, "{}", "gh: Not Found (HTTP 404)"
        annotated = self.options.get("annotated", True)
        if annotated and path == f"repos/{REPO}/git/ref/tags/{TAG}":
            return 0, json.dumps({"object": {"type": "tag", "sha": TAG_OBJECT}}), ""
        assert path == f"repos/{REPO}/git/" + (
            f"tags/{TAG_OBJECT}" if annotated else f"ref/tags/{TAG}"
        )
        return 0, json.dumps({"object": {"type": "commit", "sha": points_at}}), ""


@pytest.fixture
def files(tmp_path) -> list[Path]:
    paths = [tmp_path / name for name in (WHEEL, SDIST, PROVENANCE)]
    for path in paths:
        path.write_bytes(path.name.encode())
    return paths


@pytest.fixture
def run(files, monkeypatch):
    def _run(**options):
        fake = FakeGitHub(**options)
        monkeypatch.setattr(er, "gh", fake)
        monkeypatch.setattr(er, "sleep", lambda _seconds: None)
        return er.publish(REPO, TAG, SHA, files), fake

    return _run


def careful(said: str) -> bool:
    """No message says that nothing is public, and only an entry marked Draft may be deleted."""
    return (
        "nothing was made public" not in said
        and "unpublished" not in said
        and f"Look at https://github.com/{REPO}/releases now." in said
        and "Marked Draft: delete that entry (the tag stays)" in said
        and "Not marked Draft: it is published; leave it as it is and never delete it" in said
    )


def no_request_was_sent(problems: list[str]) -> bool:
    """Before our own publish request: say so, with the same care, because a person can publish the draft by hand."""
    said = " ".join(problems)
    return "this job sent no publish request" in said and careful(said)


def said_with_care(problems: list[str]) -> bool:
    """After the publish request the release may be public, whatever the answer was."""
    said = " ".join(problems)
    first = f"could not show that release {TAG} is public"
    return problems[0] == first and "the publish request was sent" in said and careful(said)


def test_a_draft_is_checked_and_the_tag_is_checked_before_it_becomes_public(run):
    problems, fake = run()
    assert problems == []
    assert fake.verbs() == ["list", "create", "list", "get", "tag", "tag", "PATCH", "get"]
    assert fake.releases[-1]["draft"] is False and len(fake.releases[-1]["assets"]) == 3


def test_a_tag_without_an_object_of_its_own_is_followed_too(run):
    problems, fake = run(annotated=False)
    assert problems == [] and fake.verbs().count("tag") == 1


def test_a_draft_that_is_slow_to_appear_and_to_show_its_files_is_waited_for(run):
    problems, fake = run(hidden_lists=2, slow_reads=3)
    assert problems == []
    assert fake.verbs().count("list") == 1 + 2 + 1 and fake.verbs().count("get") == 3 + 1 + 1


def test_a_draft_that_never_appears_is_not_published(run):
    problems, fake = run(hidden_lists=99)
    assert "could not be found" in problems[0] and no_request_was_sent(problems)
    assert "PATCH" not in fake.verbs() and fake.verbs().count("list") == 1 + er.LOOKUP_TRIES


@pytest.mark.parametrize(
    ("options", "words", "reads"),
    [
        ({"digest": None}, "GitHub reports no sha256 for file", er.SETTLE_TRIES),
        ({"digest": "sha256:" + "0" * 64}, "on the release has sha256:000", 1),
        ({"slow_reads": 999}, "is not on the release", er.SETTLE_TRIES),
        ({"stray": True}, "file stray.txt is on the release but is not one of its three files", 1),
        ({"shown_tag": "engine-v9.9.9"}, f"is for 'engine-v9.9.9', expected '{TAG}'", 1),
        ({"points_at": OTHER_SHA}, f"now points at {OTHER_SHA}, not at {SHA}", 1),
        ({"points_at": OTHER_SHA, "annotated": False}, f"now points at {OTHER_SHA}", 1),
        ({"points_at": None}, f"could not read the commit of the tag {TAG}: gh: Not Found", 1),
    ],
)
def test_a_draft_that_is_not_right_is_never_published(run, options, words, reads):
    problems, fake = run(**options)
    assert any(words in p for p in problems) and no_request_was_sent(problems)
    assert "PATCH" not in fake.verbs() and fake.releases[-1]["draft"] is True
    assert fake.verbs().count("get") == reads, "waits only for what time can fix, and not for ever"


@pytest.mark.parametrize(
    ("options", "words"),
    [
        ({}, "the release is public, expected it to be a draft"),
        ({"points_at": OTHER_SHA}, "the release is public, expected it to be a draft"),
        ({"twice": True}, f"2 releases now exist for {TAG}; they are left as they are"),
        ({"hidden_lists": 99}, "could not be found after it was created"),
        ({"create_error": "HTTP 502", "partial_draft": True}, "could not create the draft release"),
    ],
)
def test_a_draft_that_someone_published_by_hand_is_never_called_unpublished(run, options, words):
    problems, fake = run(by_hand=True, **options)
    assert words in problems[0] and no_request_was_sent(problems)
    assert "PATCH" not in fake.verbs() and fake.releases[0]["draft"] is False


def test_an_answer_lost_after_github_published_is_a_success(run):
    problems, fake = run(answer_lost=True)
    assert problems == [] and fake.verbs().count("PATCH") == 1


def test_a_stale_read_after_the_publish_request_is_waited_for(run):
    problems, fake = run(stale_reads=3)
    assert problems == [] and fake.verbs().count("PATCH") == 1
    assert fake.verbs().count("get") == 1 + 3 + 1


@pytest.mark.parametrize(
    ("options", "words"),
    [
        ({"stale_reads": 999}, "the release is still a draft"),
        ({"final_read_fails": True}, "could not read release 77: HTTP 502"),
        (
            {"final_read_fails": True, "answer_lost": True},
            "answer to the publish request: HTTP 502",
        ),
    ],
)
def test_a_release_that_cannot_be_shown_to_be_public_is_never_called_unpublished(
    run, options, words
):
    problems, fake = run(**options)
    assert said_with_care(problems) and any(words in p for p in problems)
    assert fake.releases[-1]["draft"] is False, "it is in fact public"
    assert fake.verbs().count("get") == 1 + er.SETTLE_TRIES, "bounded"


@pytest.mark.parametrize("error", ["HTTP 403: Resource not accessible", "HTTP 500: server error"])
def test_a_refused_publish_request_leaves_the_draft_and_says_what_to_look_at(run, error):
    problems, fake = run(patch_error=error)
    assert said_with_care(problems)
    assert f"GitHub's answer to the publish request: {error}" in problems
    assert (er.WORKFLOWS_NOTE in problems) is ("403" in error)
    assert fake.releases[-1]["draft"] is True


@pytest.mark.parametrize("draft", [True, False])
def test_a_release_that_already_exists_is_never_touched(run, draft):
    problems, fake = run(releases=[{"id": 5, "tag_name": TAG, "draft": draft, "assets": []}])
    assert "never replaced" in problems[0] and fake.verbs() == ["list"]
    assert ("delete" in problems[0].lower()) is draft, "only a draft may be deleted"


def test_a_create_that_fails_part_way_leaves_a_draft_that_a_second_run_does_not_publish(run):
    problems, fake = run(create_error="HTTP 502", partial_draft=True)
    assert no_request_was_sent(problems) and er.WORKFLOWS_NOTE not in problems
    assert fake.verbs() == ["list", "create"]
    again, second = run(releases=fake.releases)
    assert "already has a draft" in again[0] and second.verbs() == ["list"]


def test_nothing_is_created_when_the_releases_cannot_be_listed(run):
    problems, fake = run(list_fails=True)
    assert "could not list the releases" in problems[0] and fake.verbs() == ["list"]


def test_only_the_three_files_of_the_tagged_version_are_accepted(files, monkeypatch):
    fake = FakeGitHub()
    monkeypatch.setattr(er, "gh", fake)
    assert "expected" in er.publish(REPO, TAG, SHA, files[:2])[0]
    assert "expected" in er.publish(REPO, "engine-v0.3.0", SHA, files)[0]
    assert "is not an engine tag" in er.publish(REPO, "v0.2.0", SHA, files)[0]
    files[0].write_bytes(b"")
    assert "missing or empty" in er.publish(REPO, TAG, SHA, files)[0]
    assert fake.calls == []


@pytest.mark.parametrize("text", ["sha256 4031404", "issue 404", "workflow", "HTTP 4040"])
def test_the_hint_about_workflows_needs_a_real_http_403_or_404(text):
    assert er.possible_cause(text) == []
    assert er.possible_cause("gh: Not Found (HTTP 404)") == [er.WORKFLOWS_NOTE]


def test_the_command_line_reports_each_problem_and_fails(files, monkeypatch, capsys, tmp_path):
    summary = tmp_path / "summary.md"
    monkeypatch.setenv("GITHUB_ACTIONS", "true")
    monkeypatch.setenv("GITHUB_STEP_SUMMARY", str(summary))
    monkeypatch.setattr(er, "sleep", lambda _seconds: None)
    argv = ["--repo", REPO, "--tag", TAG, "--source-digest", SHA, *map(str, files)]
    monkeypatch.setattr(er, "gh", FakeGitHub(points_at=OTHER_SHA))
    assert er.main(argv) == 1
    assert "::error::the tag engine-v0.2.0 now points at" in capsys.readouterr().out
    assert "now points at" in summary.read_text(encoding="utf-8")
    monkeypatch.setattr(er, "gh", FakeGitHub())
    assert er.main(argv) == 0


def test_a_call_that_hangs_is_reported_as_a_failure(monkeypatch):
    def hang(*_args, **kwargs):
        raise subprocess.TimeoutExpired("gh", kwargs["timeout"])

    monkeypatch.setattr(er.subprocess, "run", hang)
    result = er.gh("api", "x")
    assert result.returncode == 124 and "did not answer" in result.stderr
