# shellcheck shell=bash
# Start/stop the always-on-top desktop overlay (across all apps / whole desktop).

DESKTOP_PIDFILE="${XDG_RUNTIME_DIR:-/tmp}/nvidia-overlay-desktop.pid"

stop_desktop_overlay() {
  local pid=""
  if [ -f "$DESKTOP_PIDFILE" ]; then
    pid="$(cat "$DESKTOP_PIDFILE" 2>/dev/null || true)"
    if [ -n "$pid" ] && kill -0 "$pid" 2>/dev/null; then
      kill "$pid" 2>/dev/null || true
      sleep 0.3
      kill -9 "$pid" 2>/dev/null || true
    fi
    rm -f "$DESKTOP_PIDFILE"
  fi
}

install_desktop_overlay() {
  if [ "${DO_DESKTOP:-1}" != "1" ]; then
    return 0
  fi

  mkdir -p "$(dirname "$AUTOSTART_DESKTOP")"

  if [ "$DESKTOP_OVERLAY" != "1" ]; then
    rm -f "$AUTOSTART_DESKTOP"
    stop_desktop_overlay
    ok "Desktop overlay disabled (DESKTOP_OVERLAY=0)."
    return 0
  fi

  render_template "$TEMPLATES_DIR/autostart.desktop.in" DESKTOP_LAUNCHER > "$AUTOSTART_DESKTOP"
  chmod 644 "$AUTOSTART_DESKTOP"
  ok "Autostart configured: $AUTOSTART_DESKTOP"

  stop_desktop_overlay
  if [ -z "${DISPLAY:-}" ] && [ -z "${WAYLAND_DISPLAY:-}" ]; then
    info "No graphical session in this shell; the desktop overlay starts automatically at next login."
    return 0
  fi

  if have setsid; then
    setsid "$DESKTOP_LAUNCHER" >/dev/null 2>&1 < /dev/null &
  else
    ( "$DESKTOP_LAUNCHER" >/dev/null 2>&1 < /dev/null & )
  fi
  local i
  for i in 1 2 3 4 5 6 7 8 9 10; do
    [ -f "$DESKTOP_PIDFILE" ] && break
    sleep 0.2
  done
  if [ -f "$DESKTOP_PIDFILE" ] && kill -0 "$(cat "$DESKTOP_PIDFILE" 2>/dev/null)" 2>/dev/null; then
    ok "Desktop overlay started (across all apps / whole desktop)."
  else
    warn "Desktop overlay could not start immediately; it will start automatically after logging in again."
  fi
}
