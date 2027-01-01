# shellcheck shell=bash
# Enable the overlay for all Vulkan apps in the user's session (MANGOHUD=1).

ENV_D_FILE="${XDG_CONFIG_HOME:-$HOME/.config}/environment.d/50-nvidia-overlay.conf"
PROFILE_BLOCK_START="# >>> nvidia-overlay >>>"
PROFILE_BLOCK_END="# <<< nvidia-overlay <<<"

install_env() {
  mkdir -p "$(dirname "$ENV_D_FILE")"
  cat > "$ENV_D_FILE" <<'EOF'
# Managed by nvidia-overlay (install.sh). Enables the MangoHud overlay
# for all Vulkan apps. Remove with: ./install.sh --uninstall
MANGOHUD=1
EOF
  ok "Environment variable MANGOHUD=1 written: $ENV_D_FILE"

  # Extra safety net for login shells (and desktops that read ~/.profile)
  touch "$HOME/.profile"
  if ! grep -qF "$PROFILE_BLOCK_START" "$HOME/.profile" 2>/dev/null; then
    {
      printf '\n%s\n' "$PROFILE_BLOCK_START"
      printf 'export MANGOHUD=1\n'
      printf '%s\n' "$PROFILE_BLOCK_END"
    } >> "$HOME/.profile"
  fi

  # Apply immediately in the current session (for newly started apps)
  if have systemctl && systemctl --user set-environment MANGOHUD=1 >/dev/null 2>&1; then
    ok "MANGOHUD=1 set for the current session (new apps)."
  else
    warn "Could not set MANGOHUD=1 in the current session; it becomes active after logging in again."
  fi
  if have dbus-update-activation-environment; then
    dbus-update-activation-environment --systemd MANGOHUD=1 >/dev/null 2>&1 || true
  fi
}

uninstall_env() {
  rm -f "$ENV_D_FILE"
  if [ -f "$HOME/.profile" ] && grep -qF "$PROFILE_BLOCK_START" "$HOME/.profile" 2>/dev/null; then
    local tmp="$HOME/.profile.tmp.$$"
    awk -v s="$PROFILE_BLOCK_START" -v e="$PROFILE_BLOCK_END" '
      $0 == s { skip = 1; next }
      $0 == e { skip = 0; next }
      !skip { print }
    ' "$HOME/.profile" > "$tmp" && mv "$tmp" "$HOME/.profile"
  fi
  if have systemctl; then
    systemctl --user unset-environment MANGOHUD >/dev/null 2>&1 || true
  fi
}
