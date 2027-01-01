# shellcheck shell=bash
# Make sure mangohud, socat and (for testing) vulkan-tools are available.
# On NixOS, missing packages are installed in the user's nix profile
# (no sudo / no changes to configuration.nix needed).

nix_profile_add() {
  local features="nix-command flakes"
  if have nix; then
    nix --extra-experimental-features "$features" profile add "$@"
  else
    return 1
  fi
}

ensure_packages() {
  local missing=()

  # ~/.nix-profile/bin may be missing from PATH in a non-login shell
  case ":$PATH:" in
    *":$HOME/.nix-profile/bin:"*) ;;
    *) PATH="$HOME/.nix-profile/bin:$PATH"; export PATH ;;
  esac

  have mangohud || missing+=("nixpkgs#mangohud")
  have socat    || missing+=("nixpkgs#socat")
  have yad      || missing+=("nixpkgs#yad")
  if ! have vkcube && ! have vkgears; then
    missing+=("nixpkgs#vulkan-tools")
  fi

  if [ "${#missing[@]}" -gt 0 ]; then
    if [ "${SKIP_PACKAGES:-0}" = "1" ]; then
      die "Missing packages (${missing[*]}); run without --no-packages or install them yourself."
    fi
    info "Installing packages via nix profile: ${missing[*]}"
    if ! nix_profile_add "${missing[@]}"; then
      die "Could not install packages via nix profile. Install manually: nix profile add ${missing[*]}"
    fi
    export PATH="$HOME/.nix-profile/bin:$PATH"
    hash -r
  fi

  MANGOHUD_BIN="$(command -v mangohud 2>/dev/null || true)"
  SOCAT_BIN="$(command -v socat 2>/dev/null || true)"
  TIMEOUT_BIN="$(command -v timeout 2>/dev/null || true)"
  [ -n "$TIMEOUT_BIN" ] || TIMEOUT_BIN="/run/current-system/sw/bin/timeout"

  [ -n "$MANGOHUD_BIN" ] || die "mangohud is still not found in PATH."
  [ -n "$SOCAT_BIN" ]   || die "socat is still not found in PATH."

  # Python + PyGObject + GTK3 runtime, only for the optional desktop overlay.
  # It is disabled by default, so we skip the (heavier) runtime unless enabled.
  if [ "${DESKTOP_OVERLAY:-0}" = "1" ]; then
    if ! have nvidia-overlay-python; then
      if [ "${SKIP_PACKAGES:-0}" = "1" ]; then
        die "nvidia-overlay-python is missing; run without --no-packages."
      fi
      if [ ! -f "$SCRIPT_DIR/flake.nix" ]; then
        die "flake.nix is missing next to $SCRIPT_DIR/install.sh; cannot install the overlay runtime."
      fi
      info "Installing GTK overlay runtime (nvidia-overlay-python)..."
      if ! nix_profile_add "path:$SCRIPT_DIR#overlay-python"; then
        die "Could not install nvidia-overlay-python via nix profile."
      fi
      export PATH="$HOME/.nix-profile/bin:$PATH"
      hash -r
    fi
  else
    info "Desktop overlay is off (default); GTK overlay runtime is not needed."
  fi

  OVERLAY_PYTHON="$(command -v nvidia-overlay-python 2>/dev/null || true)"
  if [ "${DESKTOP_OVERLAY:-0}" = "1" ] && [ -z "$OVERLAY_PYTHON" ]; then
    die "nvidia-overlay-python is still not found in PATH."
  fi

  ok "mangohud: $MANGOHUD_BIN"
  ok "socat: $SOCAT_BIN"
  if [ -n "$OVERLAY_PYTHON" ]; then
    ok "nvidia-overlay-python: $OVERLAY_PYTHON"
  fi
  if have vkcube; then ok "vkcube: $(command -v vkcube)"; fi
}
