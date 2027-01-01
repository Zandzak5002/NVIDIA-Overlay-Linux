# shellcheck shell=bash
# NVIDIA GPU detection. Works for any NVIDIA card (RTX 3050, RTX 4060, ...)
# and does not need per-model configuration.

# Normalize a PCI address to the format MangoHud expects:
#   00000000:01:00.0  ->  0000:01:00.0
normalize_pci_addr() {
  local b="$1"
  b="${b#0x}"
  b="$(printf '%s' "$b" | tr 'A-F' 'a-f')"
  if [[ "$b" =~ ^[0-9a-f]{8}:(.+)$ ]]; then
    local dom="${b%%:*}"
    b="${dom: -4}:${b#*:}"
  fi
  printf '%s' "$b"
}

# Turn a full NVIDIA name into a short label for the HUD.
short_gpu_label() {
  local name="$1"
  name="${name#NVIDIA }"
  name="${name#GeForce }"
  name="${name#Quadro }"
  if [[ "$name" =~ ^(RTX[[:space:]]+[0-9]{4}|GTX[[:space:]]+[0-9]{3,4}|TITAN[[:space:]]+[A-Za-z0-9]+) ]]; then
    name="${BASH_REMATCH[1]}"
  fi
  printf '%s' "$name"
}

# Set GPU_PCI, GPU_LABEL and GPU_FULL from the detected hardware.
detect_gpu() {
  GPU_PCI=""
  GPU_LABEL=""
  GPU_FULL=""

  if have nvidia-smi; then
    local line full bus label
    # First NVIDIA GPU (also fine on systems with multiple cards)
    line="$(nvidia-smi --query-gpu=name,pci.bus_id --format=csv,noheader 2>/dev/null | head -n1 || true)"
    if [ -n "$line" ]; then
      full="$(printf '%s' "$line" | cut -d',' -f1 | sed 's/^ *//; s/ *$//')"
      bus="$(printf '%s' "$line" | cut -d',' -f2 | tr -d '[:space:]')"
      GPU_FULL="$full"
      GPU_PCI="$(normalize_pci_addr "$bus")"
      label="$(short_gpu_label "$full")"
      GPU_LABEL="$label"
    fi
  fi

  # Fallback without nvidia-smi: find the NVIDIA GPU through sysfs
  if [ -z "$GPU_PCI" ]; then
    local dev vendor class
    for dev in /sys/bus/pci/devices/*; do
      [ -r "$dev/vendor" ] || continue
      vendor="$(cat "$dev/vendor" 2>/dev/null || true)"
      [ "$vendor" = "0x10de" ] || continue
      class="$(cat "$dev/class" 2>/dev/null || true)"
      case "$class" in
        0x03*)
          GPU_PCI="$(basename "$dev")"
          break
          ;;
      esac
    done
    if [ -n "$GPU_PCI" ] && [ -z "$GPU_LABEL" ]; then
      local info model
      for info in /proc/driver/nvidia/gpus/*/information; do
        [ -r "$info" ] || continue
        model="$(sed -n 's/^Model:[[:space:]]*//p' "$info" | head -n1)"
        if [ -n "$model" ]; then
          GPU_FULL="$model"
          GPU_LABEL="$(short_gpu_label "$model")"
          break
        fi
      done
      [ -n "$GPU_LABEL" ] || GPU_LABEL="NVIDIA GPU"
    fi
  fi
}
