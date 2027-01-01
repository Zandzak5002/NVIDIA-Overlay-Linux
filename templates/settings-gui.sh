#!/run/current-system/sw/bin/bash
# Managed by nvidia-overlay: graphical settings (YAD / GTK).
# Start from the application menu ("NVIDIA-overlay settings").
set -uo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
APP_DIR="$SCRIPT_DIR/app"

# shellcheck source=app/lib/common.sh
. "$APP_DIR/lib/common.sh"
# shellcheck source=app/lib/config.sh
. "$APP_DIR/lib/config.sh"

CONFIG_HOME="${XDG_CONFIG_HOME:-$HOME/.config}"
SETTINGS_DIR="$CONFIG_HOME/nvidia-overlay"
SETTINGS_FILE="$SETTINGS_DIR/settings.conf"
MANGOHUD_CONF="$CONFIG_HOME/MangoHud/MangoHud.conf"

YAD="$(command -v yad 2>/dev/null || true)"
if [ -z "$YAD" ] && [ -x "$HOME/.nix-profile/bin/yad" ]; then
  YAD="$HOME/.nix-profile/bin/yad"
fi
if [ -z "$YAD" ]; then
  printf 'yad (graphical dialogs) was not found. Install with: nix profile add nixpkgs#yad\n' >&2
  exit 1
fi

load_settings

# Current form values (separate from saved settings so Cancel changes nothing).
form_position="$POSITION"
form_metrics="$METRICS"
form_label="$GPU_LABEL"
form_accent="$ACCENT"
form_font="$FONT_SIZE"
form_style="$STYLE"
form_desktop="$DESKTOP_OVERLAY"
form_labels="$SHOW_LABELS"
form_offset_x="$OFFSET_X"
form_offset_y="$OFFSET_Y"
saved_note=0

position_combo_values() {
  local current="$1" p item out="" first=1
  for p in $POSITIONS; do
    if [ "$p" = "$current" ]; then
      item="^$(position_label "$p") ($p)"
    else
      item="$(position_label "$p") ($p)"
    fi
    if [ "$first" = 1 ]; then out="$item"; first=0; else out="$out!$item"; fi
  done
  printf '%s' "$out"
}

metric_checked() {
  case " $1 " in
    *" $2 "*) printf 'TRUE' ;;
    *)        printf 'FALSE' ;;
  esac
}

show_error() {
  "$YAD" --error --title="NVIDIA-overlay" --width=520 --text="$1" >/dev/null 2>&1 || true
}

show_form() {
  local pos_values m style_values desktop_checked labels_checked title
  pos_values="$(position_combo_values "$form_position")"
  if [ "$form_style" = "nvidia" ]; then
    style_values="Clean (small, transparent, white)!^NVIDIA App (colored, green)"
  else
    style_values="^Clean (small, transparent, white)!NVIDIA App (colored, green)"
  fi
  if [ "$form_desktop" = "1" ]; then desktop_checked="TRUE"; else desktop_checked="FALSE"; fi
  if [ "$form_labels" = "1" ]; then labels_checked="TRUE"; else labels_checked="FALSE"; fi
  title="NVIDIA-overlay settings"
  if [ "$saved_note" = "1" ]; then
    title="NVIDIA-overlay settings  —  saved"
  fi
  local args=(
    --form
    --title="$title"
    --window-icon="preferences-desktop-display"
    --width=580
    --align=left
    --separator="|"
    --button="Save:0"
    --button="Defaults:3"
    --button="Cancel:1"
    --field="Position:CB" "$pos_values"
    --field="Style:CB" "$style_values"
    --field="Overlay over whole desktop / all apps (optional; always on top, extra compositing cost):CHK" "$desktop_checked"
    --field="Show labels (FPS, GPU, CPU, ...; off = values only):CHK" "$labels_checked"
  )
  for m in $ALL_METRICS; do
    args+=(--field="$(metric_label "$m"):CHK" "$(metric_checked "$form_metrics" "$m")")
  done
  args+=(--field="GPU name in HUD" "$form_label")
  args+=(--field="Accent color (hex, e.g. 76B900; white with Clean style)" "$form_accent")
  args+=(--field="Font size (8-64)" "$form_font")
  args+=(--field="Horizontal distance from edge (px)" "$form_offset_x")
  args+=(--field="Height / vertical distance from edge (px)" "$form_offset_y")

  "$YAD" "${args[@]}"
}

while true; do
  out="$(show_form)"
  rc=$?

  if [ "$rc" -eq 3 ]; then
    # Defaults (clean, top-left, NVIDIA App preset)
    form_position="top-left"
    form_metrics="$METRICS_NVIDIA"
    form_accent="76B900"
    form_font="20"
    form_style="clean"
    form_desktop="0"
    form_labels="1"
    form_offset_x="12"
    form_offset_y="12"
    saved_note=0
    continue
  fi
  if [ "$rc" -ne 0 ]; then
    exit 0   # Cancel or window closed
  fi

  # 24 fields: position text, style text, desktop checkbox, labels checkbox,
  # 15 statistic checkboxes, GPU name, accent, font size, offset-x, offset-y
  IFS='|' read -r pos_text style_text c_desktop c_labels \
    c_fps c_fps1 c_frametime c_graph c_gpu c_gtemp c_gclock c_mclock c_gpower c_gfan \
    c_vram c_cpu c_ctemp c_cclock c_ram \
    new_label new_accent new_font new_offset_x new_offset_y <<< "$out"

  names=(fps fps_1pct frametime frametime_graph gpu_usage gpu_temp gpu_clock gpu_mem_clock gpu_power gpu_fan vram cpu_usage cpu_temp cpu_clock ram)
  checks=("$c_fps" "$c_fps1" "$c_frametime" "$c_graph" "$c_gpu" "$c_gtemp" "$c_gclock" "$c_mclock" "$c_gpower" "$c_gfan" "$c_vram" "$c_cpu" "$c_ctemp" "$c_cclock" "$c_ram")
  new_metrics=""
  for i in "${!names[@]}"; do
    if [ "${checks[$i]}" = "TRUE" ]; then
      new_metrics+="${names[$i]} "
    fi
  done
  new_metrics="${new_metrics% }"

  new_position="$form_position"
  case "$pos_text" in
    *top-left*)      new_position="top-left" ;;
    *top-right*)     new_position="top-right" ;;
    *bottom-left*)   new_position="bottom-left" ;;
    *bottom-right*)  new_position="bottom-right" ;;
    *top-center*)    new_position="top-center" ;;
    *bottom-center*) new_position="bottom-center" ;;
  esac

  new_style="clean"
  case "$style_text" in
    *NVIDIA*|*nvidia*) new_style="nvidia" ;;
    *Clean*|*clean*)   new_style="clean" ;;
  esac
  if [ "$c_desktop" = "TRUE" ]; then new_desktop="1"; else new_desktop="0"; fi
  if [ "$c_labels" = "TRUE" ]; then new_labels="1"; else new_labels="0"; fi

  new_accent="${new_accent#\#}"
  new_accent="$(printf '%s' "$new_accent" | tr 'a-f' 'A-F')"
  new_font="${new_font// /}"
  new_offset_x="${new_offset_x// /}"
  new_offset_y="${new_offset_y// /}"

  # Remember the submitted values in case validation fails
  form_position="$new_position"
  form_metrics="$new_metrics"
  form_label="$new_label"
  form_accent="$new_accent"
  form_font="$new_font"
  form_style="$new_style"
  form_desktop="$new_desktop"
  form_labels="$new_labels"
  form_offset_x="$new_offset_x"
  form_offset_y="$new_offset_y"

  if [ -z "$new_metrics" ]; then
    show_error "Select at least one statistic."
    continue
  fi
  if ! [[ "$new_accent" =~ ^[0-9A-Fa-f]{6}$ ]]; then
    show_error "The accent color must be 6 hex digits, for example 76B900."
    continue
  fi
  if ! [[ "$new_font" =~ ^[0-9]+$ ]] || [ "$new_font" -lt 8 ] || [ "$new_font" -gt 64 ]; then
    show_error "The font size must be a number between 8 and 64."
    continue
  fi
  if ! [[ "$new_offset_x" =~ ^[0-9]+$ ]] || [ "$new_offset_x" -lt 0 ] || [ "$new_offset_x" -gt 5000 ] \
     || ! [[ "$new_offset_y" =~ ^[0-9]+$ ]] || [ "$new_offset_y" -lt 0 ] || [ "$new_offset_y" -gt 5000 ]; then
    show_error "The distances (height / horizontal) must be numbers between 0 and 5000 pixels."
    continue
  fi

  POSITION="$new_position"
  PRESET="custom"
  METRICS="$new_metrics"
  GPU_LABEL="$new_label"
  ACCENT="$new_accent"
  FONT_SIZE="$new_font"
  STYLE="$new_style"
  DESKTOP_OVERLAY="$new_desktop"
  SHOW_LABELS="$new_labels"
  OFFSET_X="$new_offset_x"
  OFFSET_Y="$new_offset_y"
  validate_settings

  if ! save_settings >/dev/null 2>&1; then
    show_error "Could not save $SETTINGS_FILE."
    continue
  fi

  LOG="${TMPDIR:-/tmp}/nvidia-overlay-gui.log"
  if ! "$APP_DIR/install.sh" --apply >"$LOG" 2>&1; then
    show_error "Applying the settings failed.
See the log file: $LOG

$(tail -n 10 "$LOG" 2>/dev/null)"
    continue
  fi

  # Keep the window open: reopen the form with the values that were just saved
  # (the title shows that saving succeeded).
  saved_note=1
  continue
done
