
POSITIONS="top-left top-right bottom-left bottom-right top-center bottom-center"
ALL_METRICS="fps fps_1pct fps_avg fps_01 frametime frametime_graph gpu_usage gpu_temp gpu_clock gpu_mem_clock gpu_power gpu_power_limit gpu_fan vram cpu_usage cpu_temp cpu_clock ram"

METRICS_NVIDIA="fps fps_1pct gpu_usage gpu_temp gpu_clock gpu_mem_clock gpu_power gpu_fan vram cpu_usage cpu_temp cpu_clock ram"
METRICS_MINIMAL="fps gpu_usage gpu_temp cpu_usage"
METRICS_FULL="fps fps_1pct fps_avg fps_01 frametime frametime_graph gpu_usage gpu_temp gpu_clock gpu_mem_clock gpu_power gpu_power_limit gpu_fan vram cpu_usage cpu_temp cpu_clock ram"
METRICS_FPS="fps"

metric_label() {
  case "$1" in
    fps)              printf 'FPS (current frames per second)' ;;
    fps_1pct)         printf '1%% low FPS (99%% FPS, like NVIDIA App)' ;;
    fps_avg)          printf 'Average FPS' ;;
    fps_01)           printf '0.1%% low FPS (99.9%% FPS)' ;;
    frametime)        printf 'Frametime in ms' ;;
    frametime_graph)  printf 'Frametime graph' ;;
    gpu_usage)        printf 'GPU usage (%%)' ;;
    gpu_temp)         printf 'GPU temperature' ;;
    gpu_clock)        printf 'GPU clock speed (MHz)' ;;
    gpu_mem_clock)    printf 'VRAM clock speed (MHz)' ;;
    gpu_power)        printf 'GPU power (W)' ;;
    gpu_power_limit)  printf 'GPU power limit (W)' ;;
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
  SETTINGS_VERSION="2"
  LANGUAGE="en"
  POSITION="top-left"
  PRESET="nvidia"
  METRICS="$METRICS_NVIDIA"
  GPU_PCI=""
  GPU_LABEL=""
  ACCENT="76B900"
  BACKGROUND_COLOR="000000"
  BACKGROUND_ALPHA="auto"
  TEXT_COLOR="FFFFFF"
  ROUND_CORNERS="4"
  OUTLINE_THICKNESS="1.0"
  FONT_SIZE="20"
  POWER_LIMIT_PCT="100"
  TEMP_LIMIT_C="0"
  OFFSET_X="12"
  OFFSET_Y="12"
  STYLE="clean"
  DESKTOP_OVERLAY="0"
  MONITOR="primary"
  SHOW_LABELS="1"
  SHOW_SEPARATORS="1"
}

load_settings() {
  settings_defaults
  if [ -f /etc/nvidia-overlay/settings.conf ]; then
    . /etc/nvidia-overlay/settings.conf
  fi
  if [ -f "$SETTINGS_FILE" ]; then
    local had_version=0
    if grep -q '^SETTINGS_VERSION=' "$SETTINGS_FILE" 2>/dev/null; then
      had_version=1
    fi
    . "$SETTINGS_FILE"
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

  case "$SHOW_SEPARATORS" in
    1|0) ;;
    yes|true|on) SHOW_SEPARATORS="1" ;;
    no|false|off|"") SHOW_SEPARATORS="0" ;;
    *) SHOW_SEPARATORS="1" ;;
  esac

  case "$LANGUAGE" in
    en|nl) ;;
    *) LANGUAGE="en" ;;
  esac

  case "$PRESET" in
    nvidia|minimal|full|fps|custom) ;;
    *) PRESET="custom" ;;
  esac

  ACCENT="${ACCENT#\#}"
  if ! [[ "$ACCENT" =~ ^[0-9A-Fa-f]{6}$ ]]; then
    warn "Invalid ACCENT color '$ACCENT'; using 76B900."
    ACCENT="76B900"
  fi
  ACCENT="$(printf '%s' "$ACCENT" | tr 'a-f' 'A-F')"

  BACKGROUND_COLOR="${BACKGROUND_COLOR#\#}"
  if ! [[ "$BACKGROUND_COLOR" =~ ^[0-9A-Fa-f]{6}$ ]]; then
    BACKGROUND_COLOR="000000"
  fi
  BACKGROUND_COLOR="$(printf '%s' "$BACKGROUND_COLOR" | tr 'a-f' 'A-F')"

  TEXT_COLOR="${TEXT_COLOR#\#}"
  if ! [[ "$TEXT_COLOR" =~ ^[0-9A-Fa-f]{6}$ ]]; then
    TEXT_COLOR="FFFFFF"
  fi
  TEXT_COLOR="$(printf '%s' "$TEXT_COLOR" | tr 'a-f' 'A-F')"

  if [ "$BACKGROUND_ALPHA" != "auto" ] && [ "$BACKGROUND_ALPHA" != "AUTO" ]; then
    if ! [[ "$BACKGROUND_ALPHA" =~ ^[0-9]+$ ]] || [ "$BACKGROUND_ALPHA" -gt 100 ]; then
      BACKGROUND_ALPHA="auto"
    fi
  else
    BACKGROUND_ALPHA="auto"
  fi

  if ! [[ "$ROUND_CORNERS" =~ ^[0-9]+$ ]] || [ "$ROUND_CORNERS" -gt 20 ]; then
    ROUND_CORNERS="4"
  fi

  if ! [[ "$OUTLINE_THICKNESS" =~ ^[0-9]+(\.[0-9]+)?$ ]]; then
    OUTLINE_THICKNESS="1.0"
  fi

  if ! [[ "$FONT_SIZE" =~ ^[0-9]+$ ]] || [ "$FONT_SIZE" -lt 8 ] || [ "$FONT_SIZE" -gt 64 ]; then
    FONT_SIZE="20"
  fi
  for m in OFFSET_X OFFSET_Y; do
    if ! [[ "${!m}" =~ ^[0-9]+$ ]]; then
      printf -v "$m" '%s' "12"
    fi
  done

  if ! [[ "$POWER_LIMIT_PCT" =~ ^[0-9]+$ ]] || [ "$POWER_LIMIT_PCT" -lt 50 ] || [ "$POWER_LIMIT_PCT" -gt 100 ]; then
    POWER_LIMIT_PCT="100"
  fi
  if ! [[ "$TEMP_LIMIT_C" =~ ^[0-9]+$ ]] || [ "$TEMP_LIMIT_C" -gt 100 ]; then
    TEMP_LIMIT_C="0"
  fi

  METRICS="$(normalize_metrics "$METRICS" 2>/dev/null || printf '%s' "$METRICS_NVIDIA")"
  [ -n "$METRICS" ] || METRICS="$METRICS_NVIDIA"
}

write_settings_file() {
  local file="$1"
  mkdir -p "$(dirname "$file")"
  SETTINGS_VERSION="2"
  cat > "$file" <<EOF
SETTINGS_VERSION="$SETTINGS_VERSION"
LANGUAGE="$LANGUAGE"
POSITION="$POSITION"
PRESET="$PRESET"
METRICS="$METRICS"
GPU_PCI="$GPU_PCI"
GPU_LABEL="$GPU_LABEL"
STYLE="$STYLE"
DESKTOP_OVERLAY="$DESKTOP_OVERLAY"
MONITOR="$MONITOR"
SHOW_LABELS="$SHOW_LABELS"
SHOW_SEPARATORS="$SHOW_SEPARATORS"
ACCENT="$ACCENT"
BACKGROUND_COLOR="$BACKGROUND_COLOR"
BACKGROUND_ALPHA="$BACKGROUND_ALPHA"
TEXT_COLOR="$TEXT_COLOR"
ROUND_CORNERS="$ROUND_CORNERS"
OUTLINE_THICKNESS="$OUTLINE_THICKNESS"
POWER_LIMIT_PCT="$POWER_LIMIT_PCT"
TEMP_LIMIT_C="$TEMP_LIMIT_C"
FONT_SIZE="$FONT_SIZE"
OFFSET_X="$OFFSET_X"
OFFSET_Y="$OFFSET_Y"
EOF
}

save_settings() {
  write_settings_file "$SETTINGS_FILE"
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
    fps)     printf '%s' "$METRICS_FPS" ;;
    *)       return 1 ;;
  esac
}

metric_group() {
  case "$1" in
    fps|fps_1pct|fps_avg|fps_01|frametime) printf 'fps' ;;
    frametime_graph) printf 'frametime_graph' ;;
    gpu_usage|gpu_temp|gpu_clock|gpu_mem_clock|gpu_power|gpu_power_limit|gpu_fan) printf 'gpu' ;;
    vram) printf 'vram' ;;
    cpu_usage|cpu_temp|cpu_clock) printf 'cpu' ;;
    ram) printf 'ram' ;;
    *) printf '%s' "$1" ;;
  esac
}

metric_group_order() {
  local m g seen=" "
  for m in $METRICS; do
    g="$(metric_group "$m")"
    case "$seen" in
      *" $g "*) ;;
      *) seen="$seen$g "; printf '%s ' "$g" ;;
    esac
  done
}

_insert_metric_dep() {
  local -n _metric_dep_array="$1"
  local dep="$2" family="$3" m
  for m in "${_metric_dep_array[@]}"; do
    [ "$m" = "$dep" ] && return 0
  done
  local idx="${#_metric_dep_array[@]}" i=0
  for m in "${_metric_dep_array[@]}"; do
    case " $family " in
      *" $m "*) idx="$i"; break ;;
    esac
    i=$((i + 1))
  done
  _metric_dep_array=("${_metric_dep_array[@]:0:idx}" "$dep" "${_metric_dep_array[@]:idx}")
}

normalize_metrics() {
  local raw="${*//,/ }" m t
  local tokens=() seen=" "
  local gpu_family="gpu_usage gpu_temp gpu_clock gpu_mem_clock gpu_power gpu_power_limit gpu_fan vram"
  local fps_family="fps fps_1pct fps_avg fps_01 frametime frametime_graph"
  local has_gpu=0 has_fps=0 has_graph=0 has_memclk=0

  for m in $raw; do
    if ! is_valid_metric "$m"; then
      printf 'Unknown statistic: %s\n' "$m" >&2
      return 1
    fi
    case "$seen" in
      *" $m "*) ;;
      *) seen="$seen$m "; tokens+=("$m") ;;
    esac
  done

  for m in "${tokens[@]}"; do
    case " $gpu_family " in *" $m "*) has_gpu=1 ;; esac
    case " $fps_family " in *" $m "*) has_fps=1 ;; esac
    [ "$m" = "gpu_mem_clock" ] && has_memclk=1
    [ "$m" = "frametime_graph" ] && has_graph=1
  done

  if [ "$has_memclk" = 1 ]; then
    _insert_metric_dep tokens vram "vram gpu_mem_clock"
  fi
  if [ "$has_gpu" = 1 ]; then
    _insert_metric_dep tokens gpu_usage "$gpu_family"
  fi
  if [ "$has_fps" = 1 ]; then
    _insert_metric_dep tokens fps "$fps_family"
  fi
  if [ "$has_graph" = 1 ]; then
    _insert_metric_dep tokens frametime "frametime frametime_graph"
  fi
  printf '%s' "${tokens[*]}"
}

build_mangohud_parts() {
  METRICS="$(normalize_metrics "$METRICS")"
  local metrics=" $METRICS " lines=""

  FRAMETIME=0
  FRAME_TIMING=0
  FPS_ENABLED=0
  GPU_STATS_ENABLED=0
  CPU_STATS_ENABLED=0
  VRAM_ENABLED=0
  RAM_ENABLED=0
  case "$metrics" in *" frametime "*) FRAMETIME=1 ;; esac
  case "$metrics" in *" frametime_graph "*) FRAME_TIMING=1 ;; esac

  case "$metrics" in
    *" fps "*)
      FPS_ENABLED=1
      lines+=$'fps_text=FPS\nhide_fps_superscript\n' ;;
  esac
  local fps_metrics=""
  case "$metrics" in *" fps_avg "*) fps_metrics="avg" ;; esac
  case "$metrics" in *" fps_1pct "*) fps_metrics="${fps_metrics:+$fps_metrics,}0.01" ;; esac
  case "$metrics" in *" fps_01 "*) fps_metrics="${fps_metrics:+$fps_metrics,}0.001" ;; esac
  case "$metrics" in *" gpu_usage "*)       GPU_STATS_ENABLED=1 ;; esac
  case "$metrics" in *" gpu_temp "*)        lines+=$'gpu_temp\n' ;; esac
  case "$metrics" in *" gpu_clock "*)       lines+=$'gpu_core_clock\n' ;; esac
  case "$metrics" in *" gpu_mem_clock "*)   lines+=$'gpu_mem_clock\n' ;; esac
  case "$metrics" in *" gpu_power "*)       lines+=$'gpu_power\n' ;; esac
  case "$metrics" in *" gpu_power_limit "*) lines+=$'gpu_power_limit\n' ;; esac
  case "$metrics" in *" gpu_fan "*)         lines+=$'gpu_fan\n' ;; esac
  case "$metrics" in *" vram "*)            VRAM_ENABLED=1 ;; esac
  case "$metrics" in *" cpu_usage "*)       CPU_STATS_ENABLED=1 ;; esac
  case "$metrics" in *" cpu_temp "*)        lines+=$'cpu_temp\n' ;; esac
  case "$metrics" in *" cpu_clock "*)       lines+=$'cpu_mhz\n' ;; esac
  case "$metrics" in *" ram "*)             RAM_ENABLED=1 ;; esac
  METRIC_LINES="${lines%$'\n'}"

  local order_lines="" group
  for group in $(metric_group_order); do
    case "$group" in
      fps)
        if [ "$FPS_ENABLED" = "1" ]; then
          order_lines+=$'fps=1\n'
          if [ -n "$fps_metrics" ]; then
            order_lines+="fps_metrics=$fps_metrics"$'\n'
          fi
        fi
        ;;
      frametime_graph)
        if [ "$FRAME_TIMING" = "1" ]; then
          order_lines+=$'frame_timing=1\n'
        fi
        ;;
      gpu)
        if [ "$GPU_STATS_ENABLED" = "1" ]; then
          order_lines+=$'gpu_stats=1\n'
        fi
        ;;
      vram)
        if [ "$VRAM_ENABLED" = "1" ]; then
          order_lines+=$'vram=1\n'
        fi
        ;;
      cpu)
        if [ "$CPU_STATS_ENABLED" = "1" ]; then
          order_lines+=$'cpu_stats=1\n'
        fi
        ;;
      ram)
        if [ "$RAM_ENABLED" = "1" ]; then
          order_lines+=$'ram=1\n'
        fi
        ;;
    esac
  done
  ORDER_LINES="${order_lines%$'\n'}"

  GPU_LINES=""
  if [ -n "$GPU_PCI" ]; then
    GPU_LINES+="pci_dev=$GPU_PCI"$'\n'
  fi
  if [ -n "$GPU_LABEL" ]; then
    GPU_LINES+="gpu_text=$GPU_LABEL"$'\n'
  fi
  GPU_LINES="${GPU_LINES%$'\n'}"

  local mx="$OFFSET_X" my="$OFFSET_Y"
  case "$POSITION" in
    top-center|bottom-center) mx=0 ;;
  esac
  case "$POSITION" in
    top-right|bottom-right) mx=$((0 - OFFSET_X)) ;;
  esac
  case "$POSITION" in
    bottom-left|bottom-right|bottom-center) my=$((0 - OFFSET_Y)) ;;
  esac
  MANGOHUD_OFFSET_X="$mx"
  MANGOHUD_OFFSET_Y="$my"

  local alpha_pct
  if [ "$STYLE" = "clean" ]; then
    EFFECTIVE_FONT_SIZE=$(( FONT_SIZE * 3 / 4 ))
    [ "$EFFECTIVE_FONT_SIZE" -ge 8 ] || EFFECTIVE_FONT_SIZE=8
    alpha_pct=0
  else
    EFFECTIVE_FONT_SIZE="$FONT_SIZE"
    alpha_pct=55
  fi
  if [ "$BACKGROUND_ALPHA" != "auto" ]; then
    alpha_pct="$BACKGROUND_ALPHA"
  fi
  MANGOHUD_BG_ALPHA="$(printf '%d.%02d' $((alpha_pct / 100)) $((alpha_pct % 100)))"

  if [ "$STYLE" = "clean" ]; then
    TEXT_OUTLINE_LINES=""
    GPU_COLOR="$TEXT_COLOR"
    VRAM_COLOR="$TEXT_COLOR"
    ENGINE_COLOR="$TEXT_COLOR"
    FRAMETIME_COLOR="$TEXT_COLOR"
    CPU_COLOR="$TEXT_COLOR"
    RAM_COLOR="$TEXT_COLOR"
    SEPARATOR_COLOR="$TEXT_COLOR"
  else
    case "$OUTLINE_THICKNESS" in
      0|0.0|0.00) TEXT_OUTLINE_LINES="" ;;
      *) TEXT_OUTLINE_LINES="text_outline"$'\n'"text_outline_color=000000"$'\n'"text_outline_thickness=$OUTLINE_THICKNESS" ;;
    esac
    GPU_COLOR="$ACCENT"
    VRAM_COLOR="$ACCENT"
    ENGINE_COLOR="$ACCENT"
    FRAMETIME_COLOR="$ACCENT"
    CPU_COLOR="$TEXT_COLOR"
    RAM_COLOR="$TEXT_COLOR"
    SEPARATOR_COLOR="$ACCENT"
  fi
}

generate_mangohud_conf() {
  build_mangohud_parts
  local tmp="${MANGOHUD_CONF}.tmp.$$"
  local marker
  marker="$(dirname "$MANGOHUD_CONF")/.generated-by-nvidia-overlay"
  mkdir -p "$(dirname "$MANGOHUD_CONF")"
  if [ -f "$MANGOHUD_CONF" ] && [ ! -f "$marker" ] \
     && ! grep -q 'Generated by nvidia-overlay' "$MANGOHUD_CONF" 2>/dev/null; then
    backup_file "$MANGOHUD_CONF"
  fi
  render_template "$TEMPLATES_DIR/MangoHud.conf.in" \
    POSITION MANGOHUD_OFFSET_X MANGOHUD_OFFSET_Y EFFECTIVE_FONT_SIZE MANGOHUD_BG_ALPHA TEXT_OUTLINE_LINES \
    GPU_COLOR VRAM_COLOR ENGINE_COLOR FRAMETIME_COLOR CPU_COLOR RAM_COLOR SEPARATOR_COLOR \
    ROUND_CORNERS BACKGROUND_COLOR TEXT_COLOR \
    FPS_ENABLED GPU_STATS_ENABLED CPU_STATS_ENABLED ORDER_LINES \
    GPU_LINES FRAMETIME FRAME_TIMING METRIC_LINES \
    > "$tmp"
  mv "$tmp" "$MANGOHUD_CONF"
  : > "$marker"
  ok "MangoHud configuration written: $MANGOHUD_CONF"
}


wizard_language() {
  header "$(t wizard_language_header)"
  printf '    1) English\n    2) Nederlands\n'
  local default=1 choice
  [ "$LANGUAGE" = "nl" ] && default=2
  choice="$(ask_choice "$default")"
  case "$choice" in
    2) LANGUAGE="nl" ;;
    *) LANGUAGE="en" ;;
  esac
}

wizard_position() {
  header "$(t wizard_position_header)"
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
  header "$(t wizard_metrics_header)"
  t wizard_metrics_menu
  local default=1 choice m label metrics=""
  case "$PRESET" in
    minimal) default=2 ;;
    full)    default=3 ;;
    fps)     default=4 ;;
    custom)  default=5 ;;
    *)       default=1 ;;
  esac
  choice="$(ask_choice "$default")"
  case "$choice" in
    1) PRESET="nvidia";  METRICS="$METRICS_NVIDIA" ;;
    2) PRESET="minimal"; METRICS="$METRICS_MINIMAL" ;;
    3) PRESET="full";    METRICS="$METRICS_FULL" ;;
    4) PRESET="fps";     METRICS="$METRICS_FPS" ;;
    5)
      PRESET="custom"
      header "$(t wizard_custom_header)"
      for m in $ALL_METRICS; do
        label="$(metric_label "$m")"
        case " $METRICS " in
          *" $m "*) if ask_yes_no "$label" y; then metrics="$metrics $m"; fi ;;
          *)        if ask_yes_no "$label" n; then metrics="$metrics $m"; fi ;;
        esac
      done
      if [ -z "$metrics" ]; then
        warn "$(t wizard_no_metrics)"
        metrics="$METRICS_NVIDIA"
        PRESET="nvidia"
      fi
      METRICS="${metrics# }"
      ;;
    *) PRESET="nvidia"; METRICS="$METRICS_NVIDIA" ;;
  esac
}
