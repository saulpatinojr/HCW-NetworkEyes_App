"""Turn an `engine-v*` tag into a public GitHub Release, without ever making a half-checked one public.

Called by the `release-upload` job of 320-release-engine.yml, after that job has checked the provenance:

    publish_engine_release.py --repo OWNER/NAME --tag engine-vX.Y.Z --source-digest COMMIT FILE FILE FILE

It creates the release as a DRAFT with the three files (wheel, sdist, provenance), reads the draft back until GitHub
shows each file as uploaded with the sha256 it has here, checks that the tag still points at the commit that was
built, and only then makes the release public. It then reads the release again to see that it is public.

Why not one `gh release create` with the files: that command also publishes last, but when the answer to its publish
request is an error it DELETES the release, and the answer can be lost after GitHub has published it. This repository
locks a published release (GitHub's immutable releases setting), and the tag of a deleted one can never be used for a
release again. So this script deletes nothing. A person can also publish the draft by hand while it waits. So once the
draft was asked for, no message says that nothing is public, and none advises deleting a published release.

A release that already exists for the tag, draft or public, is never touched, and no file is ever replaced.
Standard library only; it calls the GitHub CLI (`gh`), which reads GH_TOKEN. Exit 0 when the release is public, 1 with
one line per problem.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

TAG_PREFIX = "engine-v"
PACKAGE = "network_assessment_azure_engine"
LOOKUP_TRIES = 10
LOOKUP_PAUSE_SECONDS = 3.0
# GitHub can show a release a moment late: files missing or not yet `uploaded`, or a draft just made public. It is
# read again at most this many times (about two minutes).
SETTLE_TRIES = 20
SETTLE_PAUSE_SECONDS = 6.0
GH_TIMEOUT_SECONDS = 120.0
WORKFLOWS_NOTE = (
    "a possible cause of the 403 or 404: GitHub gives it to a token without workflow permission when the commit in "
    "the release's target_commitish field (the newest commit on the default branch when that is not set) modifies "
    ".github/workflows/ compared with the default branch (https://docs.github.com/en/rest/releases/releases). If "
    "that is the cause, a re-run does not help: release the next engine version from the newest commit on main"
)


def gh(*args: str) -> subprocess.CompletedProcess[str]:
    """Run gh. A call that hangs is cut off and reported as a failure."""
    try:
        return subprocess.run(
            ["gh", *args], capture_output=True, text=True, check=False, timeout=GH_TIMEOUT_SECONDS
        )
    except subprocess.TimeoutExpired:
        reason = f"gh {args[0]} did not answer within {GH_TIMEOUT_SECONDS:.0f} seconds"
        return subprocess.CompletedProcess(["gh", *args], 124, "", reason)


def sleep(seconds: float) -> None:
    time.sleep(seconds)


def said(result: subprocess.CompletedProcess[str]) -> str:
    return (result.stderr or result.stdout).strip() or "no answer"


def possible_cause(text: str) -> list[str]:
    """The hint about workflow permission, only for a real HTTP 403 or 404."""
    return [WORKFLOWS_NOTE] if re.search(r"\bHTTP 40[34]\b", text) else []


def before_the_request(repo: str, text: str) -> list[str]:
    """What to say after a failure before our publish request. Never that nothing is public: a person can publish the
    draft by hand while this waits, and a published release must not be deleted."""
    return [
        "this job sent no publish request, but if someone pressed Publish on the draft meanwhile, the release may be "
        f"public. Look at https://github.com/{repo}/releases now. No entry for the tag: nothing to delete. Marked Draft: delete that "
        f"entry (the tag stays) before re-running. Not marked Draft: it is published; leave it as it is and never "
        f"delete it",
        *possible_cause(text),
    ]


def after_the_request(repo: str, text: str) -> list[str]:
    """What to say after a failure once the publish request was sent: the release may be public, so take care."""
    return [
        f"the publish request was sent, so the release may be public. Look at https://github.com/{repo}/releases now. "
        "Marked Draft: delete that entry (the tag stays) before re-running. Not marked Draft: it is published; leave "
        "it as it is and never delete it",
        *possible_cause(text),
    ]


def expected_names(tag: str) -> set[str]:
    stem = f"{PACKAGE}-{tag.removeprefix(TAG_PREFIX)}"
    return {f"{stem}-py3-none-any.whl", f"{stem}.tar.gz", f"{stem}.intoto.jsonl"}


def file_problems(tag: str, files: list[Path]) -> list[str]:
    """Why these are not exactly the three files of this version; empty when they are."""
    if not tag.startswith(TAG_PREFIX):
        return [f"{tag} is not an engine tag ({TAG_PREFIX}X.Y.Z); nothing was published"]
    empty = [str(f) for f in files if not f.is_file() or f.stat().st_size == 0]
    if empty:
        return [f"missing or empty, nothing was published: {', '.join(empty)}"]
    given = sorted(f.name for f in files)
    wanted = sorted(expected_names(tag))
    if given != wanted:
        return [
            f"the files given are {', '.join(given)}, expected {', '.join(wanted)}; nothing was published"
        ]
    return []


def decode_json_values(text: str) -> list[object]:
    """Every JSON value in `text`: `gh api --paginate` prints one array per page, back to back."""
    decoder = json.JSONDecoder()
    values: list[object] = []
    rest = text.strip()
    while rest:
        value, end = decoder.raw_decode(rest)
        values.append(value)
        rest = rest[end:].lstrip()
    return values


def releases_for_tag(repo: str, tag: str) -> tuple[list[dict], str | None]:
    """(the releases of the tag, drafts included, or the reason they could not be listed)."""
    result = gh("api", "--paginate", f"repos/{repo}/releases?per_page=100")
    if result.returncode != 0:
        return [], f"could not list the releases of {repo}: {said(result)}"
    try:
        pages = decode_json_values(result.stdout)
    except ValueError as error:
        return [], f"could not read the list of releases of {repo}: {error}"
    rows = [row for page in pages if isinstance(page, list) for row in page]
    return [r for r in rows if isinstance(r, dict) and r.get("tag_name") == tag], None


def assess(
    release: dict, tag: str, digests: dict[str, str], *, draft: bool
) -> tuple[list[str], list[str]]:
    """(problems that time may fix, problems that it will not) for a release that should hold exactly these files.

    Time can fix a missing file, one not yet `uploaded` or without a sha256, and an answer that still shows the draft
    after it was published. It does not fix a draft that is already public, another tag, a stray file or another
    sha256."""
    waiting: list[str] = []
    wrong: list[str] = []
    if bool(release.get("draft")) is not draft:
        if draft:
            wrong.append("the release is public, expected it to be a draft")
        else:
            waiting.append("the release is still a draft, expected it to be public")
    if release.get("tag_name") != tag:
        wrong.append(f"the release is for {release.get('tag_name')!r}, expected {tag!r}")
    assets = {a.get("name"): a for a in release.get("assets", []) if isinstance(a, dict)}
    waiting += [
        f"file {name} is not on the release" for name in sorted(digests.keys() - assets.keys())
    ]
    for name, asset in assets.items():
        if name not in digests:
            wrong.append(f"file {name} is on the release but is not one of its three files")
            continue
        if asset.get("state") != "uploaded":
            waiting.append(f"file {name} is in state {asset.get('state')!r}, not 'uploaded'")
        reported = asset.get("digest")
        if not reported:
            waiting.append(
                f"GitHub reports no sha256 for file {name}, so it cannot be compared with the file checked here"
            )
        elif reported != f"sha256:{digests[name]}":
            wrong.append(f"file {name} on the release has {reported}, not sha256:{digests[name]}")
    return waiting, wrong


def settle(
    repo: str, tag: str, release_id: int, digests: dict[str, str], *, draft: bool
) -> list[str]:
    """Read the release by its id until it is as it must be (at most SETTLE_TRIES times); the problems left."""
    problems: list[str] = []
    for attempt in range(SETTLE_TRIES):
        result = gh("api", f"repos/{repo}/releases/{release_id}")
        try:
            release = json.loads(result.stdout) if result.returncode == 0 else None
        except ValueError:
            release = None
        if isinstance(release, dict):
            problems, wrong = assess(release, tag, digests, draft=draft)
            if wrong:
                return wrong
            if not problems:
                return []
        else:
            problems = [f"could not read release {release_id}: {said(result)}"]
        if attempt + 1 < SETTLE_TRIES:
            sleep(SETTLE_PAUSE_SECONDS)
    what = "draft" if draft else "release"
    return [f"after {SETTLE_TRIES} reads of the {what}: {problem}" for problem in problems]


def tag_problems(repo: str, tag: str, commit: str) -> list[str]:
    """Why the tag cannot be shown to point at the commit; empty when it does. An annotated tag is followed."""
    path = f"repos/{repo}/git/ref/tags/{tag}"
    kind = sha = None
    for _ in range(2):
        result = gh("api", path)
        try:
            target = json.loads(result.stdout)["object"] if result.returncode == 0 else {}
            kind, sha = target.get("type"), target.get("sha")
        except ValueError, KeyError, TypeError, AttributeError:
            kind, sha = None, None
        if kind != "tag":
            break
        path = f"repos/{repo}/git/tags/{sha}"
    if kind != "commit":
        detail = result.stderr.strip() or "the answer is not a commit"
        return [f"could not read the commit of the tag {tag}: {detail}"]
    if sha != commit:
        return [f"the tag {tag} now points at {sha}, not at {commit}, which was built"]
    return []


def find_draft(repo: str, tag: str) -> tuple[int | None, str]:
    """(the id of the one release of the tag, or None and why it could not be told)."""
    reason = f"the draft release for {tag} could not be found after it was created"
    for attempt in range(LOOKUP_TRIES):
        found, unread = releases_for_tag(repo, tag)
        if len(found) > 1:
            return None, f"{len(found)} releases now exist for {tag}; they are left as they are"
        if found and isinstance(found[0].get("id"), int):
            return found[0]["id"], ""
        reason = unread or reason
        if attempt + 1 < LOOKUP_TRIES:
            sleep(LOOKUP_PAUSE_SECONDS)
    return None, reason


def publish(repo: str, tag: str, commit: str, files: list[Path]) -> list[str]:
    problems = file_problems(tag, files)
    if problems:
        return problems
    digests = {f.name: hashlib.sha256(f.read_bytes()).hexdigest() for f in files}

    existing, reason = releases_for_tag(repo, tag)
    if reason:
        return [f"{reason}. Nothing was created"]
    if existing and all(r.get("draft") for r in existing):
        return [
            f"{tag} already has a draft. Nothing was changed: a file is never replaced. Delete that draft on "
            f"https://github.com/{repo}/releases (the tag stays) and re-run the failed job, or release the next version"
        ]
    if existing:
        return [
            f"{tag} already has a public release. Nothing was changed: a file is never replaced. Leave it as it is; "
            "if it holds its three files there is nothing left to do, otherwise release the next version"
        ]

    # No --repo: gh reads the notes from the tag in the checked-out repository and refuses --notes-from-tag with --repo.
    created = gh(
        "release", "create", tag, "--draft", "--verify-tag", "--notes-from-tag", *map(str, files)
    )
    if created.returncode != 0:
        text = said(created)
        return [
            f"could not create the draft release {tag}: {text}",
            *before_the_request(repo, text),
        ]
    print(f"draft release for {tag} created; checking it before it becomes public")

    release_id, reason = find_draft(repo, tag)
    if release_id is None:
        return [reason, *before_the_request(repo, reason)]
    problems = settle(repo, tag, release_id, digests, draft=True) or tag_problems(repo, tag, commit)
    if problems:
        return [*problems, *before_the_request(repo, " ".join(problems))]

    made = gh(
        "api", "--method", "PATCH", f"repos/{repo}/releases/{release_id}", "-F", "draft=false"
    )
    # The answer can be lost after GitHub acted on the request, and a read can be a moment old. So what counts is what
    # the release says within the same bounded wait, and from here on nothing may say that nothing is public.
    problems = settle(repo, tag, release_id, digests, draft=False)
    if problems:
        text = said(made) if made.returncode != 0 else ""
        answer = [f"GitHub's answer to the publish request: {text}"] if text else []
        return [
            f"could not show that release {tag} is public",
            *problems,
            *answer,
            *after_the_request(repo, text),
        ]
    print(f"release {tag} is public: https://github.com/{repo}/releases/tag/{tag}")
    return []


def report(problems: list[str]) -> None:
    on_actions = os.environ.get("GITHUB_ACTIONS") == "true"
    for problem in problems:
        print(f"::error::{problem}" if on_actions else f"error: {problem}")
    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if problems and summary:
        with open(summary, "a", encoding="utf-8") as handle:
            handle.write("### The release step stopped\n\n" + "".join(f"- {p}\n" for p in problems))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=(__doc__ or "").split("\n\n")[0])
    parser.add_argument("--repo", required=True, help="owner/name")
    parser.add_argument("--tag", required=True, help="the engine-vX.Y.Z tag")
    parser.add_argument("--source-digest", required=True, help="the commit the tag must point at")
    parser.add_argument(
        "files", nargs="+", type=Path, help="the wheel, the sdist and the provenance"
    )
    args = parser.parse_args(argv)
    problems = publish(args.repo, args.tag, args.source_digest, args.files)
    report(problems)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
