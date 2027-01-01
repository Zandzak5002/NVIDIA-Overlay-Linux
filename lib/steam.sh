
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
}
