
record_package() {
  local name="$1" file
  [ -n "$name" ] || return 0
  [ -n "${SETTINGS_DIR:-}" ] || return 0
  file="$SETTINGS_DIR/installed-packages.txt"
  mkdir -p "$SETTINGS_DIR"
  [ -f "$file" ] && grep -qxF "$name" "$file" 2>/dev/null && return 0
  printf '%s\n' "$name" >> "$file"
}

nix_profile_add() {
  local features="nix-command flakes"
  if have nix; then
    nix --extra-experimental-features "$features" profile add "$@"
  else
    return 1
  fi
}

nix_profile_remove() {
  local features="nix-command flakes"
  if have nix; then
    nix --extra-experimental-features "$features" profile remove "$@"
  else
    return 1
  fi
}

purge_packages() {
  local file="$1" name
  [ -f "$file" ] || return 0
  if ! have nix; then
    warn "nix not found; cannot remove packages from your profile."
    return 0
  fi
  while IFS= read -r name; do
    [ -n "$name" ] || continue
    if [ "$name" = "nvidia-overlay-python" ] || [ "$name" = "overlay-python" ]; then
      if nix_profile_remove "overlay-python" >/dev/null 2>&1 || nix_profile_remove "nvidia-overlay-python" >/dev/null 2>&1; then
        ok "Removed from nix profile: overlay-python"
      fi
    else
      if nix_profile_remove "$name" >/dev/null 2>&1; then
        ok "Removed from nix profile: $name"
      else
        info "Not removed (not in your nix profile or managed system-wide): $name"
      fi
    fi
  done < "$file"
}

mangohud_is_patched() {
  local bin resolved
  bin="$(command -v mangohud 2>/dev/null || true)"
  [ -n "$bin" ] || return 1
  resolved="$(readlink -f "$bin" 2>/dev/null || true)"
  case "$resolved" in
    *mangohud-*-patched*) return 0 ;;
  esac
  return 1
}

install_mangohud_layer() {
  local bin real layer_src layer_dir layer_dst tmp
  bin="$(command -v mangohud 2>/dev/null || true)"
  [ -n "$bin" ] || return 0
  real="$(readlink -f "$bin" 2>/dev/null || true)"
  case "$real" in
    *mangohud-*-patched*) ;;
    *) return 0 ;;
  esac
  layer_src="$(dirname "$(dirname "$real")")/share/vulkan/implicit_layer.d/MangoHud.x86_64.json"
  [ -f "$layer_src" ] || return 0
  layer_dir="$CONFIG_HOME/vulkan/implicit_layer.d"
  layer_dst="$layer_dir/MangoHud.x86_64.json"
  mkdir -p "$layer_dir"
  tmp="$layer_dst.tmp.$$"
  cp -a "$layer_src" "$tmp" && chmod 644 "$tmp" && mv "$tmp" "$layer_dst" || return 1
  ok "MangoHud Vulkan layer override installed: $layer_dst"
}

ensure_packages() {
  local missing=() missing_names=()

  case ":$PATH:" in
    *":$HOME/.nix-profile/bin:"*) ;;
    *) PATH="$HOME/.nix-profile/bin:$PATH"; export PATH ;;
  esac

  if ! mangohud_is_patched; then
    if [ "${SKIP_PACKAGES:-0}" = "1" ]; then
      if ! have mangohud; then
        die "Missing packages (mangohud); run without --no-packages or install them yourself."
      fi
    else
      info "Installing patched MangoHud (fixes horizontal top-right alignment)..."
      if nix_profile_add "path:$SCRIPT_DIR#mangohud-patched"; then
        export PATH="$HOME/.nix-profile/bin:$PATH"
        hash -r
        record_package "mangohud-patched"
      elif have mangohud; then
        warn "Could not install patched MangoHud; using existing mangohud."
      else
        die "Could not install patched MangoHud via nix profile."
      fi
    fi
  fi
  if ! have socat; then
    missing+=("nixpkgs#socat")
    missing_names+=("socat")
  fi
  if ! have vkcube && ! have vkgears; then
    missing+=("nixpkgs#vulkan-tools")
    missing_names+=("vulkan-tools")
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
    local pkg
    for pkg in "${missing_names[@]}"; do
      record_package "$pkg"
    done
  fi

  if ! have nvidia-overlay-python; then
    if [ "${SKIP_PACKAGES:-0}" = "1" ]; then
      die "nvidia-overlay-python is missing; run without --no-packages or install it yourself."
    fi
    if [ ! -f "$SCRIPT_DIR/flake.nix" ]; then
      die "flake.nix is missing next to $SCRIPT_DIR/install.sh; cannot install the GTK runtime."
    fi
    info "Installing GTK runtime (nvidia-overlay-python) for the graphical settings..."
    if ! nix_profile_add "path:$SCRIPT_DIR#overlay-python"; then
      die "Could not install nvidia-overlay-python via nix profile."
    fi
    export PATH="$HOME/.nix-profile/bin:$PATH"
    hash -r
    record_package "overlay-python"
  fi

  MANGOHUD_BIN="$(command -v mangohud 2>/dev/null || true)"
  SOCAT_BIN="$(command -v socat 2>/dev/null || true)"
  TIMEOUT_BIN="$(command -v timeout 2>/dev/null || true)"
  [ -n "$TIMEOUT_BIN" ] || TIMEOUT_BIN="/run/current-system/sw/bin/timeout"
  OVERLAY_PYTHON="$(command -v nvidia-overlay-python 2>/dev/null || true)"

  [ -n "$MANGOHUD_BIN" ] || die "mangohud is still not found in PATH."
  [ -n "$SOCAT_BIN" ]   || die "socat is still not found in PATH."
  [ -n "$OVERLAY_PYTHON" ] || die "nvidia-overlay-python is still not found in PATH."

  ok "mangohud: $MANGOHUD_BIN"
  ok "socat: $SOCAT_BIN"
  ok "nvidia-overlay-python: $OVERLAY_PYTHON"
  if have vkcube; then ok "vkcube: $(command -v vkcube)"; fi
}
