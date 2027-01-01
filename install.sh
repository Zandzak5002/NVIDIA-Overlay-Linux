#!/run/current-system/sw/bin/bash

set -uo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
TEMPLATES_DIR="$SCRIPT_DIR/templates"

. "$SCRIPT_DIR/lib/common.sh"
. "$SCRIPT_DIR/lib/i18n.sh"
. "$SCRIPT_DIR/lib/gpu.sh"
. "$SCRIPT_DIR/lib/config.sh"
. "$SCRIPT_DIR/lib/packages.sh"
. "$SCRIPT_DIR/lib/env.sh"
. "$SCRIPT_DIR/lib/shortcut.sh"
. "$SCRIPT_DIR/lib/minecraft.sh"
. "$SCRIPT_DIR/lib/desktop.sh"
. "$SCRIPT_DIR/lib/steam.sh"
. "$SCRIPT_DIR/lib/doctor.sh"

usage() {
  cat <<'EOF'
nvidia-overlay: NVIDIA App-style performance overlay on NixOS (MangoHud)

Usage: ./install.sh [options]

Without options, an interactive wizard asks for language, position and statistics.

Actions:
  --reconfigure, -c     Run the wizard again (language, position + statistics)
  --gui                 Open the graphical settings app
  --monitor             Open the graphical settings app on the GPU monitor tab
  --apply               Apply ~/.config/nvidia-overlay/settings.conf without questions
  --status              Show current GPU, settings, HUD and shortcut
  --doctor              Run a full diagnostic of the installation
  --steam               Show step-by-step Steam launch options help
  --uninstall           Remove the overlay integration (packages are kept)
  --uninstall --purge   Remove the integration and packages added to your nix profile
  -h, --help            This help

Settings (skip wizard questions; can be combined with --yes):
  --yes, -y             Do not ask questions; use defaults/saved values
  --lang LANG           Interface language: en (default) or nl
  --position POS        top-left | top-right | bottom-left | bottom-right |
                        top-center | bottom-center
  --preset PRESET       nvidia | minimal | full | fps | custom
  --metrics LIST        Comma or space separated statistics:
                        fps fps_1pct frametime frametime_graph gpu_usage gpu_temp
                        gpu_clock gpu_mem_clock gpu_power gpu_fan vram
                        cpu_usage cpu_temp cpu_clock ram
  --separators BOOL     1/on or 0/off: show | separators in values-only HUD
  --gpu-label TEXT      Name in the HUD (default automatic, e.g. "RTX 4060")
  --pci-dev ADDRESS     PCI address of the NVIDIA GPU (default automatic)
  --no-shortcut         Do not configure the Alt+R shortcut
  --no-minecraft        Do not configure the Modrinth App / Minecraft wrapper
  --no-env              Do not set MANGOHUD=1 in the session
  --no-desktop          Do not start/autostart the optional always-on-top desktop overlay
  --no-packages         Do not install packages via nix profile

Settings are stored in ~/.config/nvidia-overlay/settings.conf.
EOF
}

MODE="install"
ASSUME_YES=0
DO_SHORTCUT=1
DO_MINECRAFT=1
DO_ENV=1
DO_DESKTOP=1
SKIP_PACKAGES=0
PURGE=0
CLI_POSITION=""
CLI_PRESET=""
CLI_METRICS=""
CLI_GPU_LABEL=""
CLI_PCI=""
CLI_LANGUAGE=""
CLI_SEPARATORS=""
SHOW_SEPARATORS="1"

while [ $# -gt 0 ]; do
  case "$1" in
    -y|--yes) ASSUME_YES=1 ;;
    --apply) MODE="apply" ;;
    --reconfigure|--config|-c) MODE="reconfigure" ;;
    --uninstall|--remove) MODE="uninstall" ;;
    --purge) PURGE=1 ;;
    --status) MODE="status" ;;
    --doctor) MODE="doctor" ;;
    --steam) MODE="steam" ;;
    --gui) MODE="gui" ;;
    --monitor) MODE="monitor" ;;
    --lang) [ $# -ge 2 ] || die "--lang requires a value"; CLI_LANGUAGE="$2"; shift ;;
    --lang=*) CLI_LANGUAGE="${1#*=}" ;;
    --separators) [ $# -ge 2 ] || die "--separators requires a value"; CLI_SEPARATORS="$2"; shift ;;
    --separators=*) CLI_SEPARATORS="${1#*=}" ;;
    --position) [ $# -ge 2 ] || die "--position requires a value"; CLI_POSITION="$2"; shift ;;
    --position=*) CLI_POSITION="${1#*=}" ;;
    --preset) [ $# -ge 2 ] || die "--preset requires a value"; CLI_PRESET="$2"; shift ;;
    --preset=*) CLI_PRESET="${1#*=}" ;;
    --metrics) [ $# -ge 2 ] || die "--metrics requires a value"; CLI_METRICS="$2"; shift ;;
    --metrics=*) CLI_METRICS="${1#*=}" ;;
    --gpu-label) [ $# -ge 2 ] || die "--gpu-label requires a value"; CLI_GPU_LABEL="$2"; shift ;;
    --gpu-label=*) CLI_GPU_LABEL="${1#*=}" ;;
    --pci-dev) [ $# -ge 2 ] || die "--pci-dev requires a value"; CLI_PCI="$2"; shift ;;
    --pci-dev=*) CLI_PCI="${1#*=}" ;;
    --no-shortcut) DO_SHORTCUT=0 ;;
    --no-minecraft) DO_MINECRAFT=0 ;;
    --no-env) DO_ENV=0 ;;
    --no-desktop) DO_DESKTOP=0 ;;
    --no-packages) SKIP_PACKAGES=1 ;;
    -h|--help) usage; exit 0 ;;
    *) usage >&2; die "Unknown option: $1" ;;
  esac
  shift
done

if [ "${EUID:-$(id -u)}" -eq 0 ]; then
  die "Run this script as a normal user (without sudo)."
fi

CONFIG_HOME="${XDG_CONFIG_HOME:-$HOME/.config}"
DATA_HOME="${XDG_DATA_HOME:-$HOME/.local/share}"

MANGOHUD_CONF="$CONFIG_HOME/MangoHud/MangoHud.conf"
SETTINGS_DIR="$CONFIG_HOME/nvidia-overlay"
SETTINGS_FILE="$SETTINGS_DIR/settings.conf"
INSTALL_DIR="$DATA_HOME/nvidia-overlay"
TOGGLE_SH="$INSTALL_DIR/toggle.sh"
MC_WRAPPER="$INSTALL_DIR/minecraft-wrapper.sh"
CONFIGURE_SH="$INSTALL_DIR/configure.sh"
SETTINGS_GUI="$INSTALL_DIR/settings-gui.sh"
OVERLAY_PY="$INSTALL_DIR/desktop-overlay.py"
DESKTOP_LAUNCHER="$INSTALL_DIR/start-desktop-overlay.sh"
INSTALLED_APP="$INSTALL_DIR/app"
INSTALLED_INSTALLER="$INSTALLED_APP/install.sh"
SETTINGS_DESKTOP="$DATA_HOME/applications/nvidia-overlay-settings.desktop"
SETTINGS_MONITOR_DESKTOP="$DATA_HOME/applications/nvidia-overlay-monitor.desktop"
AUTOSTART_DESKTOP="$CONFIG_HOME/autostart/nvidia-overlay-desktop.desktop"
ICON_FILE="$DATA_HOME/icons/hicolor/scalable/apps/nvidia-overlay.svg"
ICON_PNG_FILE="$DATA_HOME/icons/hicolor/128x128/apps/nvidia-overlay.png"
BIN_DIR="$HOME/.local/bin"
BIN_WRAPPER="$BIN_DIR/nvidia-overlay"

INTERACTIVE=0
if [ "$ASSUME_YES" != "1" ] && [ -t 0 ] && [ -t 1 ]; then
  INTERACTIVE=1
fi

install_script_files() {
  mkdir -p "$INSTALL_DIR"
  local SOCAT="$SOCAT_BIN"
  local TIMEOUT="$TIMEOUT_BIN"

  local tmp="$TOGGLE_SH.tmp.$$"
  render_template "$TEMPLATES_DIR/toggle.sh.in" SOCAT TIMEOUT > "$tmp" \
    && chmod 755 "$tmp" && mv "$tmp" "$TOGGLE_SH" \
    || die "Could not write $TOGGLE_SH."

  tmp="$MC_WRAPPER.tmp.$$"
  render_template "$TEMPLATES_DIR/minecraft-wrapper.sh.in" MANGOHUD_BIN MANGOHUD_CONF > "$tmp" \
    && chmod 755 "$tmp" && mv "$tmp" "$MC_WRAPPER" \
    || die "Could not write $MC_WRAPPER."

  cp -a "$TEMPLATES_DIR/desktop-overlay.py" "$OVERLAY_PY.tmp.$$" \
    && chmod 644 "$OVERLAY_PY.tmp.$$" && mv "$OVERLAY_PY.tmp.$$" "$OVERLAY_PY" \
    || die "Could not write $OVERLAY_PY."

  tmp="$DESKTOP_LAUNCHER.tmp.$$"
  OVERLAY_PYTHON="${OVERLAY_PYTHON:-}"
  render_template "$TEMPLATES_DIR/start-desktop-overlay.sh.in" OVERLAY_PYTHON OVERLAY_PY > "$tmp" \
    && chmod 755 "$tmp" && mv "$tmp" "$DESKTOP_LAUNCHER" \
    || die "Could not write $DESKTOP_LAUNCHER."

  if [ "$SCRIPT_DIR" != "$INSTALLED_APP" ]; then
    rm -rf "$INSTALLED_APP"
    mkdir -p "$INSTALLED_APP"
    cp -a "$SCRIPT_DIR/install.sh" "$SCRIPT_DIR/lib" "$SCRIPT_DIR/templates" "$SCRIPT_DIR/README.md" "$INSTALLED_APP/" \
      || die "Could not copy the installer to $INSTALLED_APP."
    cp -a "$SCRIPT_DIR/flake.nix" "$INSTALLED_APP/" 2>/dev/null || true
    cp -a "$SCRIPT_DIR/flake.lock" "$INSTALLED_APP/" 2>/dev/null || true
    cp -a "$SCRIPT_DIR/nixos-module.nix" "$INSTALLED_APP/" 2>/dev/null || true
    cp -a "$SCRIPT_DIR/CHANGELOG.md" "$SCRIPT_DIR/SECURITY.md" "$SCRIPT_DIR/CONTRIBUTING.md" "$INSTALLED_APP/" 2>/dev/null || true
    chmod 755 "$INSTALLED_APP/install.sh"
  fi

  tmp="$CONFIGURE_SH.tmp.$$"
  render_template "$TEMPLATES_DIR/configure.sh.in" INSTALLED_INSTALLER > "$tmp" \
    && chmod 755 "$tmp" && mv "$tmp" "$CONFIGURE_SH" \
    || die "Could not write $CONFIGURE_SH."

  cp -a "$TEMPLATES_DIR/settings-gui.sh" "$SETTINGS_GUI.tmp.$$" \
    && chmod 755 "$SETTINGS_GUI.tmp.$$" && mv "$SETTINGS_GUI.tmp.$$" "$SETTINGS_GUI" \
    || die "Could not write $SETTINGS_GUI."
  cp -a "$TEMPLATES_DIR/settings-gui.py" "$INSTALL_DIR/settings-gui.py.tmp.$$" \
    && chmod 644 "$INSTALL_DIR/settings-gui.py.tmp.$$" && mv "$INSTALL_DIR/settings-gui.py.tmp.$$" "$INSTALL_DIR/settings-gui.py" \
    || die "Could not write $INSTALL_DIR/settings-gui.py."
  cp -a "$TEMPLATES_DIR/settings_gui_model.py" "$INSTALL_DIR/settings_gui_model.py.tmp.$$" \
    && chmod 644 "$INSTALL_DIR/settings_gui_model.py.tmp.$$" && mv "$INSTALL_DIR/settings_gui_model.py.tmp.$$" "$INSTALL_DIR/settings_gui_model.py" \
    || die "Could not write $INSTALL_DIR/settings_gui_model.py."
  cp -a "$TEMPLATES_DIR/gpu_monitor.py" "$INSTALL_DIR/gpu_monitor.py.tmp.$$" \
    && chmod 644 "$INSTALL_DIR/gpu_monitor.py.tmp.$$" && mv "$INSTALL_DIR/gpu_monitor.py.tmp.$$" "$INSTALL_DIR/gpu_monitor.py" \
    || die "Could not write $INSTALL_DIR/gpu_monitor.py."

  mkdir -p "$BIN_DIR"
  tmp="$BIN_WRAPPER.tmp.$$"
  render_template "$TEMPLATES_DIR/nvidia-overlay-cli.sh.in" INSTALLED_INSTALLER > "$tmp" \
    && chmod 755 "$tmp" && mv "$tmp" "$BIN_WRAPPER" \
    || die "Could not write $BIN_WRAPPER."

  mkdir -p "$(dirname "$ICON_FILE")"
  cp -a "$TEMPLATES_DIR/nvidia-overlay.svg" "$ICON_FILE.tmp.$$" \
    && chmod 644 "$ICON_FILE.tmp.$$" && mv "$ICON_FILE.tmp.$$" "$ICON_FILE" \
    || die "Could not write $ICON_FILE."
  mkdir -p "$(dirname "$ICON_PNG_FILE")"
  cp -a "$TEMPLATES_DIR/nvidia-overlay.png" "$ICON_PNG_FILE.tmp.$$" \
    && chmod 644 "$ICON_PNG_FILE.tmp.$$" && mv "$ICON_PNG_FILE.tmp.$$" "$ICON_PNG_FILE" \
    || die "Could not write $ICON_PNG_FILE."
  if have gtk-update-icon-cache; then
    gtk-update-icon-cache -f -t "$DATA_HOME/icons/hicolor" >/dev/null 2>&1 || true
  fi

  mkdir -p "$(dirname "$SETTINGS_DESKTOP")"
  tmp="$SETTINGS_DESKTOP.tmp.$$"
  render_template "$TEMPLATES_DIR/settings.desktop.in" SETTINGS_GUI > "$tmp" \
    && chmod 644 "$tmp" && mv "$tmp" "$SETTINGS_DESKTOP" \
    || die "Could not write $SETTINGS_DESKTOP."

  tmp="$SETTINGS_MONITOR_DESKTOP.tmp.$$"
  render_template "$TEMPLATES_DIR/monitor.desktop.in" SETTINGS_GUI > "$tmp" \
    && chmod 644 "$tmp" && mv "$tmp" "$SETTINGS_MONITOR_DESKTOP" \
    || die "Could not write $SETTINGS_MONITOR_DESKTOP."

  if have kbuildsycoca6; then
    kbuildsycoca6 --noincremental >/dev/null 2>&1 || true
  fi

  ok "toggle.sh installed: $TOGGLE_SH"
  ok "minecraft-wrapper.sh installed: $MC_WRAPPER"
  ok "Desktop overlay installed: $OVERLAY_PY"
  ok "Icon installed: $ICON_FILE"
  ok "Icon (PNG) installed: $ICON_PNG_FILE"
  ok "Command installed: $BIN_WRAPPER"
  ok "Graphical settings installed: $SETTINGS_GUI (app menu: NVIDIA-overlay settings)"
  ok "GPU monitor installed: $SETTINGS_MONITOR_DESKTOP (app menu: NVIDIA-overlay monitor)"
}

summary_metrics() {
  local m out=""
  for m in $METRICS; do
    out+="$(metric_label "$m")"$'\n      '
  done
  printf '%s' "${out%$'\n      '}"
}

print_summary() {
  printf '\n%s%s%s\n' "$C_BOLD$C_GREEN" "$(t done_title)" "$C_RESET"
  if [ -n "$GPU_PCI" ]; then
    printf '  %-20s %s (PCI %s) -> HUD label: %s\n' "$(t label_gpu)" "${GPU_FULL:-$GPU_LABEL}" "$GPU_PCI" "${GPU_LABEL:-GPU}"
  else
    printf '  %-20s automatic (no NVIDIA GPU detected; no filter)\n' "$(t label_gpu)"
  fi
  printf '  %-20s %s (%s)\n' "$(t label_position)" "$(position_label "$POSITION")" "$POSITION"
  printf '  %-20s %s\n' "$(t label_style)" "$STYLE"
  if [ "$DESKTOP_OVERLAY" = "1" ]; then
    printf '  %-20s %s\n' "$(t label_desktop_overlay)" "$(t label_desktop_on)"
  else
    printf '  %-20s %s\n' "$(t label_desktop_overlay)" "$(t label_desktop_off)"
  fi
  printf '  %-20s %s\n' "$(t label_stats)" "$METRICS"
  printf '  %-20s %s\n' "$(t label_separators)" "$SHOW_SEPARATORS"
  printf '  %-20s %s\n' "$(t label_mangohud)" "$MANGOHUD_CONF"
  printf '  %-20s %s\n' "$(t label_settings)" "$SETTINGS_FILE"
  printf '  %-20s Alt+R = toggle overlay, Alt+F11 = cycle position\n' "$(t label_shortcuts)"
  printf '\n'
  printf '  %-20s vkcube   (or start a Vulkan game / Minecraft)\n' "$(t label_test)"
  printf '  %-20s %s\n' "$(t label_customize)" "$(t label_customize_menu)"
  printf '  %-20s %s\n' "" "$(printf "$(t label_customize_alt)" "$INSTALLED_INSTALLER" "$INSTALLED_INSTALLER")"
  printf '  %-20s %s\n' "$(t label_uninstall)" "$INSTALLED_INSTALLER --uninstall"
  printf '  %-20s %s\n' "" "$BIN_WRAPPER --status"
  printf '\n'
  if [ "$DO_ENV" = "1" ]; then
    printf '  %s\n' "$(t label_note_logout)"
    printf '  %s\n' "$(t label_note_logout2)"
  fi
  if [ "$DO_SHORTCUT" = "1" ]; then
    printf '  %s\n' "$(t label_shortcut_info)"
  fi
  if steam_present; then
    printf '  Steam:              launch options: mangohud %%command%%  (run: %s --steam)\n' "$BIN_WRAPPER"
  fi
}

show_status() {
  load_settings

  local cfg_pci="$GPU_PCI" cfg_label="$GPU_LABEL"
  local det_full="" det_pci="" det_label=""
  detect_gpu
  det_full="$GPU_FULL"; det_pci="$GPU_PCI"; det_label="$GPU_LABEL"
  GPU_PCI="$cfg_pci"; GPU_LABEL="$cfg_label"

  header "nvidia-overlay status"
  if [ -n "$det_full" ] || [ -n "$det_pci" ]; then
    printf '  Detected GPU:       %s (PCI %s)\n' "${det_full:-$det_label}" "$det_pci"
  else
    printf '  Detected GPU:       (no NVIDIA GPU found via nvidia-smi/sysfs)\n'
  fi
  printf '  HUD config:         %s\n' "$MANGOHUD_CONF"
  printf '  HUD position:       %s\n' "$POSITION"
  printf '  Style:              %s\n' "$STYLE"
  printf '  Desktop overlay:    %s\n' "$DESKTOP_OVERLAY"
  printf '  Monitor:            %s\n' "$MONITOR"
  printf '  Labels:             %s\n' "$SHOW_LABELS"
  printf '  Separators:         %s\n' "$SHOW_SEPARATORS"
  printf '  Language:           %s\n' "$LANGUAGE"
  printf '  Preset:             %s\n' "$PRESET"
  printf '  Statistics:         %s\n' "$METRICS"
  printf '  GPU filter (pci_dev): %s   label: %s\n' "${GPU_PCI:-<none>}" "${GPU_LABEL:-<none>}"
  printf '  Settings file:      %s\n' "$SETTINGS_FILE"

  if [ -f "$MANGOHUD_CONF" ]; then
    ok "MangoHud config present"
  else
    warn "MangoHud config missing (run: $SCRIPT_DIR/install.sh --apply)"
  fi
  if [ -x "$TOGGLE_SH" ]; then ok "toggle.sh present"; else warn "toggle.sh missing"; fi
  if [ -x "$MC_WRAPPER" ]; then ok "Minecraft wrapper present"; else warn "Minecraft wrapper missing"; fi
  if [ -x "$SETTINGS_GUI" ] && [ -f "$SETTINGS_DESKTOP" ]; then
    ok "Graphical settings present (app menu: NVIDIA-overlay settings)"
  else
    warn "Graphical settings missing (run: $SCRIPT_DIR/install.sh --apply)"
  fi
  if [ -f "$SETTINGS_MONITOR_DESKTOP" ]; then
    ok "GPU monitor entry present (app menu: NVIDIA-overlay monitor)"
  else
    warn "GPU monitor entry missing (run: $SCRIPT_DIR/install.sh --apply)"
  fi
  if [ -f "$ICON_FILE" ] && [ -f "$ICON_PNG_FILE" ]; then ok "Icons present: $ICON_FILE, $ICON_PNG_FILE"; else warn "Icon missing"; fi
  if [ -x "$BIN_WRAPPER" ]; then ok "Command present: $BIN_WRAPPER"; else warn "Command missing: $BIN_WRAPPER"; fi
  if [ -f "$ENV_D_FILE" ]; then ok "MANGOHUD=1 in $ENV_D_FILE"; else warn "No environment.d file"; fi
  if have systemctl && systemctl --user show-environment 2>/dev/null | grep -qx 'MANGOHUD=1'; then
    ok "MANGOHUD=1 active in the current session"
  else
    info "MANGOHUD=1 not (yet) in the current session; active after logging in again"
  fi

  if [ -f "$DESKTOP_PIDFILE" ] && kill -0 "$(cat "$DESKTOP_PIDFILE" 2>/dev/null)" 2>/dev/null; then
    ok "Desktop overlay running (pid $(cat "$DESKTOP_PIDFILE" 2>/dev/null))"
  elif [ "$DESKTOP_OVERLAY" = "1" ]; then
    info "Desktop overlay not running right now (starts automatically at next login)."
  fi
  if [ -f "$AUTOSTART_DESKTOP" ]; then
    ok "Autostart present: $AUTOSTART_DESKTOP"
  elif [ "$DESKTOP_OVERLAY" = "1" ]; then
    warn "Autostart missing (run: $SCRIPT_DIR/install.sh --apply)"
  fi

  local sockets
  sockets="$(grep -aoE '@mangohud-[0-9]+' /proc/net/unix 2>/dev/null | sort -u | tr '\n' ' ' || true)"
  if [ -n "$sockets" ]; then
    ok "Running overlay(s) with control socket: $sockets"
  else
    info "No running MangoHud overlay found (start a Vulkan app or vkcube)."
  fi

  local de
  de="$(detect_desktop)"
  case "$de" in
    *kde*|*plasma*)
      if [ -f "$HOME/.local/share/kglobalaccel/$KDE_DESKTOP_NAME" ]; then
        ok "KDE shortcut file present"
      else
        warn "KDE shortcut file missing"
      fi
      if have gdbus; then
        local info_out
        info_out="$(gdbus call --session --dest org.kde.kglobalaccel \
          --object-path /component/nvidia_overlay_toggle_desktop \
          --method org.kde.kglobalaccel.Component.allShortcutInfos 2>/dev/null || true)"
        case "$info_out" in
          *"[134217810]"*) ok "KDE shortcut Alt+R active" ;;
          "") info "KDE shortcut not (yet) active in this session" ;;
          *) warn "KDE shortcut differs: $info_out" ;;
        esac
      fi
      ;;
    *gnome*|*unity*)
      if have gsettings; then
        local list
        list="$(gsettings get "$GNOME_MEDIA_SCHEMA" custom-keybindings 2>/dev/null || true)"
        case "$list" in
          *"$GNOME_CK_PATH"*) ok "GNOME shortcut Alt+R present" ;;
          *) warn "GNOME shortcut not found" ;;
        esac
      fi
      ;;
    *)
      info "Desktop environment: ${de:-unknown}; the shortcut may need to be set manually."
      ;;
  esac
}

do_uninstall() {
  if [ "$INTERACTIVE" = "1" ] && [ "$ASSUME_YES" != "1" ]; then
    if ! ask_yes_no "$(t uninstall_confirm)" n; then
      info "$(t cancelled)"
      exit 0
    fi
  fi

  header "$(t uninstall_header)"
  local pkg_file="$SETTINGS_DIR/installed-packages.txt"
  local pkg_copy=""
  if [ "$PURGE" = "1" ] && [ -f "$pkg_file" ]; then
    pkg_copy="$(mktemp "${TMPDIR:-/tmp}/nvidia-overlay-packages.XXXXXX")"
    cp -a "$pkg_file" "$pkg_copy"
  fi
  uninstall_shortcut

  stop_desktop_overlay
  rm -f "$AUTOSTART_DESKTOP"

  uninstall_minecraft

  rm -rf "$INSTALL_DIR"
  rm -f "$SETTINGS_DESKTOP" "$SETTINGS_MONITOR_DESKTOP" "$ICON_FILE" "$ICON_PNG_FILE"
  if [ -f "$BIN_WRAPPER" ] && grep -q "$INSTALLED_APP" "$BIN_WRAPPER" 2>/dev/null; then
    rm -f "$BIN_WRAPPER"
    rmdir --ignore-fail-on-non-empty "$BIN_DIR" 2>/dev/null || true
  fi
  rmdir --ignore-fail-on-non-empty "$DATA_HOME/icons/hicolor/scalable/apps" "$DATA_HOME/icons/hicolor/128x128/apps" 2>/dev/null || true
  if have gtk-update-icon-cache; then
    gtk-update-icon-cache -f -t "$DATA_HOME/icons/hicolor" >/dev/null 2>&1 || true
  fi
  if have kbuildsycoca6; then
    kbuildsycoca6 --noincremental >/dev/null 2>&1 || true
  fi

  local marker
  marker="$(dirname "$MANGOHUD_CONF")/.generated-by-nvidia-overlay"
  if [ -f "$MANGOHUD_CONF" ]; then
    if [ -f "$marker" ] || grep -q 'Generated by nvidia-overlay' "$MANGOHUD_CONF" 2>/dev/null; then
      rm -f "$MANGOHUD_CONF" "$marker"
      ok "MangoHud config removed: $MANGOHUD_CONF"
    else
      info "Keeping custom MangoHud config: $MANGOHUD_CONF"
    fi
  fi

  rm -rf "$SETTINGS_DIR"

  if [ "$DO_ENV" = "1" ]; then
    uninstall_env
    ok "MANGOHUD=1 settings removed (environment.d + ~/.profile)"
  fi

  if [ "$PURGE" = "1" ]; then
    if [ -n "$pkg_copy" ] && [ -f "$pkg_copy" ]; then
      purge_packages "$pkg_copy"
      rm -f "$pkg_copy"
    else
      info "No recorded installer packages to remove."
    fi
  fi

  printf '\n'
  ok "$(t uninstall_removed)"
  if [ "$PURGE" != "1" ]; then
    info "$(t uninstall_packages_kept)"
    info "$(t uninstall_packages_hint)"
  fi
  info "$(t uninstall_logout)"
}

apply_cli_language() {
  if [ -n "$CLI_LANGUAGE" ]; then
    case "$CLI_LANGUAGE" in
      en|nl) LANGUAGE="$CLI_LANGUAGE" ;;
      *) die "Invalid --lang value '$CLI_LANGUAGE'. Valid: en, nl" ;;
    esac
  fi
}

if [ "$MODE" = "gui" ] || [ "$MODE" = "monitor" ]; then
  if [ ! -x "$SETTINGS_GUI" ]; then
    die "The settings app is not installed yet; run: $SCRIPT_DIR/install.sh --apply"
  fi
  if [ "$MODE" = "monitor" ]; then
    exec "$SETTINGS_GUI" --monitor
  fi
  exec "$SETTINGS_GUI"
fi

if [ "$MODE" = "steam" ]; then
  load_settings
  apply_cli_language
  show_steam_help
  exit 0
fi

if [ "$MODE" = "status" ]; then
  load_settings
  apply_cli_language
  show_status
  exit 0
fi

if [ "$MODE" = "doctor" ]; then
  load_settings
  apply_cli_language
  run_doctor
  exit $?
fi

if [ "$MODE" = "uninstall" ]; then
  load_settings
  apply_cli_language
  do_uninstall
  exit 0
fi

load_settings
apply_cli_language

if [ -n "$CLI_SEPARATORS" ]; then
  case "$CLI_SEPARATORS" in
    1|yes|true|on) SHOW_SEPARATORS="1" ;;
    0|no|false|off) SHOW_SEPARATORS="0" ;;
    *) die "Invalid --separators value '$CLI_SEPARATORS'. Use 1/on or 0/off." ;;
  esac
fi

if [ -n "$CLI_POSITION" ]; then
  is_valid_position "$CLI_POSITION" || die "Invalid position '$CLI_POSITION'. Valid: $POSITIONS"
  POSITION="$CLI_POSITION"
fi
if [ -n "$CLI_PRESET" ]; then
  case "$CLI_PRESET" in
    nvidia|minimal|full|fps|custom) PRESET="$CLI_PRESET" ;;
    *) die "Invalid preset '$CLI_PRESET'. Valid: nvidia, minimal, full, fps, custom" ;;
  esac
  if [ "$PRESET" != "custom" ]; then
    METRICS="$(preset_to_metrics "$PRESET")"
  fi
fi
if [ -n "$CLI_METRICS" ]; then
  if ! METRICS="$(normalize_metrics "$CLI_METRICS")"; then
    die "Invalid --metrics value: $CLI_METRICS"
  fi
  PRESET="custom"
fi

if [ "$MODE" = "install" ] || [ "$MODE" = "reconfigure" ]; then
  old_pci="$GPU_PCI"; old_label="$GPU_LABEL"
  detect_gpu
  if [ -z "$GPU_PCI" ]; then
    GPU_PCI="$old_pci"; GPU_LABEL="$old_label"
  fi
fi
if [ -n "$CLI_PCI" ]; then
  GPU_PCI="$(normalize_pci_addr "$CLI_PCI")"
fi
if [ -n "$CLI_GPU_LABEL" ]; then
  GPU_LABEL="$CLI_GPU_LABEL"
fi

if [ "$MODE" = "install" ] || [ "$MODE" = "reconfigure" ]; then
  if [ -n "$GPU_PCI" ]; then
    info "NVIDIA GPU: ${GPU_FULL:-$GPU_LABEL} (PCI $GPU_PCI)"
  else
    warn "No NVIDIA GPU detected (nvidia-smi/sysfs); skipping GPU filter."
  fi
fi

if [ "$MODE" != "apply" ] && [ "$INTERACTIVE" = "1" ]; then
  wizard_language
  wizard_position
  wizard_metrics
fi

validate_settings

header "Installing nvidia-overlay"
ensure_packages
generate_mangohud_conf
install_script_files
save_settings
if [ "$DO_ENV" = "1" ]; then
  install_env
fi
install_desktop_overlay
if [ "$DO_MINECRAFT" = "1" ]; then
  install_minecraft
fi
if [ "$DO_SHORTCUT" = "1" ]; then
  install_shortcut
fi

print_summary

if [ "$MODE" != "apply" ] && [ "$INTERACTIVE" = "1" ] && steam_present; then
  printf '\n'
  if ask_yes_no "Show Steam launch options help? (mangohud %command%)" n; then
    show_steam_help
  fi
fi
