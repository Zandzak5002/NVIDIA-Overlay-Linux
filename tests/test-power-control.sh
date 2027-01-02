#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
T="$(mktemp -d "${TMPDIR:-/tmp}/nvidia-overlay-power-test.XXXXXX")"
cleanup() {
  if [ -n "${DAEMON_PID:-}" ]; then
    kill "$DAEMON_PID" 2>/dev/null || true
  fi
  rm -rf "$T"
}
trap cleanup EXIT

mkdir -p "$T/etc"
cat > "$T/nvidia-smi" <<'EOF'
#!/bin/sh
printf '%s\n' "$*" >> "$TESTLOG"
if [ "$1" = "--query-gpu=pci.bus_id" ]; then
  echo "00000000:01:00.0"
  exit 0
fi
if [ "$1" = "-i" ]; then
  shift 2
fi
case "$1" in
  --query-gpu=power.default_limit,power.min_limit,power.max_limit)
    echo "70.00, 35.00, 70.00"
    ;;
  --query-gpu=temperature.gpu,power.limit,power.default_limit,power.min_limit,power.max_limit)
    temp="$(cat "$TESTSTATE.temp" 2>/dev/null || echo 60)"
    power="$(cat "$TESTSTATE.power" 2>/dev/null || echo 70)"
    echo "$temp, $power.00, 70.00, 35.00, 70.00"
    ;;
  --query-gpu=power.limit,power.default_limit)
    power="$(cat "$TESTSTATE.power" 2>/dev/null || echo 70)"
    echo "$power.00, 70.00"
    ;;
  -pl)
    echo "$2" > "$TESTSTATE.power"
    ;;
  *)
    echo "unexpected nvidia-smi call: $*" >&2
    exit 1
    ;;
esac
EOF
chmod 755 "$T/nvidia-smi"

render_template() {
  local src="$1" dest="$2"
  shift 2
  local content
  content="$(cat "$src")"
  while [ "$#" -gt 0 ]; do
    local key="$1" value="$2"
    shift 2
    content="${content//@${key}@/$value}"
  done
  printf '%s' "$content" > "$dest"
}

render_template "$ROOT/templates/power-helper.sh.in" "$T/etc/gpu-power-helper" \
  POWER_DIR "$T/etc" POWER_CONF "$T/etc/power.conf" NVSMI "$T/nvidia-smi"
chmod 755 "$T/etc/gpu-power-helper"
render_template "$ROOT/templates/power-daemon.sh.in" "$T/etc/power-daemon.sh" \
  POWER_CONF "$T/etc/power.conf" NVSMI "$T/nvidia-smi"
chmod 755 "$T/etc/power-daemon.sh"
render_template "$ROOT/templates/power.service.in" "$T/etc/power.service" \
  POWER_DAEMON "$T/etc/power-daemon.sh"

export TESTLOG="$T/log"
export TESTSTATE="$T/state"
: > "$TESTLOG"
echo 60 > "$T/state.temp"
echo 70 > "$T/state.power"

"$T/etc/gpu-power-helper" apply 90 80 0000:01:00.0
grep -qF 'ENABLED="1"' "$T/etc/power.conf"
grep -qF 'POWER_LIMIT_PCT="90"' "$T/etc/power.conf"
grep -qF 'TEMP_LIMIT_C="80"' "$T/etc/power.conf"
[ "$(cat "$T/state.power")" = "63" ] || { echo "expected 63W after 90% limit, got $(cat "$T/state.power")" >&2; exit 1; }

if "$T/etc/gpu-power-helper" apply 40 80 0000:01:00.0 >/dev/null 2>&1; then
  echo "helper accepted invalid 40% limit" >&2
  exit 1
fi
if "$T/etc/gpu-power-helper" apply 90 101 0000:01:00.0 >/dev/null 2>&1; then
  echo "helper accepted invalid temperature limit" >&2
  exit 1
fi

echo 85 > "$T/state.temp"
"$T/etc/power-daemon.sh" > "$T/daemon.log" 2>&1 &
DAEMON_PID=$!
sleep 4.5
kill "$DAEMON_PID" 2>/dev/null || true
wait "$DAEMON_PID" 2>/dev/null || true
DAEMON_PID=""
power_after="$(cat "$T/state.power")"
if [ "$power_after" -ge 63 ]; then
  echo "daemon did not lower power limit under high temperature (got ${power_after}W)" >&2
  exit 1
fi
grep -qF 'power limit:' "$T/daemon.log"

"$T/etc/gpu-power-helper" apply 100 0 0000:01:00.0
grep -qF 'ENABLED="0"' "$T/etc/power.conf"
[ "$(cat "$T/state.power")" = "70" ] || { echo "expected default 70W restored, got $(cat "$T/state.power")" >&2; exit 1; }

echo 60 > "$T/state.temp"
echo 63 > "$T/state.power"
"$T/etc/power-daemon.sh" > "$T/daemon-disabled.log" 2>&1 &
DAEMON_PID=$!
sleep 3.5
kill "$DAEMON_PID" 2>/dev/null || true
wait "$DAEMON_PID" 2>/dev/null || true
DAEMON_PID=""
[ "$(cat "$T/state.power")" = "70" ] || { echo "daemon did not restore default 70W while disabled, got $(cat "$T/state.power")" >&2; exit 1; }
grep -qF 'power limit restored:' "$T/daemon-disabled.log"
grep -qF 'ExecStart=/bin/sh' "$T/etc/power.service"

printf 'Power control tests passed.\n'
