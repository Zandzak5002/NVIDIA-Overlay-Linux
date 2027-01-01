# shellcheck shell=bash
# Shared helpers for the nvidia-overlay installer.

if [ -t 1 ]; then
  C_RESET=$'\033[0m'
  C_BOLD=$'\033[1m'
  C_GREEN=$'\033[32m'
  C_YELLOW=$'\033[33m'
  C_RED=$'\033[31m'
  C_CYAN=$'\033[36m'
else
  C_RESET=""
  C_BOLD=""
  C_GREEN=""
  C_YELLOW=""
  C_RED=""
  C_CYAN=""
fi

info() { printf '  %s\n' "$*"; }
ok()   { printf '  %s[ok]%s %s\n' "$C_GREEN" "$C_RESET" "$*"; }
warn() { printf '  %s[warn]%s %s\n' "$C_YELLOW" "$C_RESET" "$*"; }
err()  { printf '  %s[error]%s %s\n' "$C_RED" "$C_RESET" "$*" >&2; }
die()  { err "$*"; exit 1; }
have() { command -v "$1" >/dev/null 2>&1; }

backup_file() {
  local f="$1" b
  [ -e "$f" ] || return 0
  b="${f}.bak.$(date +%Y%m%d-%H%M%S)"
  cp -a "$f" "$b" && info "Backup created: $b"
}

header() {
  printf '\n%s%s%s\n' "$C_BOLD" "$*" "$C_RESET"
}

# Ask yes/no; $1 = question, $2 = default (y or n)
ask_yes_no() {
  local question="$1" default="${2:-y}" answer hint
  if [ "$default" = "y" ]; then hint="[Y/n]"; else hint="[y/N]"; fi
  while true; do
    printf '  %s %s: ' "$question" "$hint"
    if ! IFS= read -r answer; then
      # No input (EOF): use the default
      answer="$default"
      printf '\n'
    fi
    answer="${answer:-$default}"
    case "$answer" in
      y|Y|yes|Yes|YES) return 0 ;;
      n|N|no|No|NO) return 1 ;;
      *) info "Please answer with y or n." ;;
    esac
  done
}

# Ask for a choice from a numbered list; $1 = default number.
# The prompt goes to stderr so the answer can be captured via $(...).
ask_choice() {
  local default="$1" answer
  printf '  Choice [%s]: ' "$default" >&2
  if ! IFS= read -r answer; then
    answer="$default"
    printf '\n' >&2
  fi
  answer="${answer:-$default}"
  printf '%s' "$answer"
}

# Replace @KEY@ placeholders in a template file and write to stdout.
# Values are taken from variables with the same name (like PATTERN).
# Usage: render_template file PATTERN1 PATTERN2 ... > output
render_template() {
  local src="$1"; shift
  local line var
  while IFS= read -r line || [ -n "$line" ]; do
    for var in "$@"; do
      line="${line//@${var}@/${!var}}"
    done
    printf '%s\n' "$line"
  done < "$src"
}
