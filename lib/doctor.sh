
doctor_ok() {
  DOCTOR_OK=$((DOCTOR_OK + 1))
  ok "$*"
}

doctor_warn() {
  DOCTOR_WARN=$((DOCTOR_WARN + 1))
  warn "$*"
}

doctor_err() {
  DOCTOR_ERR=$((DOCTOR_ERR + 1))
  err "$*"
}

run_doctor() {
  DOCTOR_OK=0
  DOCTOR_WARN=0
  DOCTOR_ERR=0
  header "$(t doctor_header)"

  local cfg_pci="$GPU_PCI" cfg_label="$GPU_LABEL"
  local det_full="" det_pci="" det_label=""
  detect_gpu
  det_full="$GPU_FULL"; det_pci="$GPU_PCI"; det_label="$GPU_LABEL"
  GPU_PCI="$cfg_pci"; GPU_LABEL="$cfg_label"

  if [ -n "$det_pci" ]; then
    doctor_ok "GPU detected: ${det_full:-$det_label} (PCI $det_pci)"
  else
    doctor_warn "No NVIDIA GPU detected via nvidia-smi/sysfs"
  fi

  local cmd
  for cmd in mangohud socat nvidia-overlay-python; do
    if have "$cmd"; then
      doctor_ok "$cmd found: $(command -v "$cmd")"
    else
      doctor_err "$cmd is missing from PATH"
    fi
  done
  if have vkcube || have vkgears; then
    doctor_ok "vulkan-tools present"
  else
    doctor_warn "vulkan-tools (vkcube/vkgears) not found; optional for testing"
  fi
  if have sqlite3; then
    doctor_ok "sqlite3 found (Modrinth App hook support)"
  else
    doctor_warn "sqlite3 not found; Modrinth App integration may need manual setup"
  fi

  if [ -f "$SETTINGS_FILE" ]; then
    doctor_ok "Settings file present: $SETTINGS_FILE"
  else
    doctor_warn "Settings file missing: $SETTINGS_FILE (run install.sh --apply)"
  fi

  local marker
  marker="$(dirname "$MANGOHUD_CONF")/.generated-by-nvidia-overlay"
  if [ -f "$MANGOHUD_CONF" ]; then
    doctor_ok "MangoHud config present: $MANGOHUD_CONF"
    if [ -f "$marker" ]; then
      doctor_ok "MangoHud config marker present"
    else
      doctor_warn "MangoHud marker missing; uninstall may keep a custom config"
    fi
    if grep -qx "position=$POSITION" "$MANGOHUD_CONF" 2>/dev/null \
       && grep -qx "offset_x=$OFFSET_X" "$MANGOHUD_CONF" 2>/dev/null \
       && grep -qx "offset_y=$OFFSET_Y" "$MANGOHUD_CONF" 2>/dev/null; then
      doctor_ok "MangoHud config matches saved settings"
    else
      doctor_warn "MangoHud config differs from settings.conf; run install.sh --apply"
    fi
  else
    doctor_err "MangoHud config missing: $MANGOHUD_CONF"
  fi

  if [ -f "$ENV_D_FILE" ] && grep -qx 'MANGOHUD=1' "$ENV_D_FILE" 2>/dev/null; then
    doctor_ok "MANGOHUD=1 configured in $ENV_D_FILE"
  else
    doctor_warn "MANGOHUD=1 not found in $ENV_D_FILE"
  fi
  if have systemctl && systemctl --user show-environment 2>/dev/null | grep -qx 'MANGOHUD=1'; then
    doctor_ok "MANGOHUD=1 active in the current session"
  else
    doctor_warn "MANGOHUD=1 not active in this session yet (log out and back in)"
  fi
  if [ -f "$HOME/.profile" ] && grep -q 'export MANGOHUD=1' "$HOME/.profile" 2>/dev/null; then
    doctor_ok "MANGOHUD=1 also exported in ~/.profile"
  else
    doctor_warn "MANGOHUD=1 not exported in ~/.profile"
  fi

  if [ -x "$SETTINGS_GUI" ] && [ -f "$SETTINGS_DESKTOP" ]; then
    doctor_ok "Graphical settings installed"
  else
    doctor_warn "Graphical settings missing (run install.sh --apply)"
  fi
  if [ -f "$SETTINGS_MONITOR_DESKTOP" ]; then
    doctor_ok "GPU monitor entry installed"
  else
    doctor_warn "GPU monitor entry missing (run install.sh --apply)"
  fi
  if [ -f "$SETTINGS_MINI_DESKTOP" ]; then
    doctor_ok "Mini monitor entry installed"
  else
    doctor_warn "Mini monitor entry missing (run install.sh --apply)"
  fi
  if [ -f "$ICON_FILE" ] && [ -f "$ICON_PNG_FILE" ]; then
    doctor_ok "Icons installed (SVG + PNG)"
  else
    doctor_warn "Icon files missing"
  fi
  if [ -x "$BIN_WRAPPER" ]; then
    doctor_ok "Command installed: $BIN_WRAPPER"
  else
    doctor_warn "Command wrapper missing: $BIN_WRAPPER"
  fi
  if [ -x "$BIN_RUN" ]; then
    doctor_ok "Launcher wrapper installed: $BIN_RUN"
  else
    doctor_warn "Launcher wrapper missing: $BIN_RUN"
  fi
  case ":$PATH:" in
    *":$HOME/.local/bin:"*) ;;
    *) doctor_warn "$HOME/.local/bin is not in PATH; log out and back in or add it to PATH" ;;
  esac

  local pid=""
  [ -f "$DESKTOP_PIDFILE" ] && pid="$(cat "$DESKTOP_PIDFILE" 2>/dev/null || true)"
  if [ "$DESKTOP_OVERLAY" = "1" ]; then
    doctor_ok "Desktop overlay enabled in settings"
    if [ -f "$AUTOSTART_DESKTOP" ]; then
      doctor_ok "Desktop overlay autostart present"
    else
      doctor_err "Desktop overlay enabled but autostart missing (run install.sh --apply)"
    fi
    if [ -n "$pid" ] && kill -0 "$pid" 2>/dev/null; then
      doctor_ok "Desktop overlay running (pid $pid)"
    else
      doctor_warn "Desktop overlay not running right now"
    fi
  else
    doctor_ok "Desktop overlay disabled (default)"
    if [ -f "$AUTOSTART_DESKTOP" ]; then
      doctor_warn "Autostart file exists while desktop overlay is off; run install.sh --apply"
    fi
    if [ -n "$pid" ] && kill -0 "$pid" 2>/dev/null; then
      doctor_warn "Desktop overlay process is running while disabled"
    fi
  fi

  local de
  de="$(detect_desktop)"
  case "$de" in
    *kde*|*plasma*)
      if [ -f "$HOME/.local/share/kglobalaccel/$KDE_DESKTOP_NAME" ]; then
        doctor_ok "KDE shortcut file present"
      else
        doctor_warn "KDE shortcut file missing"
      fi
      ;;
    *gnome*|*unity*)
      if have gsettings; then
        local list
        list="$(gsettings get "$GNOME_MEDIA_SCHEMA" custom-keybindings 2>/dev/null || true)"
        case "$list" in
          *"$GNOME_CK_PATH"*) doctor_ok "GNOME shortcut present" ;;
          *) doctor_warn "GNOME shortcut not found" ;;
        esac
      fi
      ;;
    *)
      doctor_warn "Desktop environment not recognized: ${de:-unknown}"
      ;;
  esac

  local sockets
  sockets="$(grep -aoE '@mangohud-[0-9]+' /proc/net/unix 2>/dev/null | sort -u | tr '\n' ' ' || true)"
  if [ -n "$sockets" ]; then
    doctor_ok "Running overlay socket(s): $sockets"
  else
    info "No running MangoHud overlay found (start vkcube or a game to test)"
  fi

  if mkdir -p "$SETTINGS_DIR" 2>/dev/null && [ -w "$SETTINGS_DIR" ]; then
    doctor_ok "Config directory writable: $SETTINGS_DIR"
  else
    doctor_err "Config directory not writable: $SETTINGS_DIR"
  fi

  printf '\n'
  printf "  $(t doctor_summary)\n" "$DOCTOR_OK" "$DOCTOR_WARN" "$DOCTOR_ERR"
  if [ "$DOCTOR_ERR" -gt 0 ]; then
    warn "$(t doctor_issues_found)"
    return 1
  fi
  ok "$(t doctor_healthy)"
  return 0
}
