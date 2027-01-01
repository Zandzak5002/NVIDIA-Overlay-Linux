# shellcheck shell=bash
# Settings, presets and generation of MangoHud.conf.

POSITIONS="top-left top-right bottom-left bottom-right top-center bottom-center"
ALL_METRICS="fps fps_1pct frametime frametime_graph gpu_usage gpu_temp gpu_clock gpu_mem_clock gpu_power gpu_fan vram cpu_usage cpu_temp cpu_clock ram"

METRICS_NVIDIA="fps fps_1pct gpu_usage gpu_temp gpu_clock gpu_mem_clock gpu_power gpu_fan vram cpu_usage cpu_temp cpu_clock ram"
METRICS_MINIMAL="fps gpu_usage gpu_temp cpu_usage"
METRICS_FULL="fps fps_1pct frametime frametime_graph gpu_usage gpu_temp gpu_clock gpu_mem_clock gpu_power gpu_fan vram cpu_usage cpu_temp cpu_clock ram"

metric_label() {
  case "$1" in
    fps)              printf 'FPS (current frames per second)' ;;
    fps_1pct)         printf '1%% low FPS (99%% FPS, like NVIDIA App)' ;;
    frametime)        printf 'Frametime in ms' ;;
    frametime_graph)  printf 'Frametime graph' ;;
    gpu_usage)        printf 'GPU usage (%%)' ;;
    gpu_temp)         printf 'GPU temperature' ;;
    gpu_clock)        printf 'GPU clock speed (MHz)' ;;
    gpu_mem_clock)    printf 'VRAM clock speed (MHz)' ;;
    gpu_power)        printf 'GPU power (W)' ;;
    gpu_fan)          printf 'GPU fan speed (%% FAN)' ;;
    vram)             printf 'VRAM usage' ;;
    cpu_usage)        printf 'CPU usage (%%)' ;;
    cpu_temp)         printf 'CPU temperature' ;;
    cpu_clock)        printf 'CPU clock speed (MHz)' ;;
    ram)              printf 'RAM usage' ;;
    *)                printf '%s' "$1" ;;
  esac
}

position_label() {
  case "$1" in
    top-left)      printf 'top left' ;;
    top-right)     printf 'top right' ;;
    bottom-left)   printf 'bottom left' ;;
    bottom-right)  printf 'bottom right' ;;
    top-center)    printf 'top center' ;;
    bottom-center) printf 'bottom center' ;;
    *)             printf '%s' "$1" ;;
  esac
}

settings_defaults() {
  POSITION="top-left"
  PRESET="nvidia"
  METRICS="$METRICS_NVIDIA"
  GPU_PCI=""
  GPU_LABEL=""
  ACCENT="76B900"
  FONT_SIZE="20"
  OFFSET_X="12"
  OFFSET_Y="12"
  STYLE="clean"
  # Off by default since v2: the desktop overlay costs extra KWin compositing
  # and can block direct scan-out. MangoHud (in-game) is the lightweight default.
  DESKTOP_OVERLAY="0"
  MONITOR="primary"
  SHOW_LABELS="1"
  SETTINGS_VERSION="2"
}

load_settings() {
  settings_defaults
  if [ -f "$SETTINGS_FILE" ]; then
    local had_version=0
    if grep -q '^SETTINGS_VERSION=' "$SETTINGS_FILE" 2>/dev/null; then
      had_version=1
    fi
    # shellcheck disable=SC1090
    . "$SETTINGS_FILE"
    # Migration of old installations (without SETTINGS_VERSION): the old
    # default had DESKTOP_OVERLAY set to 1; disable it once.
    # If the user wants it on, they can enable it in the GUI (which saves
    # SETTINGS_VERSION=2, so it stays on afterwards).
    if [ "$had_version" = "0" ] && [ "${DESKTOP_OVERLAY:-0}" = "1" ]; then
      DESKTOP_OVERLAY="0"
    fi
  fi
  SETTINGS_VERSION="2"
  validate_settings
}

validate_settings() {
  local m
  case " $POSITIONS " in
    *" $POSITION "*) ;;
    *) warn "Unknown position '$POSITION'; using top-left."; POSITION="top-left" ;;
  esac

  case "$STYLE" in
    clean|nvidia) ;;
    *) warn "Unknown style '$STYLE'; using clean."; STYLE="clean" ;;
  esac

  case "$DESKTOP_OVERLAY" in
    1|0) ;;
    yes|true|on) DESKTOP_OVERLAY="1" ;;
    no|false|off|"") DESKTOP_OVERLAY="0" ;;
    *) DESKTOP_OVERLAY="0" ;;
  esac

  if ! [[ "$MONITOR" =~ ^(primary|[0-9]+)$ ]]; then
    MONITOR="primary"
  fi

  case "$SHOW_LABELS" in
    1|0) ;;
    yes|true|on) SHOW_LABELS="1" ;;
    no|false|off|"") SHOW_LABELS="0" ;;
    *) SHOW_LABELS="1" ;;
  esac

  ACCENT="${ACCENT#\#}"
  if ! [[ "$ACCENT" =~ ^[0-9A-Fa-f]{6}$ ]]; then
    warn "Invalid ACCENT color '$ACCENT'; using 76B900."
    ACCENT="76B900"
  fi
  ACCENT="$(printf '%s' "$ACCENT" | tr 'a-f' 'A-F')"

  if ! [[ "$FONT_SIZE" =~ ^[0-9]+$ ]] || [ "$FONT_SIZE" -lt 8 ] || [ "$FONT_SIZE" -gt 64 ]; then
    FONT_SIZE="20"
  fi
  for m in OFFSET_X OFFSET_Y; do
    if ! [[ "${!m}" =~ ^[0-9]+$ ]]; then
      printf -v "$m" '%s' "12"
    fi
  done

  METRICS="$(normalize_metrics "$METRICS" 2>/dev/null || printf '%s' "$METRICS_NVIDIA")"
  [ -n "$METRICS" ] || METRICS="$METRICS_NVIDIA"
}

save_settings() {
  mkdir -p "$SETTINGS_DIR"
  SETTINGS_VERSION="2"
  cat > "$SETTINGS_FILE" <<EOF
# nvidia-overlay settings
#
# Edit these values and then run:  ./install.sh --apply
# Or run ./install.sh --reconfigure for an interactive wizard.
SETTINGS_VERSION="$SETTINGS_VERSION"

# Where the HUD is placed: top-left | top-right | bottom-left | bottom-right | top-center | bottom-center
POSITION="$POSITION"

# Preset: nvidia | minimal | full | custom  (informational only; METRICS is authoritative)
PRESET="$PRESET"

# Which statistics are shown (comma or space separated):
#   fps fps_1pct frametime frametime_graph gpu_usage gpu_temp gpu_clock gpu_mem_clock
#   gpu_power gpu_fan vram cpu_usage cpu_temp cpu_clock ram
METRICS="$METRICS"

# Auto-detected NVIDIA GPU (leave empty for no filter / all GPUs)
GPU_PCI="$GPU_PCI"
GPU_LABEL="$GPU_LABEL"

# Style:
#   clean  = small, transparent, white text (like the NVIDIA App screenshot)
#   nvidia = colored labels on a dark bar (NVIDIA green)
STYLE="$STYLE"

# Overlay across the whole desktop / all apps (always on top): 1 = on, 0 = off
# Default is 0 (off): the desktop overlay costs extra compositing/scan-out.
# MangoHud in games is the lightweight default; set 1 or tick the box in the
# GUI if you want the always-on-top overlay anyway.
DESKTOP_OVERLAY="$DESKTOP_OVERLAY"

# Monitor for the desktop overlay: primary or a screen number (0, 1, ...)
MONITOR="$MONITOR"

# Show labels (FPS, GPU, CPU, ...) in the desktop overlay: 1 = on, 0 = values only
SHOW_LABELS="$SHOW_LABELS"

# Appearance
ACCENT="$ACCENT"          # hex color without # (only used with STYLE=nvidia)
FONT_SIZE="$FONT_SIZE"
OFFSET_X="$OFFSET_X"
OFFSET_Y="$OFFSET_Y"
EOF
  ok "Settings saved: $SETTINGS_FILE"
}

is_valid_position() {
  case " $POSITIONS " in *" $1 "*) return 0 ;; *) return 1 ;; esac
}

is_valid_metric() {
  case " $ALL_METRICS " in *" $1 "*) return 0 ;; *) return 1 ;; esac
}

preset_to_metrics() {
  case "$1" in
    nvidia)  printf '%s' "$METRICS_NVIDIA" ;;
    minimal) printf '%s' "$METRICS_MINIMAL" ;;
    full)    printf '%s' "$METRICS_FULL" ;;
    *)       return 1 ;;
  esac
}

# Normalize a metric list: validate, add required dependencies
# (e.g. VRAM needs gpu_usage) and order it consistently.
normalize_metrics() {
  local raw="${*//,/ }" m
  local input=" $raw "
  local add

  for m in $input; do
    if ! is_valid_metric "$m"; then
      printf 'Unknown statistic: %s\n' "$m" >&2
      return 1
    fi
  done

  # gpu_mem_clock is shown with VRAM and requires vram
  case "$input" in
    *" gpu_mem_clock "*) input="$input vram " ;;
  esac
  # all GPU statistics and VRAM require gpu_stats
  case "$input" in
    *" gpu_usage "*|*" gpu_temp "*|*" gpu_clock "*|*" gpu_mem_clock "*|*" gpu_power "*|*" gpu_fan "*|*" vram "*)
      input="$input gpu_usage " ;;
  esac
  # 1% low and frametime belong to the FPS row
  case "$input" in
    *" fps_1pct "*) input="$input fps " ;;
  esac
  case "$input" in
    *" frametime "*) input="$input fps " ;;
  esac

  add=""
  for m in $ALL_METRICS; do
    case "$input" in
      *" $m "*) add="$add $m" ;;
    esac
  done
  printf '%s' "${add# }"
}

# Build the MangoHud lines for the current METRICS, GPU and settings.
build_mangohud_parts() {
  METRICS="$(normalize_metrics "$METRICS")"
  local metrics=" $METRICS " lines=""

  FRAMETIME=0
  FRAME_TIMING=0
  case "$metrics" in *" frametime "*) FRAMETIME=1 ;; esac
  case "$metrics" in *" frametime_graph "*) FRAME_TIMING=1 ;; esac

  case "$metrics" in
    *" fps "*)
      lines+=$'fps\nfps_text=FPS\nhide_fps_superscript\n' ;;
  esac
  case "$metrics" in *" fps_1pct "*)        lines+=$'fps_metrics=0.01\n' ;; esac
  case "$metrics" in *" gpu_usage "*)       lines+=$'gpu_stats\n' ;; esac
  case "$metrics" in *" gpu_temp "*)        lines+=$'gpu_temp\n' ;; esac
  case "$metrics" in *" gpu_clock "*)       lines+=$'gpu_core_clock\n' ;; esac
  case "$metrics" in *" gpu_mem_clock "*)   lines+=$'gpu_mem_clock\n' ;; esac
  case "$metrics" in *" gpu_power "*)       lines+=$'gpu_power\n' ;; esac
  case "$metrics" in *" gpu_fan "*)         lines+=$'gpu_fan\n' ;; esac
  case "$metrics" in *" vram "*)            lines+=$'vram\n' ;; esac
  case "$metrics" in *" cpu_usage "*)       lines+=$'cpu_stats\n' ;; esac
  case "$metrics" in *" cpu_temp "*)        lines+=$'cpu_temp\n' ;; esac
  case "$metrics" in *" cpu_clock "*)       lines+=$'cpu_mhz\n' ;; esac
  case "$metrics" in *" ram "*)             lines+=$'ram\n' ;; esac
  METRIC_LINES="${lines%$'\n'}"

  GPU_LINES=""
  if [ -n "$GPU_PCI" ]; then
    GPU_LINES+="pci_dev=$GPU_PCI"$'\n'
  fi
  if [ -n "$GPU_LABEL" ]; then
    GPU_LINES+="gpu_text=$GPU_LABEL"$'\n'
  fi
  GPU_LINES="${GPU_LINES%$'\n'}"

  # Style-specific MangoHud settings
  if [ "$STYLE" = "clean" ]; then
    EFFECTIVE_FONT_SIZE=$(( FONT_SIZE * 3 / 4 ))
    [ "$EFFECTIVE_FONT_SIZE" -ge 8 ] || EFFECTIVE_FONT_SIZE=8
    BACKGROUND_ALPHA="0"
    TEXT_OUTLINE_LINES=""
    GPU_COLOR="FFFFFF"
    VRAM_COLOR="FFFFFF"
    ENGINE_COLOR="FFFFFF"
    FRAMETIME_COLOR="FFFFFF"
    CPU_COLOR="FFFFFF"
    RAM_COLOR="FFFFFF"
    SEPARATOR_COLOR="000000"
  else
    EFFECTIVE_FONT_SIZE="$FONT_SIZE"
    BACKGROUND_ALPHA="0.55"
    TEXT_OUTLINE_LINES=$'text_outline\ntext_outline_color=000000\ntext_outline_thickness=1.0'
    GPU_COLOR="$ACCENT"
    VRAM_COLOR="$ACCENT"
    ENGINE_COLOR="$ACCENT"
    FRAMETIME_COLOR="$ACCENT"
    CPU_COLOR="FFFFFF"
    RAM_COLOR="FFFFFF"
    SEPARATOR_COLOR="$ACCENT"
  fi
}

generate_mangohud_conf() {
  build_mangohud_parts
  local tmp="${MANGOHUD_CONF}.tmp.$$"
  mkdir -p "$(dirname "$MANGOHUD_CONF")"
  if [ -f "$MANGOHUD_CONF" ] && ! grep -q 'Generated by nvidia-overlay' "$MANGOHUD_CONF" 2>/dev/null; then
    backup_file "$MANGOHUD_CONF"
  fi
  render_template "$TEMPLATES_DIR/MangoHud.conf.in" \
    POSITION OFFSET_X OFFSET_Y EFFECTIVE_FONT_SIZE BACKGROUND_ALPHA TEXT_OUTLINE_LINES \
    GPU_COLOR VRAM_COLOR ENGINE_COLOR FRAMETIME_COLOR CPU_COLOR RAM_COLOR SEPARATOR_COLOR \
    GPU_LINES FRAMETIME FRAME_TIMING METRIC_LINES \
    > "$tmp"
  mv "$tmp" "$MANGOHUD_CONF"
  ok "MangoHud configuration written: $MANGOHUD_CONF"
}

# --- Interactive wizard ---

wizard_position() {
  header "Where should the HUD be placed?"
  local i=1 p default=1 choice
  for p in $POSITIONS; do
    if [ "$p" = "$POSITION" ]; then default="$i"; fi
    printf '    %d) %s (%s)\n' "$i" "$(position_label "$p")" "$p"
    i=$((i + 1))
  done
  choice="$(ask_choice "$default")"
  if [[ "$choice" =~ ^[0-9]+$ ]] && [ "$choice" -ge 1 ] && [ "$choice" -le 6 ]; then
    i=1
    for p in $POSITIONS; do
      if [ "$i" -eq "$choice" ]; then POSITION="$p"; break; fi
      i=$((i + 1))
    done
  fi
}

wizard_metrics() {
  header "Which statistics should the HUD show?"
  cat <<'EOF'
    1) NVIDIA App style (recommended): FPS, 1% low, GPU usage/temp/clock/power/fan,
       VRAM, CPU usage/temp/clock, RAM
    2) Minimal: FPS, GPU usage, GPU temp, CPU usage
    3) Full: everything including frametime (ms) and frametime graph
    4) Custom: choose each statistic yourself
EOF
  local default=1 choice m label metrics=""
  case "$PRESET" in
    minimal) default=2 ;;
    full)    default=3 ;;
    custom)  default=4 ;;
    *)       default=1 ;;
  esac
  choice="$(ask_choice "$default")"
  case "$choice" in
    1) PRESET="nvidia";  METRICS="$METRICS_NVIDIA" ;;
    2) PRESET="minimal"; METRICS="$METRICS_MINIMAL" ;;
    3) PRESET="full";    METRICS="$METRICS_FULL" ;;
    4)
      PRESET="custom"
      header "Choose per statistic (y/n)"
      for m in $ALL_METRICS; do
        label="$(metric_label "$m")"
        case " $METRICS " in
          *" $m "*) if ask_yes_no "$label" y; then metrics="$metrics $m"; fi ;;
          *)        if ask_yes_no "$label" n; then metrics="$metrics $m"; fi ;;
        esac
      done
      if [ -z "$metrics" ]; then
        warn "No statistics selected; using the NVIDIA App preset."
        metrics="$METRICS_NVIDIA"
        PRESET="nvidia"
      fi
      METRICS="${metrics# }"
      ;;
    *) PRESET="nvidia"; METRICS="$METRICS_NVIDIA" ;;
  esac
}
