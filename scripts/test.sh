#!/usr/bin/env bash
# The whole test suite, each window test in a process of its own, like the app: one window each.
# Several windows in one process can crash Qt when one closes right after a page change and the
# CPU is busy. Nothing is run twice: a crash or a failure fails the suite.
#
#   scripts/test.sh -q       options go to pytest
#   PYTHON=python JOBS=1     the interpreter, and how many window tests run at once
set -uo pipefail
cd "$(dirname -- "${BASH_SOURCE[0]}")/.." || exit 2
PYTHON=${PYTHON:-python}
JOBS=${JOBS:-4}
WINDOWS=tests/test_qml.py
logs=$(mktemp -d) || exit 2
trap 'rm -r -- "$logs"' EXIT

result=0
"$PYTHON" -m pytest "$@" --ignore="$WINDOWS" tests > "$logs/rest" 2>&1 &
rest=$!

"$PYTHON" -m pytest --collect-only -q "$WINDOWS" > "$logs/list" || { cat "$logs/list"; exit 1; }
mapfile -t tests < <(grep '::' "$logs/list")
one() {
  local log
  log=$(mktemp "$1/run.XXXXXX")
  "${@:3}" "$2" > "$log" 2>&1 && return
  printf '\n== %s: exit %s\n' "$2" "$?"
  cat "$log"
  return 1
}
export -f one
printf '%s\0' "${tests[@]}" \
  | xargs -0 -P "$JOBS" -I{} bash -c 'one "$@"' _ "$logs" {} "$PYTHON" -m pytest "$@" || result=1
wait "$rest" || result=1
cat "$logs/rest"
echo "${#tests[@]} window tests, one process each: $( ((result)) && echo "see above" || echo passed)"
exit "$result"
