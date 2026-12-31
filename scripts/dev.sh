#!/usr/bin/env bash
# Run from the development .venv without syncing it from PyPI, so the system's PySide6
# stays the one in use (a plain `uv run` or `uv sync` would add PyPI's PySide6 back).
# Builds the environment first (scripts/setup.sh) when it is missing or older than uv.lock. With no command,
# the desktop UI.
#
#   scripts/dev.sh                    unitdeck
#   scripts/dev.sh -v --db /tmp/t.db  unitdeck with these options
#   scripts/dev.sh pytest -q          the whole suite, the window tests in a process of their own
#   scripts/dev.sh pre-commit run -a  any command: ruff, mypy, pytest FILE, uv run ... (never syncs)
source "$(dirname -- "${BASH_SOURCE[0]}")/lib.sh"
help_option "$@"

if ! dev_env_ready || outdated "$VENV/pyvenv.cfg" "$ROOT/uv.lock"; then "$ROOT/scripts/setup.sh"; fi
export VIRTUAL_ENV=$VENV
export PATH=$VENV/bin:$PATH
export UV_PROJECT_ENVIRONMENT=$VENV
export UV_NO_SYNC=1  # `uv run` (and the pre-commit hooks) would add PyPI's PySide6 back
cd "$ROOT"
if (( $# == 0 )) || [[ $1 == -* ]]; then
  set -- unitdeck "$@"
fi
only_options() { local each; for each; do [[ $each == -* ]] || return 1; done; }
if [[ $1 == pytest ]] && only_options "${@:2}"; then
  # A window closed right after a page change can crash Qt when the CPU is busy; that must not
  # take the other tests with it.
  result=0
  "$@" --ignore=tests/test_qml.py tests || result=$?
  "$@" tests/test_qml.py || result=$?
  exit "$result"
fi
exec "$@"
