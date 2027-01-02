#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

for f in install.sh lib/*.sh templates/*.sh templates/*.sh.in templates/completion.bash tests/*.sh; do
  bash -n "$f"
done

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

if [ -n "$PY" ]; then
  "$PY" -m py_compile templates/settings_gui_model.py templates/settings-gui.py templates/installer-gui.py templates/gpu_monitor.py templates/dropdown.py templates/desktop-overlay.py templates/steam_config.py tests/gui-tests.py
  rm -rf templates/__pycache__ tests/__pycache__
fi

SC_FILES=(install.sh installer-gui.sh lib/*.sh templates/settings-gui.sh templates/completion.bash templates/configure.sh.in templates/toggle.sh.in templates/minecraft-wrapper.sh.in templates/start-desktop-overlay.sh.in templates/nvidia-overlay-cli.sh.in templates/run-wrapper.sh.in tests/*.sh)
if command -v shellcheck >/dev/null 2>&1; then
  shellcheck -s bash -x -S warning -e SC1090,SC2034 "${SC_FILES[@]}"
elif command -v nix >/dev/null 2>&1; then
  nix --extra-experimental-features 'nix-command flakes' shell nixpkgs#shellcheck -c shellcheck -s bash -x -S warning -e SC1090,SC2034 "${SC_FILES[@]}"
fi

if command -v nix >/dev/null 2>&1; then
  nix --extra-experimental-features 'nix-command flakes' flake check
fi

"$ROOT/tests/test-power-control.sh"

if [ "${NVIDIA_OVERLAY_SKIP_GUI:-0}" != "1" ]; then
  "$ROOT/tests/run-gui-tests.sh"
fi

printf 'All checks passed.\n'
