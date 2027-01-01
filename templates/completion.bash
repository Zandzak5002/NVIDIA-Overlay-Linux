_nvidia_overlay_complete_words() {
  local words="$1" current="$2" out
  out="$(compgen -W "$words" -- "$current")"
  COMPREPLY=()
  if [ -n "$out" ]; then
    mapfile -t COMPREPLY <<< "$out"
  fi
}

_nvidia_overlay_complete() {
  local cur prev opts profiles
  COMPREPLY=()
  cur="${COMP_WORDS[COMP_CWORD]}"
  prev="${COMP_WORDS[COMP_CWORD-1]}"
  opts="--reconfigure --config -c --gui --monitor --mini --apply --status --doctor --steam --steam-apply --steam-revert --version --toggle --reset --profile --save-profile --delete-profile --list-profiles --export --import --json --lang --position --preset --metrics --separators --gpu-label --pci-dev --no-shortcut --no-minecraft --no-env --no-desktop --no-packages --uninstall --remove --purge --yes -y --help -h"
  case "$prev" in
    --position)
      _nvidia_overlay_complete_words "top-left top-right bottom-left bottom-right top-center bottom-center" "$cur"
      return 0
      ;;
    --preset)
      _nvidia_overlay_complete_words "nvidia minimal full fps custom" "$cur"
      return 0
      ;;
    --lang)
      _nvidia_overlay_complete_words "en nl" "$cur"
      return 0
      ;;
    --separators)
      _nvidia_overlay_complete_words "1 0 yes no on off" "$cur"
      return 0
      ;;
    --metrics)
      _nvidia_overlay_complete_words "fps fps_1pct fps_avg fps_01 frametime frametime_graph gpu_usage gpu_temp gpu_clock gpu_mem_clock gpu_power gpu_power_limit gpu_fan vram cpu_usage cpu_temp cpu_clock ram" "$cur"
      return 0
      ;;
    --profile|--delete-profile)
      profiles="$(nvidia-overlay --list-profiles 2>/dev/null | tr '\n' ' ')"
      _nvidia_overlay_complete_words "$profiles" "$cur"
      return 0
      ;;
    --export|--import)
      mapfile -t COMPREPLY < <(compgen -f -- "$cur")
      return 0
      ;;
  esac
  if [[ "$cur" == -* ]]; then
    _nvidia_overlay_complete_words "$opts" "$cur"
  else
    mapfile -t COMPREPLY < <(compgen -f -- "$cur")
  fi
}
complete -F _nvidia_overlay_complete nvidia-overlay
