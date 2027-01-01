#!/run/current-system/sw/bin/bash

set -uo pipefail
export GDK_BACKEND=x11

DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PYFILE=""
if [ -f "$DIR/installer-gui.py" ]; then
  PYFILE="$DIR/installer-gui.py"
elif [ -f "$DIR/templates/installer-gui.py" ]; then
  PYFILE="$DIR/templates/installer-gui.py"
elif [ -f "$DIR/app/templates/installer-gui.py" ]; then
  PYFILE="$DIR/app/templates/installer-gui.py"
fi
if [ -z "$PYFILE" ]; then
  printf 'installer-gui.py was not found next to %s.\n' "$DIR" >&2
  exit 1
fi

PY="$(command -v nvidia-overlay-python 2>/dev/null || true)"
if [ -z "$PY" ] && [ -x "$HOME/.nix-profile/bin/nvidia-overlay-python" ]; then
  PY="$HOME/.nix-profile/bin/nvidia-overlay-python"
fi
if [ -z "$PY" ]; then
  FL=""
  if [ -f "$DIR/flake.nix" ]; then
    FL="$DIR"
  elif [ -f "$DIR/app/flake.nix" ]; then
    FL="$DIR/app"
  fi
  if [ -n "$FL" ] && command -v nix >/dev/null 2>&1; then
    nix --extra-experimental-features "nix-command flakes" profile add "path:$FL#overlay-python" >/dev/null 2>&1 || true
    PY="$(command -v nvidia-overlay-python 2>/dev/null || true)"
    if [ -z "$PY" ] && [ -x "$HOME/.nix-profile/bin/nvidia-overlay-python" ]; then
      PY="$HOME/.nix-profile/bin/nvidia-overlay-python"
    fi
  fi
fi
if [ -z "$PY" ]; then
  printf 'nvidia-overlay-python was not found. Run ./install.sh --apply once to install the GTK runtime.\n' >&2
  exit 1
fi
exec "$PY" "$PYFILE" "$@"
