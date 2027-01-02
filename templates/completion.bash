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
  opts="--reconfigure --config -c --installer-gui --gui-installer --gui --monitor --mini --apply --status --doctor --test --power-setup --power-remove --power-status --steam --steam-apply --steam-revert --version --toggle --reset --profile --save-profile --delete-profile --list-profiles --export --import --json --lang --position --preset --metrics --separators --style --screen --show-labels --desktop-overlay --accent --background-color --background-alpha --text-color --round-corners --outline --power-limit --temp-limit --font-size --offset-x --offset-y --gpu-label --pci-dev --no-shortcut --no-minecraft --no-env --no-desktop --no-steam-revert --no-packages --uninstall --remove --purge --yes -y --help -h"
  case "$prev" in
    --position)
      _nvidia_overlay_complete_words "top-left top-right bottom-left bottom-right top-center bottom-center" "$cur"
      return 0
      ;;
    --preset)
      _nvidia_overlay_complete_words "nvidia minimal full fps custom" "$cur"
      return 0
      ;;
    --style)
      _nvidia_overlay_complete_words "clean nvidia" "$cur"
      return 0
      ;;
    --screen)
      _nvidia_overlay_complete_words "primary 0 1 2 3" "$cur"
      return 0
      ;;
    --show-labels|--desktop-overlay)
      _nvidia_overlay_complete_words "1 0 yes no on off" "$cur"
      return 0
      ;;
    --background-alpha)
      _nvidia_overlay_complete_words "auto 0 25 50 55 75 100" "$cur"
      return 0
      ;;
    --power-limit)
      _nvidia_overlay_complete_words "100 95 90 85 80 75 70 65 60 55 50" "$cur"
      return 0
      ;;
    --temp-limit)
      _nvidia_overlay_complete_words "0 65 70 75 80 85 90" "$cur"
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
