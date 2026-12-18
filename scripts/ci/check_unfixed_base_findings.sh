#!/usr/bin/env bash
# Keep three findings in the Debian 13 base out of reach in an image.
#
# Debian has marked three HIGH findings in Debian 13 "trixie" as ones it will not fix there: no security update is
# coming. The vulnerability gates (Trivy with ignore-unfixed, Docker Scout with only-fixed) look only for findings
# that have a fix, so they never show these. Each of the three can only be reached through a program or a locale the
# image must not have, and this script proves, image by image, that it has none of them:
#
#   CVE-2026-119586 (libsqlite3-0): the flaw is in the `sqlite3` command-line program. The library itself may stay
#                   (other software loads it); the program must not be on the PATH and the `sqlite3` package must
#                   not be installed.
#   CVE-2026-91094  (dpkg):         the flaw is in `dpkg-source`, which comes with the `dpkg-dev` package (a tool
#                   for building Debian packages). Neither the program nor the package may be there.
#   CVE-2026-146838 (glibc):        needs a yi_US (CP1255) or CP1258 locale (a locale is a language and character
#                   set setting). `locale -a` must list none, and LANG, LC_ALL and LC_CTYPE must name none.
#
# How it works. Each image is started ONCE, with `sh` as its entrypoint, no network, no Linux capabilities and no way
# to gain privileges. A short script inside it prints one line per check, `<check> present`, `<check> absent` or
# `<check> error`, and a last line, `PROBES-DONE`. A check that cannot run (no `dpkg-query`, no `locale`, no `grep`,
# or one of them failing) prints `error`, never `absent`: a check that did not run proves nothing. The image fails
# when docker itself fails (the image is missing, or it was stopped part-way, exit 137 for example), when
# PROBES-DONE is missing, when a check is missing, or when any check says `present` or `error`.
#
# Usage:   bash scripts/ci/check_unfixed_base_findings.sh <image>...
#   <image> is anything `docker run` accepts: a tag in the runner's local Docker, or a pushed digest
#   (name@sha256:...). Set CHECK_PULL_NEVER=1 when every image is a local tag, so docker never pulls a different
#   image of the same name from a registry; leave it unset for a pushed digest, which docker must pull.
# Exit codes: 0 every image is clean; 1 a check failed (an ::error:: line names the image and the CVE);
#             2 no image was named, or an image name starts with "-" (it would be read as a docker option).
#
# The same script, byte for byte, is in HCW-NetworkEyes_App, HCW-MigrateOrchestrator_App and
# HCW-MigrateOrchestrator_AddOn; each repository's tests run it against a stand-in `docker` to prove each check fails
# when it should.
set -euo pipefail

usage="usage: bash scripts/ci/check_unfixed_base_findings.sh <image>..."
if [ "$#" -lt 1 ]; then
  echo "$usage" >&2
  exit 2
fi
for image in "$@"; do
  case "$image" in
    "" | -*)
      echo "::error::'${image}' is not an image name (empty, or starts with -); ${usage}" >&2
      exit 2
      ;;
  esac
done

# The script that runs inside each image. It is POSIX sh (the image may have no bash) and is passed to `sh -c` as one
# argument; the single-quoted heredoc keeps every $ for the shell inside the image.
probe=$(
  cat <<'PROBE'
say() { printf '%s %s\n' "$1" "$2"; }
if command -v sqlite3 >/dev/null 2>&1; then say sqlite3-program present; else say sqlite3-program absent; fi
if command -v dpkg-source >/dev/null 2>&1; then say dpkg-source-program present; else say dpkg-source-program absent; fi
for p in sqlite3 dpkg-dev; do
  if ! command -v dpkg-query >/dev/null 2>&1; then say "$p-package" error; continue; fi
  s=$(dpkg-query -W -f='${db:Status-Status}' "$p" 2>/dev/null)
  rc=$?
  if [ "$rc" = 1 ]; then say "$p-package" absent
  elif [ "$rc" != 0 ] || [ -z "$s" ]; then say "$p-package" error
  else
    case "$s" in not-installed | config-files) say "$p-package" absent ;; *) say "$p-package" present ;; esac
  fi
done
l=""
if ! command -v locale >/dev/null 2>&1 || ! command -v grep >/dev/null 2>&1; then
  say cp125x-locale error
elif ! l=$(locale -a); then
  say cp125x-locale error
else
  printf '%s\n' "$l" | grep -qiE 'yi_us|cp125[58]'
  rc=$?
  if [ "$rc" = 0 ]; then say cp125x-locale present
  elif [ "$rc" != 1 ]; then say cp125x-locale error
  else
    found=absent
    for v in "${LANG:-}" "${LC_ALL:-}" "${LC_CTYPE:-}"; do
      case "$v" in *[Yy][Ii]_[Uu][Ss]* | *[Cc][Pp]125[58]*) found=present ;; esac
    done
    say cp125x-locale "$found"
  fi
fi
echo PROBES-DONE
PROBE
)

run=(docker run --rm --network none --cap-drop ALL --security-opt no-new-privileges)
if [ "${CHECK_PULL_NEVER:-}" = 1 ]; then
  run+=(--pull never)
fi
run+=(--entrypoint sh)

# Each check, the CVE it guards, and what a `present` answer means, in words.
checks=(sqlite3-program sqlite3-package dpkg-source-program dpkg-dev-package cp125x-locale)
declare -A cve=(
  [sqlite3-program]=CVE-2026-119586
  [sqlite3-package]=CVE-2026-119586
  [dpkg-source-program]=CVE-2026-91094
  [dpkg-dev-package]=CVE-2026-91094
  [cp125x-locale]=CVE-2026-146838
)
declare -A what=(
  [sqlite3-program]="the sqlite3 command-line program is on the PATH"
  [sqlite3-package]="the sqlite3 package is installed"
  [dpkg-source-program]="dpkg-source is on the PATH"
  [dpkg-dev-package]="the dpkg-dev package is installed"
  [cp125x-locale]="a yi_US, CP1255 or CP1258 locale is listed by locale -a or named in LANG, LC_ALL or LC_CTYPE"
)

failed=0
for image in "${@}"; do
  status=0
  output=$("${run[@]}" "$image" -c "$probe") || status=$?
  if [ "$status" -ne 0 ]; then
    echo "::error::docker run failed for ${image} (exit ${status}), so CVE-2026-119586, CVE-2026-91094 and CVE-2026-146838 were not proved out of reach"
    failed=1
    continue
  fi

  declare -A answer=()
  done_seen=0
  while IFS= read -r line; do
    if [ "$line" = PROBES-DONE ]; then
      done_seen=1
      continue
    fi
    name=${line%% *}
    state=${line#* }
    case "$state" in present | absent | error) ;; *) continue ;; esac
    [ -n "$name" ] && [ -n "${cve[$name]:-}" ] || continue
    # A check that answers twice keeps its worst answer.
    if [ "${answer[$name]:-absent}" = absent ]; then answer[$name]=$state; fi
  done <<<"$output"

  if [ "$done_seen" -ne 1 ]; then
    echo "::error::the checks in ${image} did not finish (no PROBES-DONE line), so CVE-2026-119586, CVE-2026-91094 and CVE-2026-146838 were not proved out of reach"
    failed=1
    unset answer
    continue
  fi

  clean=1
  for name in "${checks[@]}"; do
    case "${answer[$name]:-missing}" in
      absent) ;;
      present)
        echo "::error::${what[$name]} in ${image} (${cve[$name]})"
        clean=0
        ;;
      error)
        echo "::error::the ${name} check could not run in ${image} (dpkg-query, locale or grep is missing or failed), so ${cve[$name]} was not proved out of reach"
        clean=0
        ;;
      *)
        echo "::error::the ${name} check gave no answer in ${image}, so ${cve[$name]} was not proved out of reach"
        clean=0
        ;;
    esac
  done
  unset answer

  if [ "$clean" = 1 ]; then
    echo "${image}: no sqlite3 program or package, no dpkg-source or dpkg-dev, no yi_US/CP1255/CP1258 locale"
  else
    failed=1
  fi
done
exit "$failed"
