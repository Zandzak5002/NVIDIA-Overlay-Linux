
run_overlay_test() {
  local cmd="" log pid sock i
  if have vkcube; then
    cmd="$(command -v vkcube)"
  elif have vkgears; then
    cmd="$(command -v vkgears)"
  else
    err "vkcube/vkgears not found; install vulkan-tools first (run install.sh --apply)."
    return 1
  fi
  if ! have mangohud; then
    err "mangohud not found; run install.sh --apply."
    return 1
  fi
  if [ -z "${DISPLAY:-}" ] && [ -z "${WAYLAND_DISPLAY:-}" ]; then
    err "No graphical session found (DISPLAY and WAYLAND_DISPLAY are empty)."
    return 1
  fi
  log="${TMPDIR:-/tmp}/nvidia-overlay-test.log"
  info "Starting MangoHud test with $(basename "$cmd") for about 4 seconds..."
  MANGOHUD=1 timeout 4 mangohud "$cmd" >"$log" 2>&1 &
  pid=$!
  sock=""
  for i in 1 2 3 4 5 6 7 8 9 10; do
    sleep 0.3
    sock="$(grep -aoE '@mangohud-[0-9]+' /proc/net/unix 2>/dev/null | head -n1 || true)"
    [ -n "$sock" ] && break
    kill -0 "$pid" 2>/dev/null || break
  done
  wait "$pid" 2>/dev/null || true
  if [ -n "$sock" ]; then
    ok "MangoHud test succeeded (control socket $sock)."
    return 0
  fi
  warn "MangoHud did not open a control socket during the test."
  if [ -f "$log" ]; then
    while IFS= read -r line; do
      info "  $line"
    done < <(tail -n 5 "$log" 2>/dev/null)
  fi
  info "Log: $log"
  return 1
}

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
  if have nvidia-settings; then
    doctor_ok "nvidia-settings found (fan RPM support)"
  else
    doctor_warn "nvidia-settings not found; fan RPM will show N/A"
  fi
  if mangohud_is_patched; then
    doctor_ok "Patched MangoHud active (horizontal right alignment fix)"
    if [ -f "$MANGOHUD_LAYER_FILE" ]; then
      doctor_ok "MangoHud Vulkan layer override present"
    else
      doctor_warn "MangoHud Vulkan layer override missing; re-run install.sh --apply"
    fi
  else
    doctor_warn "Patched MangoHud not active; horizontal right-aligned HUD may appear left (run install.sh --apply)"
  fi
  if [ -n "${MANGOHUD_CONFIG:-}" ] || [ -n "${MANGOHUD_CONFIGFILE:-}" ]; then
    doctor_warn "MANGOHUD_CONFIG or MANGOHUD_CONFIGFILE is set in the environment and may override the generated config"
  else
    doctor_ok "No conflicting MANGOHUD_CONFIG environment variable"
  fi
  if grep -Rqs 'MANGOHUD_CONFIG' "$HOME/.config/environment.d" "$HOME/.profile" 2>/dev/null; then
    doctor_warn "MANGOHUD_CONFIG found in environment.d or ~/.profile; it may override the generated config"
  fi

  if [ -f "$SETTINGS_FILE" ]; then
    doctor_ok "Settings file present: $SETTINGS_FILE"
  else
    doctor_warn "Settings file missing: $SETTINGS_FILE (run install.sh --apply)"
  fi
  if [ -f "$SETTINGS_DIR/steam-changes.json" ]; then
    doctor_ok "Steam launch options changed by --steam-apply (revert with --steam-revert)"
  fi
  local phelper=""
  phelper="$(power_helper_path 2>/dev/null || true)"
  if [ -n "$phelper" ]; then
    doctor_ok "GPU power helper available: $phelper"
    if have systemctl; then
      if systemctl is-enabled --quiet "$POWER_SERVICE_NAME" 2>/dev/null; then
        doctor_ok "Power service enabled at boot"
      elif [ "${POWER_LIMIT_PCT:-100}" != "100" ] || [ "${TEMP_LIMIT_C:-0}" != "0" ]; then
        doctor_warn "Power service not enabled at boot (run: sudo $BIN_WRAPPER --power-setup)"
      else
        doctor_ok "Power service disabled (not requested)"
      fi
      if systemctl is-active --quiet "$POWER_SERVICE_NAME" 2>/dev/null; then
        doctor_ok "Power service active"
      elif [ "${POWER_LIMIT_PCT:-100}" != "100" ] || [ "${TEMP_LIMIT_C:-0}" != "0" ]; then
        doctor_warn "Power service not active (run: sudo $BIN_WRAPPER --power-setup)"
      fi
    fi
  elif [ "${POWER_LIMIT_PCT:-100}" != "100" ] || [ "${TEMP_LIMIT_C:-0}" != "0" ]; then
    doctor_warn "Power limit/temperature cap configured but helper missing; run: sudo $BIN_WRAPPER --power-setup"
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
    local expected_x="$OFFSET_X" expected_y="$OFFSET_Y"
    case "$POSITION" in
      top-center|bottom-center) expected_x=0 ;;
    esac
    case "$POSITION" in
      top-right|bottom-right) expected_x=$((0 - OFFSET_X)) ;;
    esac
    case "$POSITION" in
      bottom-left|bottom-right|bottom-center) expected_y=$((0 - OFFSET_Y)) ;;
    esac
    if grep -qx "position=$POSITION" "$MANGOHUD_CONF" 2>/dev/null \
       && grep -qx "offset_x=$expected_x" "$MANGOHUD_CONF" 2>/dev/null \
       && grep -qx "offset_y=$expected_y" "$MANGOHUD_CONF" 2>/dev/null \
       && grep -qx 'hud_no_margin' "$MANGOHUD_CONF" 2>/dev/null \
       && grep -qx 'horizontal_stretch=0' "$MANGOHUD_CONF" 2>/dev/null; then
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
  if have systemctl && systemctl --user show-environment 2>/dev/null | grep -x 'MANGOHUD=1' >/dev/null; then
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
  if [ -f "$COMPLETION_FILE" ]; then
    doctor_ok "Bash completion installed"
  else
    doctor_warn "Bash completion missing (run install.sh --apply)"
  fi
  if [ -x "$INSTALLER_GUI" ] && [ -f "$SETTINGS_INSTALLER_DESKTOP" ]; then
    doctor_ok "Graphical installer installed"
  else
    doctor_warn "Graphical installer missing (run install.sh --apply)"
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
