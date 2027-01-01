#!/run/current-system/sw/bin/bash

set -uo pipefail
export GDK_BACKEND=x11

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PY="$(command -v nvidia-overlay-python 2>/dev/null || true)"
if [ -z "$PY" ] && [ -x "$HOME/.nix-profile/bin/nvidia-overlay-python" ]; then
  PY="$HOME/.nix-profile/bin/nvidia-overlay-python"
fi
if [ -z "$PY" ]; then
  printf 'nvidia-overlay-python was not found. Run the installer again: %s/app/install.sh --apply\n' "$SCRIPT_DIR" >&2
  exit 1
fi
exec "$PY" "$SCRIPT_DIR/settings-gui.py" "$@"
