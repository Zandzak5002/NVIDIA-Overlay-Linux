# shellcheck shell=bash
# Modrinth App integration: configures the wrapper hook so Minecraft starts
# through minecraft-wrapper.sh (with the right MangoHud config).

install_minecraft() {
  local db="$HOME/.local/share/ModrinthApp/app.db"
  if [ ! -f "$db" ]; then
    info "Modrinth App not found; skipping Minecraft integration."
    info "For other OpenGL games: start them via 'mangohud <program>' or use 'mangohud %command%' (Steam)."
    return 0
  fi

  local sqlite_bin=""
  if have sqlite3; then
    sqlite_bin="$(command -v sqlite3)"
  else
    info "sqlite3 is missing; installing sqlite-interactive via nix profile..."
    if [ "${SKIP_PACKAGES:-0}" != "1" ] && nix_profile_add "nixpkgs#sqlite-interactive" >/dev/null 2>&1; then
      export PATH="$HOME/.nix-profile/bin:$PATH"
      hash -r
      if have sqlite3; then sqlite_bin="$(command -v sqlite3)"; fi
    fi
  fi

  if [ -z "$sqlite_bin" ]; then
    warn "Could not use sqlite3; set the wrapper manually:"
    warn "Modrinth App -> Settings -> Launch hooks -> Wrapper: $MC_WRAPPER"
    return 0
  fi

  # Already configured? Do nothing (also avoids creating large backups every time).
  local current=""
  current="$("$sqlite_bin" -readonly "$db" "SELECT COALESCE(hook_wrapper,'') FROM settings WHERE id=0;" 2>/dev/null || true)"
  if [ "$current" = "$MC_WRAPPER" ]; then
    ok "Modrinth App: wrapper hook is already set ($MC_WRAPPER)."
    return 0
  fi

  # Do NOT create a backup of the database: app.db contains account
  # credentials/tokens, and a copy in /tmp or the home directory would leave
  # those readable by other users. Update the hook in place instead.
  if "$sqlite_bin" -cmd ".timeout 5000" "$db" \
      "UPDATE settings SET hook_wrapper='$MC_WRAPPER' WHERE id=0;" >/dev/null 2>&1; then
    local hook
    hook="$("$sqlite_bin" -readonly "$db" "SELECT COALESCE(hook_wrapper,'') FROM settings WHERE id=0;" 2>/dev/null || true)"
    if [ "$hook" = "$MC_WRAPPER" ]; then
      ok "Modrinth App: wrapper hook set to $MC_WRAPPER"
      if pgrep -u "$(id -u)" -f '/ModrinthApp' >/dev/null 2>&1; then
        info "Note: Modrinth App is running; restart it to use the overlay in Minecraft."
      fi
    else
      warn "Could not verify the wrapper hook; set it manually: Modrinth App -> Launch hooks -> Wrapper = $MC_WRAPPER"
    fi
  else
    warn "Could not update the Modrinth App database; set it manually:"
    warn "Modrinth App -> Settings -> Launch hooks -> Wrapper = $MC_WRAPPER"
  fi
}

uninstall_minecraft() {
  local db="$HOME/.local/share/ModrinthApp/app.db"
  [ -f "$db" ] || return 0
  local sqlite_bin=""
  if have sqlite3; then
    sqlite_bin="$(command -v sqlite3)"
  fi
  [ -n "$sqlite_bin" ] || return 0
  if "$sqlite_bin" -cmd ".timeout 5000" "$db" \
      "UPDATE settings SET hook_wrapper='' WHERE id=0 AND hook_wrapper='$MC_WRAPPER';" >/dev/null 2>&1; then
    ok "Modrinth App: wrapper hook cleared."
  fi
}
