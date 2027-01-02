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

PY="${PYTHON:-}"
if [ -z "$PY" ]; then
  if command -v nvidia-overlay-python >/dev/null 2>&1; then
    PY="$(command -v nvidia-overlay-python)"
  elif command -v python3 >/dev/null 2>&1; then
    PY="$(command -v python3)"
  fi
fi

run_installer() {
  env -u XDG_RUNTIME_DIR -u DBUS_SESSION_BUS_ADDRESS -u DISPLAY -u WAYLAND_DISPLAY \
    -u XDG_CURRENT_DESKTOP -u DESKTOP_SESSION -u NVIDIA_OVERLAY_DESKTOP \
    HOME="$TMPHOME" XDG_CONFIG_HOME="$TMPHOME/.config" XDG_DATA_HOME="$TMPHOME/.local/share" \
    PATH="$FAKEBIN:$ROOT:$PATH" NVIDIA_OVERLAY_PYTHON="${PY:-}" \
    NVIDIA_OVERLAY_POWER_DIR="$TMPHOME/.power" \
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
assert_file "$TMPHOME/.local/share/applications/nvidia-overlay-mini.desktop"
assert_file "$TMPHOME/.local/share/applications/nvidia-overlay-installer.desktop"
assert_file "$TMPHOME/.local/share/nvidia-overlay/installer-gui.py"
assert_file "$TMPHOME/.local/share/nvidia-overlay/installer-gui.sh"
assert_file "$TMPHOME/.local/share/bash-completion/completions/nvidia-overlay"
assert_file "$TMPHOME/.local/share/icons/hicolor/scalable/apps/nvidia-overlay.svg"
assert_file "$TMPHOME/.local/share/icons/hicolor/128x128/apps/nvidia-overlay.png"
assert_file "$TMPHOME/.local/bin/nvidia-overlay"
assert_file "$TMPHOME/.local/bin/nvidia-overlay-run"
assert_file "$TMPHOME/.local/share/nvidia-overlay/app/templates/steam_config.py"
[ -x "$TMPHOME/.local/bin/nvidia-overlay" ] || fail "nvidia-overlay command is not executable"
[ -x "$TMPHOME/.local/bin/nvidia-overlay-run" ] || fail "nvidia-overlay-run is not executable"

assert_contains "$TMPHOME/.config/MangoHud/MangoHud.conf" "position=top-left"
assert_contains "$TMPHOME/.config/MangoHud/MangoHud.conf" "gpu_text=RTX 3050"
assert_contains "$TMPHOME/.config/nvidia-overlay/settings.conf" 'SHOW_SEPARATORS="1"'
assert_contains "$TMPHOME/.config/nvidia-overlay/settings.conf" 'LANGUAGE="en"'
assert_contains "$TMPHOME/.local/share/applications/nvidia-overlay-settings.desktop" "StartupWMClass=nvidia-overlay-settings"
assert_contains "$TMPHOME/.local/share/applications/nvidia-overlay-monitor.desktop" "--monitor"
assert_contains "$TMPHOME/.local/share/applications/nvidia-overlay-mini.desktop" "--mini"
assert_contains "$TMPHOME/.local/share/applications/nvidia-overlay-installer.desktop" "installer-gui.sh"
assert_contains "$TMPHOME/.config/MangoHud/MangoHud.conf" "fps_metrics=0.01"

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

run_installer --yes --no-shortcut --no-minecraft --no-env --no-desktop --desktop-overlay 1 --no-packages --style nvidia --background-color 101820 --background-alpha 42 --text-color FFEEDD --accent 00ff00 --round-corners 12 --outline 2.5 --font-size 22 --offset-x 30 --offset-y 15 --screen 1 --show-labels 1 --separators 1 --power-limit 90 --temp-limit 80 --gpu-label TestGPU --pci-dev 0000:01:00.0 >/dev/null
assert_contains "$TMPHOME/.config/nvidia-overlay/settings.conf" 'STYLE="nvidia"'
assert_contains "$TMPHOME/.config/nvidia-overlay/settings.conf" 'BACKGROUND_COLOR="101820"'
assert_contains "$TMPHOME/.config/nvidia-overlay/settings.conf" 'BACKGROUND_ALPHA="42"'
assert_contains "$TMPHOME/.config/nvidia-overlay/settings.conf" 'TEXT_COLOR="FFEEDD"'
assert_contains "$TMPHOME/.config/nvidia-overlay/settings.conf" 'ACCENT="00FF00"'
assert_contains "$TMPHOME/.config/nvidia-overlay/settings.conf" 'ROUND_CORNERS="12"'
assert_contains "$TMPHOME/.config/nvidia-overlay/settings.conf" 'OUTLINE_THICKNESS="2.5"'
assert_contains "$TMPHOME/.config/nvidia-overlay/settings.conf" 'FONT_SIZE="22"'
assert_contains "$TMPHOME/.config/nvidia-overlay/settings.conf" 'MONITOR="1"'
assert_contains "$TMPHOME/.config/nvidia-overlay/settings.conf" 'DESKTOP_OVERLAY="1"'
assert_contains "$TMPHOME/.config/nvidia-overlay/settings.conf" 'GPU_PCI="0000:01:00.0"'
assert_contains "$TMPHOME/.config/nvidia-overlay/settings.conf" 'GPU_LABEL="TestGPU"'
assert_contains "$TMPHOME/.config/nvidia-overlay/settings.conf" 'POWER_LIMIT_PCT="90"'
assert_contains "$TMPHOME/.config/nvidia-overlay/settings.conf" 'TEMP_LIMIT_C="80"'
assert_contains "$TMPHOME/.config/MangoHud/MangoHud.conf" "background_alpha=0.42"
assert_contains "$TMPHOME/.config/MangoHud/MangoHud.conf" "background_color=101820"
assert_contains "$TMPHOME/.config/MangoHud/MangoHud.conf" "text_color=FFEEDD"
assert_contains "$TMPHOME/.config/MangoHud/MangoHud.conf" "gpu_color=00FF00"
assert_contains "$TMPHOME/.config/MangoHud/MangoHud.conf" "round_corners=12"
assert_contains "$TMPHOME/.config/MangoHud/MangoHud.conf" "text_outline_thickness=2.5"
assert_contains "$TMPHOME/.config/MangoHud/MangoHud.conf" "offset_x=-30"
assert_contains "$TMPHOME/.config/MangoHud/MangoHud.conf" "offset_y=-15"
assert_contains "$TMPHOME/.config/MangoHud/MangoHud.conf" "hud_no_margin"
assert_contains "$TMPHOME/.config/MangoHud/MangoHud.conf" "horizontal_stretch=0"
assert_contains "$TMPHOME/.config/MangoHud/MangoHud.conf" "fps=1"
assert_contains "$TMPHOME/.config/MangoHud/MangoHud.conf" "legacy_layout=0"
if grep -qE '^(gpu_stats|cpu_stats)=' "$TMPHOME/.config/MangoHud/MangoHud.conf"; then
  fail "disabled statistics should not be enabled in MangoHud config"
fi

run_installer --yes --no-shortcut --no-minecraft --no-env --no-packages --position top-right --offset-x 12 --offset-y 1 >/dev/null
assert_contains "$TMPHOME/.config/MangoHud/MangoHud.conf" "position=top-right"
assert_contains "$TMPHOME/.config/MangoHud/MangoHud.conf" "offset_x=-12"
assert_contains "$TMPHOME/.config/MangoHud/MangoHud.conf" "offset_y=1"

VERSION_OUT="$(run_installer --version)"
case "$VERSION_OUT" in
  "nvidia-overlay "*) ;;
  *) fail "unexpected version output: $VERSION_OUT" ;;
esac

JSON_OUT="$(run_installer --status --json)"
case "$JSON_OUT" in
  *'"version"'*'"metrics"'*'"paths"'*) ;;
  *) fail "status json incomplete" ;;
esac

run_installer --yes --no-shortcut --no-minecraft --no-env --no-packages --save-profile gaming --position top-left --preset minimal >/dev/null
assert_file "$TMPHOME/.config/nvidia-overlay/profiles/gaming.conf"
assert_contains "$TMPHOME/.config/nvidia-overlay/profiles/gaming.conf" 'PRESET="minimal"'
run_installer --yes --no-shortcut --no-minecraft --no-env --no-packages --position top-right --preset nvidia >/dev/null
run_installer --yes --no-shortcut --no-minecraft --no-env --no-packages --profile gaming >/dev/null
assert_contains "$TMPHOME/.config/nvidia-overlay/settings.conf" 'POSITION="top-left"'
assert_contains "$TMPHOME/.config/nvidia-overlay/settings.conf" 'PRESET="minimal"'
run_installer --export "$TMPHOME/exported.conf" >/dev/null
assert_file "$TMPHOME/exported.conf"
assert_contains "$TMPHOME/exported.conf" 'POSITION="top-left"'
run_installer --yes --no-shortcut --no-minecraft --no-env --no-packages --position bottom-right --preset full >/dev/null
assert_contains "$TMPHOME/.config/MangoHud/MangoHud.conf" "fps_metrics=avg,0.01,0.001"
assert_contains "$TMPHOME/.config/MangoHud/MangoHud.conf" "gpu_power_limit"
run_installer --yes --no-shortcut --no-minecraft --no-env --no-packages --import "$TMPHOME/exported.conf" >/dev/null
assert_contains "$TMPHOME/.config/nvidia-overlay/settings.conf" 'POSITION="top-left"'
assert_contains "$TMPHOME/.config/nvidia-overlay/settings.conf" 'PRESET="minimal"'
run_installer --yes --no-shortcut --no-minecraft --no-env --no-packages --reset >/dev/null
assert_contains "$TMPHOME/.config/nvidia-overlay/settings.conf" 'POSITION="top-left"'
assert_contains "$TMPHOME/.config/nvidia-overlay/settings.conf" 'PRESET="nvidia"'
assert_contains "$TMPHOME/.config/nvidia-overlay/settings.conf" 'BACKGROUND_ALPHA="auto"'
run_installer --delete-profile gaming >/dev/null
assert_not_exists "$TMPHOME/.config/nvidia-overlay/profiles/gaming.conf"

DOCTOR_OUT="$(run_installer --doctor 2>&1 || true)"
case "$DOCTOR_OUT" in
  *"Doctor:"*|*"Diagnose:"*) ;;
  *) fail "doctor did not print a summary" ;;
esac

if [ -n "$PY" ]; then
  "$PY" - "$ROOT/templates" "$TMPHOME/model-test.conf" <<'PY'
import os
import sys

sys.path.insert(0, sys.argv[1])
import gpu_monitor
import settings_gui_model as model
import steam_config

assert model.normalize_metrics("gpu_temp") == ["gpu_usage", "gpu_temp"]
assert model.normalize_metrics("fps_1pct") == ["fps", "fps_1pct"]
assert model.normalize_metrics("fps_avg") == ["fps", "fps_avg"]
assert model.normalize_metrics("fps_01") == ["fps", "fps_01"]
assert model.normalize_metrics("gpu_power_limit") == ["gpu_usage", "gpu_power_limit"]
assert model.normalize_metrics("gpu_temp fps") == ["gpu_usage", "gpu_temp", "fps"]
assert model.normalize_metrics("fps_1pct gpu_usage") == ["fps", "fps_1pct", "gpu_usage"]
assert model.normalize_metrics("frametime_graph") == ["fps", "frametime", "frametime_graph"]
assert model.normalize_metrics("gpu_mem_clock") == ["gpu_usage", "vram", "gpu_mem_clock"]
assert model.groups_in_order(["gpu_usage", "fps"]) == ["gpu", "fps"]
assert "fps_avg" in model.METRICS_FULL and "gpu_power_limit" in model.METRICS_FULL
assert model.preset_for_metrics(model.METRICS_FPS) == "fps"
assert model.PRESETS["minimal"] == model.METRICS_MINIMAL
assert gpu_monitor.to_float("52") == 52.0
assert gpu_monitor.to_float("[N/A]") is None
pmon = "# gpu pid type sm mem enc dec jpg ofa command\n0 123 C+G 20 15 - - - - kwin_wayland\n0 456 G - - - - - - firefox\n"
parsed = gpu_monitor.parse_pmon(pmon)
assert [item["pid"] for item in parsed] == ["123", "456"]
assert parsed[0]["sm"] == 20.0 and parsed[0]["type"] == "C+G"
assert parsed[1]["sm"] is None
vdf = """"UserLocalConfigStore"
{
	"Software"
	{
		"Valve"
		{
			"Steam"
			{
				"apps"
				{
					"730"
					{
						"LaunchOptions"		"-novid"
					}
					"570"
					{
						"cloud"
						{
							"enabled"		"1"
						}
					}
				}
			}
		}
	}
}
"""
updated, changed = steam_config.update_vdf_text(vdf, {"730": steam_config.AUTO, "570": steam_config.AUTO})
assert changed == {"730": "-novid", "570": None}, changed
assert "mangohud %command% -novid" in updated
assert updated.count("mangohud %command%") == 2
restored, _ = steam_config.update_vdf_text(updated, {"730": "-novid", "570": None})
assert restored == vdf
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
        "BACKGROUND_COLOR": "101820",
        "BACKGROUND_ALPHA": "42",
        "TEXT_COLOR": "ffeedd",
        "ROUND_CORNERS": "12",
        "OUTLINE_THICKNESS": "2.5",
        "POWER_LIMIT_PCT": "90",
        "TEMP_LIMIT_C": "80",
        "FONT_SIZE": "22",
        "OFFSET_X": "20",
        "OFFSET_Y": "10",
    }
)
saved = model.save_settings(sys.argv[2], settings)
assert saved["ACCENT"] == "76B900"
assert saved["BACKGROUND_COLOR"] == "101820"
assert saved["BACKGROUND_ALPHA"] == "42"
assert saved["TEXT_COLOR"] == "FFEEDD"
assert saved["ROUND_CORNERS"] == "12"
assert saved["OUTLINE_THICKNESS"] == "2.5"
assert saved["POWER_LIMIT_PCT"] == "90"
assert saved["TEMP_LIMIT_C"] == "80"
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

STEAM_APPS="$TMPHOME/.local/share/Steam/steamapps"
STEAM_CONFIG="$TMPHOME/.local/share/Steam/userdata/123/config/localconfig.vdf"
mkdir -p "$STEAM_APPS" "$(dirname "$STEAM_CONFIG")"
printf '"AppState"\n{\n\t"appid"\t\t"730"\n\t"name"\t\t"Counter-Strike 2"\n}\n' > "$STEAM_APPS/appmanifest_730.acf"
cat > "$STEAM_CONFIG" <<'EOF'
"UserLocalConfigStore"
{
	"Software"
	{
		"Valve"
		{
			"Steam"
			{
				"apps"
				{
					"730"
					{
						"LaunchOptions"		"-novid"
					}
				}
			}
		}
	}
}
EOF
if [ -n "$PY" ]; then
  run_installer --steam-apply >/dev/null
  assert_contains "$STEAM_CONFIG" "mangohud %command% -novid"
fi

run_installer --uninstall --yes --no-env --purge --no-packages >/dev/null
assert_not_exists "$TMPHOME/.config/MangoHud/MangoHud.conf"
assert_not_exists "$TMPHOME/.config/MangoHud/.generated-by-nvidia-overlay"
assert_not_exists "$TMPHOME/.config/nvidia-overlay/settings.conf"
assert_not_exists "$TMPHOME/.local/share/nvidia-overlay"
assert_not_exists "$TMPHOME/.local/share/applications/nvidia-overlay-settings.desktop"
assert_not_exists "$TMPHOME/.local/share/applications/nvidia-overlay-monitor.desktop"
assert_not_exists "$TMPHOME/.local/share/applications/nvidia-overlay-mini.desktop"
assert_not_exists "$TMPHOME/.local/share/applications/nvidia-overlay-installer.desktop"
assert_not_exists "$TMPHOME/.local/share/bash-completion/completions/nvidia-overlay"
assert_not_exists "$TMPHOME/.local/share/icons/hicolor/scalable/apps/nvidia-overlay.svg"
assert_not_exists "$TMPHOME/.local/share/icons/hicolor/128x128/apps/nvidia-overlay.png"
assert_not_exists "$TMPHOME/.local/bin/nvidia-overlay"
assert_not_exists "$TMPHOME/.local/bin/nvidia-overlay-run"
if [ -n "$PY" ]; then
  assert_contains "$STEAM_CONFIG" '"LaunchOptions"		"-novid"'
  if grep -q 'mangohud' "$STEAM_CONFIG"; then
    fail "uninstall did not revert Steam launch options"
  fi
fi

printf 'All tests passed.\n'
