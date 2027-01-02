
POWER_ETC_DIR="${NVIDIA_OVERLAY_POWER_DIR:-/etc/nvidia-overlay}"
POWER_CONF_FILE="$POWER_ETC_DIR/power.conf"
POWER_HELPER_FILE="$POWER_ETC_DIR/gpu-power-helper"
POWER_DAEMON_FILE="$POWER_ETC_DIR/power-daemon.sh"
POWER_SERVICE_FILE="${NVIDIA_OVERLAY_POWER_SERVICE:-/etc/systemd/system/nvidia-overlay-power.service}"
POWER_SUDOERS_FILE="${NVIDIA_OVERLAY_POWER_SUDOERS:-/etc/sudoers.d/95-nvidia-overlay-power}"
POWER_SERVICE_NAME="nvidia-overlay-power.service"

power_read_setting() {
  local key="$1" file="$2"
  sed -n "s/^${key}=\"\\([^\"]*\\)\"$/\\1/p" "$file" 2>/dev/null | tail -n1
}

power_detect_pci() {
  local nvsmi="$1" pci
  pci="$("$nvsmi" --query-gpu=pci.bus_id --format=csv,noheader 2>/dev/null | head -n1 | tr -d '[:space:]' || true)"
  case "$pci" in
    0000????:*) pci="${pci#0000}" ;;
  esac
  printf '%s' "$pci"
}

power_helper_path() {
  local cand
  cand="$(command -v nvidia-overlay-power-helper 2>/dev/null || true)"
  if [ -n "$cand" ]; then
    cand="$(readlink -f "$cand" 2>/dev/null || printf '%s' "$cand")"
    if [ -x "$cand" ]; then
      printf '%s\n' "$cand"
      return 0
    fi
  fi
  if [ -x "$POWER_HELPER_FILE" ]; then
    printf '%s\n' "$POWER_HELPER_FILE"
    return 0
  fi
  return 1
}

power_is_nixos() {
  [ -e /etc/NIXOS ] || [ -f /etc/nixos/configuration.nix ]
}

power_apply_from_settings() {
  local pct="${POWER_LIMIT_PCT:-100}" temp="${TEMP_LIMIT_C:-0}" pci="${GPU_PCI:-}"
  local helper sudo_bin
  helper="$(power_helper_path || true)"
  if [ -z "$helper" ]; then
    if [ "$pct" != "100" ] || [ "$temp" != "0" ]; then
      info "GPU power controls are configured in settings; run once: sudo ${BIN_WRAPPER:-nvidia-overlay} --power-setup"
    fi
    return 0
  fi
  if [ -z "$pci" ]; then
    warn "GPU power control skipped: no GPU PCI address configured."
    return 0
  fi
  if [ "$(id -u)" -eq 0 ]; then
    if "$helper" apply "$pct" "$temp" "$pci" >/dev/null 2>&1; then
      ok "GPU power control applied: ${pct}% power limit, ${temp}°C temperature cap"
    else
      warn "GPU power settings saved, but applying failed. Run once: sudo ${BIN_WRAPPER:-nvidia-overlay} --power-setup"
    fi
    return 0
  fi
  sudo_bin="$(command -v sudo 2>/dev/null || true)"
  if [ -z "$sudo_bin" ] && [ -x /run/wrappers/bin/sudo ]; then
    sudo_bin="/run/wrappers/bin/sudo"
  fi
  if [ -n "$sudo_bin" ] && "$sudo_bin" -n "$helper" apply "$pct" "$temp" "$pci" >/dev/null 2>&1; then
    ok "GPU power control applied: ${pct}% power limit, ${temp}°C temperature cap"
  else
    warn "GPU power settings saved, but applying failed. Run once: sudo ${BIN_WRAPPER:-nvidia-overlay} --power-setup"
  fi
}

power_setup() {
  local target_user="${TARGET_USER:-${SUDO_USER:-}}"
  local target_home="${TARGET_HOME:-${HOME:-}}"
  local nvsmi systemctl visudo pct temp pci helper
  [ "$(id -u)" -eq 0 ] || die "Run --power-setup with sudo."
  case "$target_user" in
    ""|root|*[!A-Za-z0-9._-]*) die "Run this via sudo from a normal user account: sudo nvidia-overlay --power-setup" ;;
  esac
  [ -n "$target_home" ] || die "Could not determine the home directory for $target_user."
  PATH="/run/current-system/sw/bin:/run/wrappers/bin:$PATH"
  nvsmi="${NVIDIA_OVERLAY_NVSMI:-$(command -v nvidia-smi 2>/dev/null || true)}"
  [ -n "$nvsmi" ] || die "nvidia-smi was not found."
  systemctl="${NVIDIA_OVERLAY_SYSTEMCTL:-$(command -v systemctl 2>/dev/null || true)}"
  [ -n "$systemctl" ] || die "systemctl was not found."
  visudo="${NVIDIA_OVERLAY_VISUDO:-$(command -v visudo 2>/dev/null || true)}"

  local settings_file="$target_home/.config/nvidia-overlay/settings.conf"
  pct="$(power_read_setting POWER_LIMIT_PCT "$settings_file")"
  temp="$(power_read_setting TEMP_LIMIT_C "$settings_file")"
  pci="$(power_read_setting GPU_PCI "$settings_file")"
  case "$pct" in ''|*[!0-9]*) pct="100" ;; esac
  [ "$pct" -ge 50 ] && [ "$pct" -le 100 ] || pct="100"
  case "$temp" in ''|*[!0-9]*) temp="0" ;; esac
  [ "$temp" -le 100 ] || temp="0"
  case "$pci" in ''|*[!0-9a-fA-F:.]*) pci="" ;; esac
  if [ -z "$pci" ]; then
    pci="$(power_detect_pci "$nvsmi")"
  fi
  [ -n "$pci" ] || die "No NVIDIA GPU detected; set a GPU PCI address first."

  helper="$(power_helper_path || true)"
  if [ -n "$helper" ] && [ "$helper" != "$POWER_HELPER_FILE" ]; then
    "$helper" apply "$pct" "$temp" "$pci" || die "Could not apply the GPU power configuration."
    ok "NixOS module power helper active: $helper"
    ok "Power settings stored in: $POWER_CONF_FILE"
    ok "Power daemon service: $POWER_SERVICE_NAME (enabled at boot by the NixOS module)"
    if [ "$pct" = "100" ] && [ "$temp" = "0" ]; then
      info "Power limit 100% and temperature cap off; the daemon keeps the default power limit."
    else
      ok "Power control active and enabled at boot (${pct}% power limit, ${temp}°C temperature cap)."
    fi
    return 0
  fi

  if power_is_nixos; then
    err "NixOS manages system services and sudo rules declaratively; the imperative power setup cannot be installed here."
    info "Add the nvidia-overlay flake module to /etc/nixos/flake.nix and configuration.nix (or import nixos-module.nix), then set:"
    info "  services.nvidia-overlay.powerControl.enable = true;"
    info "  services.nvidia-overlay.powerControl.allowedUsers = [ \"$target_user\" ];"
    info "Then run: sudo nixos-rebuild switch"
    return 1
  fi

  umask 022
  mkdir -p "$POWER_ETC_DIR"
  chmod 755 "$POWER_ETC_DIR"

  local POWER_DIR="$POWER_ETC_DIR"
  local POWER_CONF="$POWER_CONF_FILE"
  local NVSMI="$nvsmi"
  local tmp="$POWER_HELPER_FILE.tmp.$$"
  render_template "$TEMPLATES_DIR/power-helper.sh.in" \
    POWER_DIR POWER_CONF NVSMI > "$tmp" \
    || die "Could not write $POWER_HELPER_FILE."
  chmod 755 "$tmp"
  mv "$tmp" "$POWER_HELPER_FILE"

  tmp="$POWER_DAEMON_FILE.tmp.$$"
  render_template "$TEMPLATES_DIR/power-daemon.sh.in" \
    POWER_CONF NVSMI > "$tmp" \
    || die "Could not write $POWER_DAEMON_FILE."
  chmod 755 "$tmp"
  mv "$tmp" "$POWER_DAEMON_FILE"

  local POWER_DAEMON="$POWER_DAEMON_FILE"
  mkdir -p "$(dirname "$POWER_SERVICE_FILE")"
  tmp="$POWER_SERVICE_FILE.tmp.$$"
  render_template "$TEMPLATES_DIR/power.service.in" \
    POWER_DAEMON > "$tmp" \
    || die "Could not write $POWER_SERVICE_FILE."
  chmod 644 "$tmp"
  mv "$tmp" "$POWER_SERVICE_FILE"

  mkdir -p "$(dirname "$POWER_SUDOERS_FILE")"
  tmp="$POWER_SUDOERS_FILE.tmp.$$"
  printf '%s ALL=(root) NOPASSWD: %s\n' "$target_user" "$POWER_HELPER_FILE" > "$tmp"
  chmod 440 "$tmp"
  if [ -n "$visudo" ]; then
    if ! "$visudo" -cf "$tmp" >/dev/null 2>&1; then
      rm -f "$tmp"
      die "Generated sudoers rule failed validation."
    fi
  fi
  mv "$tmp" "$POWER_SUDOERS_FILE"

  "$systemctl" daemon-reload >/dev/null 2>&1 || true
  "$systemctl" enable --now "$POWER_SERVICE_NAME" >/dev/null 2>&1 || true
  if ! "$POWER_HELPER_FILE" apply "$pct" "$temp" "$pci"; then
    die "Could not apply the GPU power configuration."
  fi
  ok "GPU power helper installed: $POWER_HELPER_FILE"
  ok "Power daemon service installed: $POWER_SERVICE_FILE"
  ok "Power settings stored in: $POWER_CONF_FILE"
  ok "Allowed user for power helper: $target_user"
  if [ "$pct" = "100" ] && [ "$temp" = "0" ]; then
    info "Power limit 100% and temperature cap off; the service keeps the default power limit."
  else
    ok "Power control active and enabled at boot (${pct}% power limit, ${temp}°C temperature cap)."
  fi
}

power_remove() {
  local systemctl pci helper
  [ "$(id -u)" -eq 0 ] || die "Run --power-remove with sudo."
  PATH="/run/current-system/sw/bin:/run/wrappers/bin:$PATH"
  systemctl="$(command -v systemctl 2>/dev/null || true)"
  pci="$(power_read_setting GPU_PCI "$POWER_CONF_FILE")"
  helper="$(power_helper_path || true)"
  if [ -n "$helper" ] && [ "$helper" != "$POWER_HELPER_FILE" ]; then
    "$helper" apply 100 0 "${pci:-0000:01:00.0}" >/dev/null 2>&1 || true
    info "Power control is provided by the NixOS module; disable services.nvidia-overlay.powerControl.enable and run nixos-rebuild switch to remove it."
    return 0
  fi
  if [ -x "$POWER_HELPER_FILE" ]; then
    "$POWER_HELPER_FILE" apply 100 0 "${pci:-0000:01:00.0}" >/dev/null 2>&1 || true
  fi
  if [ -n "$systemctl" ]; then
    "$systemctl" disable --now "$POWER_SERVICE_NAME" >/dev/null 2>&1 || true
  fi
  rm -f "$POWER_HELPER_FILE" "$POWER_DAEMON_FILE" "$POWER_CONF_FILE" "$POWER_SERVICE_FILE" "$POWER_SUDOERS_FILE"
  rmdir --ignore-fail-on-non-empty "$POWER_ETC_DIR" 2>/dev/null || true
  if [ -n "$systemctl" ]; then
    "$systemctl" daemon-reload >/dev/null 2>&1 || true
  fi
  ok "GPU power control helpers and service removed."
}

power_status() {
  local nvsmi="" pci="" pct="" temp="" enabled="" active=""
  header "GPU power control"
  if [ -f "$POWER_CONF_FILE" ]; then
    enabled="$(power_read_setting ENABLED "$POWER_CONF_FILE")"
    pci="$(power_read_setting GPU_PCI "$POWER_CONF_FILE")"
    pct="$(power_read_setting POWER_LIMIT_PCT "$POWER_CONF_FILE")"
    temp="$(power_read_setting TEMP_LIMIT_C "$POWER_CONF_FILE")"
    printf '  Configured:         enabled=%s  limit=%s%%  temp=%s°C  PCI=%s\n' "${enabled:-0}" "${pct:-100}" "${temp:-0}" "${pci:-unknown}"
  else
    info "Power control is not set up yet (run: sudo nvidia-overlay --power-setup)"
  fi
  if have systemctl; then
    active="$(systemctl is-active "$POWER_SERVICE_NAME" 2>/dev/null || true)"
    printf '  Systemd service:    %s (%s)\n' "$POWER_SERVICE_NAME" "${active:-unknown}"
    if systemctl is-enabled "$POWER_SERVICE_NAME" >/dev/null 2>&1; then
      printf '  Boot persistence:   enabled\n'
    else
      printf '  Boot persistence:   disabled\n'
    fi
  fi
  nvsmi="$(command -v nvidia-smi 2>/dev/null || true)"
  if [ -n "$nvsmi" ]; then
    if [ -z "$pci" ]; then
      pci="$(power_detect_pci "$nvsmi")"
    fi
    if [ -n "$pci" ]; then
      local info
      info="$("$nvsmi" -i "$pci" --query-gpu=temperature.gpu,power.limit,power.default_limit,power.min_limit,power.max_limit --format=csv,noheader,nounits 2>/dev/null | head -n1 || true)"
      if [ -n "$info" ]; then
        local t cur def lo hi
        IFS=',' read -r t cur def lo hi <<EOF
$info
EOF
        printf '  Current GPU:        temp=%s°C  limit=%sW  default=%sW  range=%s-%sW\n' \
          "$(printf '%s' "$t" | tr -d ' ')" \
          "$(printf '%s' "$cur" | tr -d ' ')" \
          "$(printf '%s' "$def" | tr -d ' ')" \
          "$(printf '%s' "$lo" | tr -d ' ')" \
          "$(printf '%s' "$hi" | tr -d ' ')"
      fi
    fi
  fi
}
