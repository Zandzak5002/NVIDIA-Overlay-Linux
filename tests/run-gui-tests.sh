#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
TMPCONFIG="$(mktemp -d "${TMPDIR:-/tmp}/nvidia-overlay-gui-test.XXXXXX")"
cleanup() {
  rm -rf "$TMPCONFIG" "$ROOT/templates/__pycache__"
}
trap cleanup EXIT

PY="${PYTHON:-}"
if [ -z "$PY" ]; then
  if command -v nvidia-overlay-python >/dev/null 2>&1; then
    PY="$(command -v nvidia-overlay-python)"
  elif [ -x "$HOME/.nix-profile/bin/nvidia-overlay-python" ]; then
    PY="$HOME/.nix-profile/bin/nvidia-overlay-python"
  elif command -v python3 >/dev/null 2>&1; then
    PY="$(command -v python3)"
  fi
fi
if [ -z "$PY" ]; then
  printf 'Skipping GUI tests: no Python with PyGObject found.\n'
  exit 0
fi

if [ -z "${DISPLAY:-}" ] && command -v xvfb-run >/dev/null 2>&1; then
  XDG_CONFIG_HOME="$TMPCONFIG" xvfb-run -a "$PY" "$ROOT/tests/gui-tests.py" "$ROOT"
elif [ -n "${DISPLAY:-}" ]; then
  XDG_CONFIG_HOME="$TMPCONFIG" GDK_BACKEND=x11 timeout 40 "$PY" "$ROOT/tests/gui-tests.py" "$ROOT"
else
  printf 'Skipping GUI tests: no DISPLAY and no xvfb-run available.\n'
fi
