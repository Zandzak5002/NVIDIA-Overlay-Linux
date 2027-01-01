
ENV_D_FILE="${XDG_CONFIG_HOME:-$HOME/.config}/environment.d/50-nvidia-overlay.conf"
PROFILE_BLOCK_START="# >>> nvidia-overlay >>>"
PROFILE_BLOCK_END="# <<< nvidia-overlay <<<"

remove_profile_block() {
  if [ -f "$HOME/.profile" ] && grep -qF "$PROFILE_BLOCK_START" "$HOME/.profile" 2>/dev/null; then
    local tmp="$HOME/.profile.tmp.$$"
    awk -v s="$PROFILE_BLOCK_START" -v e="$PROFILE_BLOCK_END" '
      $0 == s { skip = 1; next }
      $0 == e { skip = 0; next }
      !skip { print }
    ' "$HOME/.profile" > "$tmp" && mv "$tmp" "$HOME/.profile"
  fi
}

install_env() {
  mkdir -p "$(dirname "$ENV_D_FILE")"
  cat > "$ENV_D_FILE" <<'EOF'
MANGOHUD=1
EOF
  ok "Environment variable MANGOHUD=1 written: $ENV_D_FILE"

  touch "$HOME/.profile"
  remove_profile_block
  {
    printf '\n%s\n' "$PROFILE_BLOCK_START"
    printf 'export MANGOHUD=1\n'
    printf 'case ":$PATH:" in *":$HOME/.local/bin:"*) ;; *) export PATH="$HOME/.local/bin:$PATH" ;; esac\n'
    printf '%s\n' "$PROFILE_BLOCK_END"
  } >> "$HOME/.profile"

  if have systemctl && systemctl --user set-environment MANGOHUD=1 >/dev/null 2>&1; then
    ok "MANGOHUD=1 set for the current session (new apps)."
  else
    warn "Could not set MANGOHUD=1 in the current session; it becomes active after logging in again."
  fi
  if have systemctl && systemctl --user set-environment "PATH=$HOME/.local/bin:$PATH" >/dev/null 2>&1; then
    info "Added $HOME/.local/bin to PATH for the current session (new apps)."
  fi
  if have dbus-update-activation-environment; then
    dbus-update-activation-environment --systemd MANGOHUD=1 PATH >/dev/null 2>&1 || true
  fi
}

uninstall_env() {
  rm -f "$ENV_D_FILE"
  remove_profile_block
  if have systemctl; then
    systemctl --user unset-environment MANGOHUD >/dev/null 2>&1 || true
  fi
}
