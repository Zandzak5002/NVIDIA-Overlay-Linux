#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
TMPHOME="$(mktemp -d "${TMPDIR:-/tmp}/nvidia-overlay-test.XXXXXX")"
cleanup() {
  rm -rf "$TMPHOME" "$ROOT/templates/__pycache__"
}
trap cleanup EXIT

FAKEBIN="$TMPHOME/fakebin"
mkdir -p "$FAKEBIN"
for cmd in mangohud socat nvidia-overlay-python vkcube; do
  printf '#!/bin/sh\nexit 0\n' > "$FAKEBIN/$cmd"
  chmod 755 "$FAKEBIN/$cmd"
done

run_installer() {
  env -u XDG_RUNTIME_DIR -u DBUS_SESSION_BUS_ADDRESS -u DISPLAY -u WAYLAND_DISPLAY \
    -u XDG_CURRENT_DESKTOP -u DESKTOP_SESSION -u NVIDIA_OVERLAY_DESKTOP \
    HOME="$TMPHOME" XDG_CONFIG_HOME="$TMPHOME/.config" XDG_DATA_HOME="$TMPHOME/.local/share" \
    PATH="$FAKEBIN:$ROOT:$PATH" \
    "$ROOT/install.sh" "$@"
}

fail() {
  printf 'FAIL: %s\n' "$*" >&2
  exit 1
}

assert_file() {
  [ -f "$1" ] || fail "missing file: $1"
}

assert_contains() {
  grep -qF -- "$2" "$1" || fail "expected '$2' in $1"
}

assert_not_exists() {
  [ ! -e "$1" ] || fail "unexpected path: $1"
}

run_installer --yes --no-shortcut --no-minecraft --no-env --no-packages --position top-left --preset nvidia >/dev/null

assert_file "$TMPHOME/.config/MangoHud/MangoHud.conf"
assert_file "$TMPHOME/.config/MangoHud/.generated-by-nvidia-overlay"
assert_file "$TMPHOME/.config/nvidia-overlay/settings.conf"
assert_file "$TMPHOME/.local/share/nvidia-overlay/toggle.sh"
assert_file "$TMPHOME/.local/share/nvidia-overlay/settings-gui.sh"
assert_file "$TMPHOME/.local/share/nvidia-overlay/settings-gui.py"
assert_file "$TMPHOME/.local/share/nvidia-overlay/settings_gui_model.py"
assert_file "$TMPHOME/.local/share/nvidia-overlay/gpu_monitor.py"
assert_file "$TMPHOME/.local/share/nvidia-overlay/app/install.sh"
assert_file "$TMPHOME/.local/share/applications/nvidia-overlay-settings.desktop"
assert_file "$TMPHOME/.local/share/applications/nvidia-overlay-monitor.desktop"
assert_file "$TMPHOME/.local/share/icons/hicolor/scalable/apps/nvidia-overlay.svg"
assert_file "$TMPHOME/.local/share/icons/hicolor/128x128/apps/nvidia-overlay.png"
assert_file "$TMPHOME/.local/bin/nvidia-overlay"
[ -x "$TMPHOME/.local/bin/nvidia-overlay" ] || fail "nvidia-overlay command is not executable"

assert_contains "$TMPHOME/.config/MangoHud/MangoHud.conf" "position=top-left"
assert_contains "$TMPHOME/.config/MangoHud/MangoHud.conf" "gpu_text=RTX 3050"
assert_contains "$TMPHOME/.config/nvidia-overlay/settings.conf" 'SHOW_SEPARATORS="1"'
assert_contains "$TMPHOME/.config/nvidia-overlay/settings.conf" 'LANGUAGE="en"'
assert_contains "$TMPHOME/.local/share/applications/nvidia-overlay-settings.desktop" "StartupWMClass=nvidia-overlay-settings"
assert_contains "$TMPHOME/.local/share/applications/nvidia-overlay-monitor.desktop" "--monitor"

if grep -qE '^[[:space:]]*#' "$TMPHOME/.config/MangoHud/MangoHud.conf" "$TMPHOME/.config/nvidia-overlay/settings.conf"; then
  fail "generated config files contain comments"
fi

run_installer --apply --no-shortcut --no-minecraft --no-env --no-packages >/dev/null
if ls "$TMPHOME/.config/MangoHud"/MangoHud.conf.bak* >/dev/null 2>&1; then
  fail "apply created a MangoHud backup"
fi

run_installer --yes --no-shortcut --no-minecraft --no-env --no-packages --position bottom-right --preset fps --lang nl --separators 0 >/dev/null
assert_contains "$TMPHOME/.config/MangoHud/MangoHud.conf" "position=bottom-right"
assert_contains "$TMPHOME/.config/nvidia-overlay/settings.conf" 'PRESET="fps"'
assert_contains "$TMPHOME/.config/nvidia-overlay/settings.conf" 'METRICS="fps"'
assert_contains "$TMPHOME/.config/nvidia-overlay/settings.conf" 'LANGUAGE="nl"'
assert_contains "$TMPHOME/.config/nvidia-overlay/settings.conf" 'SHOW_SEPARATORS="0"'

DOCTOR_OUT="$(run_installer --doctor 2>&1 || true)"
case "$DOCTOR_OUT" in
  *"Doctor:"*|*"Diagnose:"*) ;;
  *) fail "doctor did not print a summary" ;;
esac

PY="${PYTHON:-}"
if [ -z "$PY" ]; then
  if command -v nvidia-overlay-python >/dev/null 2>&1; then
    PY="$(command -v nvidia-overlay-python)"
  elif command -v python3 >/dev/null 2>&1; then
    PY="$(command -v python3)"
  fi
fi
if [ -n "$PY" ]; then
  "$PY" - "$ROOT/templates" "$TMPHOME/model-test.conf" <<'PY'
import os
import sys

sys.path.insert(0, sys.argv[1])
import gpu_monitor
import settings_gui_model as model

assert model.normalize_metrics("gpu_temp") == ["gpu_usage", "gpu_temp"]
assert model.normalize_metrics("fps_1pct") == ["fps", "fps_1pct"]
assert model.preset_for_metrics(model.METRICS_FPS) == "fps"
assert model.PRESETS["minimal"] == model.METRICS_MINIMAL
assert gpu_monitor.to_float("52") == 52.0
assert gpu_monitor.to_float("[N/A]") is None
pmon = "# gpu pid type sm mem enc dec jpg ofa command\n0 123 C+G 20 15 - - - - kwin_wayland\n0 456 G - - - - - - firefox\n"
parsed = gpu_monitor.parse_pmon(pmon)
assert [item["pid"] for item in parsed] == ["123", "456"]
assert parsed[0]["sm"] == 20.0 and parsed[0]["type"] == "C+G"
assert parsed[1]["sm"] is None
settings = model.default_settings()
settings.update(
    {
        "LANGUAGE": "nl",
        "POSITION": "bottom-center",
        "PRESET": "custom",
        "METRICS": "fps fps_1pct gpu_usage gpu_temp",
        "STYLE": "nvidia",
        "DESKTOP_OVERLAY": "1",
        "MONITOR": "1",
        "SHOW_LABELS": "0",
        "SHOW_SEPARATORS": "0",
        "ACCENT": "76b900",
        "FONT_SIZE": "22",
        "OFFSET_X": "20",
        "OFFSET_Y": "10",
    }
)
saved = model.save_settings(sys.argv[2], settings)
assert saved["ACCENT"] == "76B900"
loaded = model.parse_settings(sys.argv[2])
assert loaded["LANGUAGE"] == "nl"
assert loaded["POSITION"] == "bottom-center"
assert loaded["SHOW_SEPARATORS"] == "0"
assert loaded["MONITOR"] == "1"
assert loaded["METRICS"] == "fps fps_1pct gpu_usage gpu_temp"
assert loaded["DESKTOP_OVERLAY"] == "1"
print("model tests ok")
PY
fi

run_installer --uninstall --yes --no-env --purge --no-packages >/dev/null
assert_not_exists "$TMPHOME/.config/MangoHud/MangoHud.conf"
assert_not_exists "$TMPHOME/.config/MangoHud/.generated-by-nvidia-overlay"
assert_not_exists "$TMPHOME/.config/nvidia-overlay/settings.conf"
assert_not_exists "$TMPHOME/.local/share/nvidia-overlay"
assert_not_exists "$TMPHOME/.local/share/applications/nvidia-overlay-settings.desktop"
assert_not_exists "$TMPHOME/.local/share/applications/nvidia-overlay-monitor.desktop"
assert_not_exists "$TMPHOME/.local/share/icons/hicolor/scalable/apps/nvidia-overlay.svg"
assert_not_exists "$TMPHOME/.local/share/icons/hicolor/128x128/apps/nvidia-overlay.png"
assert_not_exists "$TMPHOME/.local/bin/nvidia-overlay"

printf 'All tests passed.\n'
