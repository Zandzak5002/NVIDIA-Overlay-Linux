
steam_present() {
  local dir manifest
  for dir in "$HOME/.local/share/Steam/steamapps" "$HOME/.steam/steam/steamapps" "$HOME/.steam/debian-installation/steamapps"; do
    [ -d "$dir" ] || continue
    for manifest in "$dir"/appmanifest_*.acf; do
      [ -f "$manifest" ] && return 0
    done
  done
  return 1
}

show_steam_help() {
  header "$(t steam_header)"
  local dir manifest appid name found=0
  local -A seen=()
  for dir in "$HOME/.local/share/Steam/steamapps" "$HOME/.steam/steam/steamapps" "$HOME/.steam/debian-installation/steamapps"; do
    [ -d "$dir" ] || continue
    for manifest in "$dir"/appmanifest_*.acf; do
      [ -f "$manifest" ] || continue
      appid="$(sed -n 's/^[[:space:]]*"appid"[[:space:]]*"\([0-9]*\)".*/\1/p' "$manifest" | head -n1)"
      name="$(sed -n 's/^[[:space:]]*"name"[[:space:]]*"\(.*\)".*/\1/p' "$manifest" | head -n1)"
      [ -n "$name" ] || continue
      [ -n "${seen[$appid]:-}" ] && continue
      seen["$appid"]=1
      if [ "$found" = "0" ]; then
        info "$(t steam_detected)"
        found=1
      fi
      info "    - ${name} (appid ${appid:-unknown})"
    done
  done
  if [ "$found" = "0" ]; then
    info "$(t steam_no_games)"
  fi
  printf '\n'
  info "$(t steam_step1)"
  info "$(t steam_step2)"
  info "$(t steam_step3)"
  info "$(t steam_step4)"
  info "$(t steam_step5)"
  info "$(t steam_note)"
  info "$(t steam_auto_apply)"
}

steam_python_bin() {
  local py=""
  if [ -n "${NVIDIA_OVERLAY_PYTHON:-}" ] && [ -x "${NVIDIA_OVERLAY_PYTHON}" ]; then
    printf '%s' "$NVIDIA_OVERLAY_PYTHON"
    return 0
  fi
  py="$(command -v nvidia-overlay-python 2>/dev/null || true)"
  if [ -z "$py" ] && [ -x "$HOME/.nix-profile/bin/nvidia-overlay-python" ]; then
    py="$HOME/.nix-profile/bin/nvidia-overlay-python"
  fi
  if [ -z "$py" ]; then
    py="$(command -v python3 2>/dev/null || true)"
  fi
  printf '%s' "$py"
}

steam_apply_changes() {
  local py changes
  py="$(steam_python_bin)"
  if [ -z "$py" ]; then
    err "Python was not found; install the GTK runtime with: install.sh --apply"
    return 1
  fi
  changes="$SETTINGS_DIR/steam-changes.json"
  "$py" "$TEMPLATES_DIR/steam_config.py" apply --changes "$changes"
}

steam_revert_changes() {
  local py changes
  py="$(steam_python_bin)"
  if [ -z "$py" ]; then
    err "Python was not found; install the GTK runtime with: install.sh --apply"
    return 1
  fi
  changes="$SETTINGS_DIR/steam-changes.json"
  "$py" "$TEMPLATES_DIR/steam_config.py" revert --changes "$changes"
}
