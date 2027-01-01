# shellcheck shell=bash
# Shortcut Alt+R: KDE (KGlobalAccel) or GNOME (gsettings), with instructions
# for other desktops. The shortcut calls toggle.sh, which toggles the overlay
# through the MangoHud control socket (also works in native Wayland apps).

KDE_DESKTOP_NAME="nvidia-overlay-toggle.desktop"
KDE_KEY_CODE=134217810   # Qt key code for Alt+R (0x08000052)
KDE_ACTION_ID="['$KDE_DESKTOP_NAME', '_launch', 'NVIDIA-overlay', 'Toggle overlay']"

detect_desktop() {
  local de="${NVIDIA_OVERLAY_DESKTOP:-${XDG_CURRENT_DESKTOP:-${DESKTOP_SESSION:-}}}"
  printf '%s' "$de" | tr '[:upper:]' '[:lower:]'
}

install_shortcut() {
  local de
  de="$(detect_desktop)"
  case "$de" in
    *kde*|*plasma*)
      install_shortcut_kde
      ;;
    *gnome*|*unity*)
      install_shortcut_gnome
      ;;
    *)
      warn "Unknown desktop environment ('${de:-empty}'); shortcut not configured automatically."
      warn "Create a manual shortcut for command: $TOGGLE_SH  (e.g. Alt+R)."
      ;;
  esac
}

# --- KDE Plasma (KGlobalAccel) ---

install_shortcut_kde() {
  local dir="$HOME/.local/share/kglobalaccel"
  local desktop_file="$dir/$KDE_DESKTOP_NAME"
  mkdir -p "$dir"
  render_template "$TEMPLATES_DIR/kglobalaccel.desktop.in" TOGGLE_SH > "$desktop_file"
  chmod 755 "$desktop_file"

  if have kbuildsycoca6; then
    kbuildsycoca6 --noincremental >/dev/null 2>&1 || true
  fi

  if have gdbus \
    && gdbus call --session --dest org.kde.kglobalaccel --object-path /kglobalaccel \
         --method org.kde.KGlobalAccel.doRegister "$KDE_ACTION_ID" >/dev/null 2>&1 \
    && gdbus call --session --dest org.kde.kglobalaccel --object-path /kglobalaccel \
         --method org.kde.KGlobalAccel.setShortcut "$KDE_ACTION_ID" "[$KDE_KEY_CODE]" "uint32 6" >/dev/null 2>&1; then
    ok "KDE shortcut configured: Alt+R = toggle overlay."
  else
    warn "Could not configure the KDE shortcut directly (are you running this inside a KDE session?)."
    warn "Set it manually: System Settings -> Shortcuts -> Custom Shortcuts,"
    warn "Command: $TOGGLE_SH, key: Alt+R. (Or log in again and run: ./install.sh --apply)"
  fi
}

uninstall_shortcut_kde() {
  if have gdbus; then
    gdbus call --session --dest org.kde.kglobalaccel --object-path /kglobalaccel \
      --method org.kde.KGlobalAccel.unRegister "$KDE_ACTION_ID" >/dev/null 2>&1 || true
  fi
  rm -f "$HOME/.local/share/kglobalaccel/$KDE_DESKTOP_NAME"
  if have kbuildsycoca6; then
    kbuildsycoca6 --noincremental >/dev/null 2>&1 || true
  fi
  # Remove the section from kglobalshortcutsrc (best effort)
  local rc="$HOME/.config/kglobalshortcutsrc"
  if [ -f "$rc" ] && grep -qF "[services][$KDE_DESKTOP_NAME]" "$rc"; then
    local tmp="$rc.tmp.$$"
    awk -v hdr="[services][$KDE_DESKTOP_NAME]" '
      $0 == hdr { skip = 1; next }
      /^\[/ { skip = 0 }
      !skip { print }
    ' "$rc" > "$tmp" && mv "$tmp" "$rc"
  fi
}

# --- GNOME (gsettings custom keybindings) ---

GNOME_MEDIA_SCHEMA="org.gnome.settings-daemon.plugins.media-keys"
GNOME_CK_SCHEMA="org.gnome.settings-daemon.plugins.media-keys.custom-keybinding"
GNOME_CK_PATH="/org/gnome/settings-daemon/plugins/media-keys/custom-keybindings/nvidia-overlay/"

install_shortcut_gnome() {
  if ! have gsettings; then
    warn "gsettings not found; GNOME shortcut not configured."
    warn "Create a manual shortcut for: $TOGGLE_SH (e.g. Alt+R)."
    return 1
  fi

  local list
  if ! list="$(gsettings get "$GNOME_MEDIA_SCHEMA" custom-keybindings 2>/dev/null)"; then
    warn "Could not read GNOME settings (no GNOME session or schema missing)."
    warn "Create a manual shortcut for: $TOGGLE_SH (e.g. Alt+R)."
    return 1
  fi

  case "$list" in
    *"'$GNOME_CK_PATH'"*|*"\"$GNOME_CK_PATH\""*)
      ;;
    "@as []"|"[]"|"")
      list="['$GNOME_CK_PATH']"
      ;;
    *)
      list="${list%]}, '$GNOME_CK_PATH']"
      ;;
  esac

  if ! gsettings set "$GNOME_MEDIA_SCHEMA" custom-keybindings "$list" 2>/dev/null; then
    warn "Could not configure the GNOME shortcut."
    warn "Create a manual shortcut for: $TOGGLE_SH (e.g. Alt+R)."
    return 1
  fi
  gsettings set "${GNOME_CK_SCHEMA}:${GNOME_CK_PATH}" name 'NVIDIA-overlay on/off' 2>/dev/null || true
  gsettings set "${GNOME_CK_SCHEMA}:${GNOME_CK_PATH}" command "$TOGGLE_SH" 2>/dev/null || true
  gsettings set "${GNOME_CK_SCHEMA}:${GNOME_CK_PATH}" binding '<Alt>r' 2>/dev/null || true
  ok "GNOME shortcut configured: Alt+R = toggle overlay."
}

uninstall_shortcut_gnome() {
  have gsettings || return 0
  local list
  list="$(gsettings get "$GNOME_MEDIA_SCHEMA" custom-keybindings 2>/dev/null || true)"
  [ -n "$list" ] || return 0

  list="${list//\'$GNOME_CK_PATH\', /}"
  list="${list//, \'$GNOME_CK_PATH\'/}"
  list="${list//\'$GNOME_CK_PATH\'/}"
  case "$list" in
    "@as []"|"[]"|"[, ]"|"[ ]"|"@as [ ]"|"") list="@as []" ;;
  esac
  gsettings set "$GNOME_MEDIA_SCHEMA" custom-keybindings "$list" 2>/dev/null || true
  gsettings reset "${GNOME_CK_SCHEMA}:${GNOME_CK_PATH}" name 2>/dev/null || true
  gsettings reset "${GNOME_CK_SCHEMA}:${GNOME_CK_PATH}" command 2>/dev/null || true
  gsettings reset "${GNOME_CK_SCHEMA}:${GNOME_CK_PATH}" binding 2>/dev/null || true
}

uninstall_shortcut() {
  local de
  de="$(detect_desktop)"
  case "$de" in
    *kde*|*plasma*) uninstall_shortcut_kde ;;
    *gnome*|*unity*) uninstall_shortcut_gnome ;;
  esac
}
