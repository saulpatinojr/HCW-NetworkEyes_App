#!/usr/bin/env bash
# Prints one sha256 for the contents of a draw.io web app folder (src/main/webapp of a jgraph/drawio tag), so that
# the folder can be pinned by a checksum whichever way it was downloaded (REVIEW.md R-019).
#
# How the value is made: the sha256 of every regular file, listed with its path relative to the folder ("./js/x.js"),
# sorted byte by byte, and then the sha256 of that list. File modes and times do not count; names and contents do.
# Anything that is not a regular file or a folder (a symbolic link, for example) makes it fail, so a link cannot
# point the editor at a file outside the folder without the check noticing.
#
# Used in two places that must agree: the drawio-webapp stage of apps/network-assessment-web/Dockerfile (to check
# the files against ARG DRAWIO_SOURCE_SHA256) and .github/workflows/380-drawio-pin-check.yml (to give the owner the
# value for a new version). tests/security/test_drawio_self_hosted.py checks it against its own Python version.
#
# Usage (bash): scripts/drawio-webapp-sha256.sh path/to/src/main/webapp
set -euo pipefail

dir="${1:?usage: drawio-webapp-sha256.sh <folder>}"
test -d "$dir" || { echo "drawio-webapp-sha256: ${dir} is not a folder" >&2; exit 1; }
cd "$dir"

odd="$(find . ! -type f ! -type d -print -quit)"
test -z "$odd" || { echo "drawio-webapp-sha256: ${odd} is neither a file nor a folder" >&2; exit 1; }
test -n "$(find . -type f -print -quit)" || { echo "drawio-webapp-sha256: ${dir} holds no file" >&2; exit 1; }

find . -type f -print0 | LC_ALL=C sort -z | xargs -0 -r sha256sum | sha256sum | cut -d ' ' -f 1
