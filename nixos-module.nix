
{ config, lib, pkgs, ... }:

let
  cfg = config.services.nvidia-overlay;
  powerCfg = cfg.powerControl;

  py = pkgs.python3.withPackages (ps: [ ps.pygobject3 ]);

  typelibs = lib.makeSearchPath "lib/girepository-1.0" (map lib.getLib [
    pkgs.gtk3
    pkgs.gdk-pixbuf
    pkgs.pango
    pkgs.at-spi2-core
    pkgs.harfbuzz
    pkgs.graphene
    pkgs.gobject-introspection
    pkgs.glib
  ]);

  gtkLibs = lib.makeLibraryPath (map lib.getLib [
    pkgs.gtk3
    pkgs.gdk-pixbuf
    pkgs.pango
    pkgs.cairo
    pkgs.at-spi2-core
    pkgs.glib
    pkgs.harfbuzz
    pkgs.graphene
    pkgs.libepoxy
  ]);

  overlay-python = pkgs.writeShellScriptBin "nvidia-overlay-python" ''
    export GI_TYPELIB_PATH="${typelibs}''${GI_TYPELIB_PATH:+:$GI_TYPELIB_PATH}"
    export LD_LIBRARY_PATH="${gtkLibs}''${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
    export XDG_DATA_DIRS="${pkgs.gtk3}/share:${pkgs.gdk-pixbuf}/share:${pkgs.gsettings-desktop-schemas}/share''${XDG_DATA_DIRS:+:$XDG_DATA_DIRS}"
    exec ${py}/bin/python3 "$@"
  '';

  powerDir = "/etc/nvidia-overlay";
  powerConf = "${powerDir}/power.conf";
  powerScriptPath = lib.makeBinPath [
    pkgs.coreutils
    pkgs.gawk
    pkgs.gnugrep
    pkgs.gnused
  ];

  powerHelper = pkgs.writeShellScriptBin "nvidia-overlay-power-helper" ''
    set -eu
    export PATH="${powerScriptPath}:$PATH"
    POWER_DIR="${powerDir}"
    POWER_CONF="${powerConf}"
    NVSMI="/run/current-system/sw/bin/nvidia-smi"

    fail() {
      printf 'nvidia-overlay power helper: %s\n' "$*" >&2
      exit 1
    }

    [ $# -eq 4 ] || fail "usage: nvidia-overlay-power-helper apply PCT TEMP_C PCI"
    [ "$1" = "apply" ] || fail "unknown action: $1"
    PCT="$2"
    TEMP="$3"
    PCI="$4"
    case "$PCT" in '''|*[!0-9]*) fail "invalid power limit percentage" ;; esac
    [ "$PCT" -ge 50 ] && [ "$PCT" -le 100 ] || fail "power limit percentage must be 50-100"
    case "$TEMP" in '''|*[!0-9]*) fail "invalid temperature limit" ;; esac
    [ "$TEMP" -le 100 ] || fail "temperature limit must be 0-100"
    case "$PCI" in '''|*[!0-9a-fA-F:.]*) fail "invalid GPU PCI address" ;; esac
    [ -x "$NVSMI" ] || fail "nvidia-smi not found"

    INFO="$("$NVSMI" -i "$PCI" --query-gpu=power.default_limit,power.min_limit,power.max_limit --format=csv,noheader,nounits 2>/dev/null | head -n1 || true)"
    [ -n "$INFO" ] || fail "GPU $PCI not found"
    IFS=',' read -r DEF MIN MAX <<EOF
    $INFO
    EOF
    TRIM='s/^[[:space:]]*//;s/[[:space:]]*$//'
    DEF="$(printf '%s' "$DEF" | sed "$TRIM")"
    MIN="$(printf '%s' "$MIN" | sed "$TRIM")"
    MAX="$(printf '%s' "$MAX" | sed "$TRIM")"
    case "$DEF$MIN$MAX" in '''|*[!0-9.]*) fail "could not read power limits" ;; esac
    BASE="$(awk -v d="$DEF" -v lo="$MIN" -v hi="$MAX" -v p="$PCT" 'BEGIN { b = int(d * p / 100 + 0.5); l = int(lo + 0.999); h = int(hi); if (b < l) b = l; if (b > h) b = h; printf "%d", b }')"
    ENABLED="1"
    if [ "$PCT" -eq 100 ] && [ "$TEMP" -eq 0 ]; then
      ENABLED="0"
    fi

    mkdir -p "$POWER_DIR"
    chmod 755 "$POWER_DIR"
    TMP="$POWER_CONF.tmp.$$"
    cat > "$TMP" <<EOF
    ENABLED="$ENABLED"
    GPU_PCI="$PCI"
    POWER_LIMIT_PCT="$PCT"
    TEMP_LIMIT_C="$TEMP"
    EOF
    chmod 644 "$TMP"
    mv -f "$TMP" "$POWER_CONF"

    if [ "$ENABLED" = "1" ]; then
      "$NVSMI" -i "$PCI" -pl "$BASE" >/dev/null 2>&1 || fail "could not set power limit to ''${BASE} W"
    else
      DEF_INT="$(awk -v d="$DEF" 'BEGIN { printf "%d", int(d + 0.5) }')"
      "$NVSMI" -i "$PCI" -pl "$DEF_INT" >/dev/null 2>&1 || true
    fi
  '';

  powerDaemon = pkgs.writeShellScript "nvidia-overlay-power-daemon" ''
    set -u
    export PATH="${powerScriptPath}:$PATH"
    POWER_CONF="${powerConf}"
    NVSMI="/run/current-system/sw/bin/nvidia-smi"

    log() {
      printf '%s\n' "$*"
    }

    last_state=""
    last_base=""
    effective=""
    while true; do
      if [ ! -f "$POWER_CONF" ]; then
        sleep 2
        continue
      fi
      ENABLED="$(sed -n 's/^ENABLED="\([^"]*\)"$/\1/p' "$POWER_CONF" | head -n1)"
      PCI="$(sed -n 's/^GPU_PCI="\([^"]*\)"$/\1/p' "$POWER_CONF" | head -n1)"
      PCT="$(sed -n 's/^POWER_LIMIT_PCT="\([^"]*\)"$/\1/p' "$POWER_CONF" | head -n1)"
      TEMP_LIMIT="$(sed -n 's/^TEMP_LIMIT_C="\([^"]*\)"$/\1/p' "$POWER_CONF" | head -n1)"
      case "$PCT" in '''|*[!0-9]*) sleep 2; continue ;; esac
      case "$TEMP_LIMIT" in '''|*[!0-9]*) sleep 2; continue ;; esac
      [ -n "$PCI" ] || { sleep 2; continue; }
      if [ "$ENABLED" != "1" ]; then
        if [ "$last_state" != "disabled" ]; then
          INFO="$("$NVSMI" -i "$PCI" --query-gpu=power.limit,power.default_limit --format=csv,noheader,nounits 2>/dev/null | head -n1 || true)"
          if [ -n "$INFO" ]; then
            IFS=',' read -r CURRENT DEF <<EOF
    $INFO
    EOF
            CURRENT_I="$(awk -v v="$CURRENT" 'BEGIN { printf "%d", int(v + 0.5) }')"
            DEF_I="$(awk -v v="$DEF" 'BEGIN { printf "%d", int(v + 0.5) }')"
            if [ "$CURRENT_I" -ne "$DEF_I" ]; then
              if "$NVSMI" -i "$PCI" -pl "$DEF_I" >/dev/null 2>&1; then
                log "power limit restored: ''${DEF_I}W (disabled)"
              fi
            fi
            last_state="disabled"
            last_base=""
            effective=""
          fi
        fi
        sleep 2
        continue
      fi
      last_state="enabled"
      INFO="$("$NVSMI" -i "$PCI" --query-gpu=temperature.gpu,power.limit,power.default_limit,power.min_limit,power.max_limit --format=csv,noheader,nounits 2>/dev/null | head -n1 || true)"
      if [ -z "$INFO" ]; then
        sleep 2
        continue
      fi
      IFS=',' read -r TEMP CURRENT DEF MIN MAX <<EOF
    $INFO
    EOF
      TEMP_I="$(awk -v v="$TEMP" 'BEGIN { printf "%d", int(v) }')"
      CURRENT_I="$(awk -v v="$CURRENT" 'BEGIN { printf "%d", int(v + 0.5) }')"
      BASE_I="$(awk -v d="$DEF" -v lo="$MIN" -v hi="$MAX" -v p="$PCT" 'BEGIN { b = int(d * p / 100 + 0.5); l = int(lo + 0.999); h = int(hi); if (b < l) b = l; if (b > h) b = h; printf "%d", b }')"
      MIN_I="$(awk -v lo="$MIN" 'BEGIN { printf "%d", int(lo + 0.999) }')"
      STEP_I="$(awk -v d="$DEF" 'BEGIN { s = int(d * 0.05 + 0.5); if (s < 2) s = 2; printf "%d", s }')"
      if [ "$BASE_I" != "$last_base" ] || [ -z "$effective" ]; then
        effective="$BASE_I"
        last_base="$BASE_I"
      fi
      if [ "$TEMP_LIMIT" -gt 0 ]; then
        if [ "$TEMP_I" -ge "$TEMP_LIMIT" ]; then
          NEW=$((effective - STEP_I))
          [ "$NEW" -lt "$MIN_I" ] && NEW="$MIN_I"
          effective="$NEW"
        elif [ "$TEMP_I" -le $((TEMP_LIMIT - 3)) ] && [ "$effective" -lt "$BASE_I" ]; then
          NEW=$((effective + STEP_I))
          [ "$NEW" -gt "$BASE_I" ] && NEW="$BASE_I"
          effective="$NEW"
        fi
      else
        effective="$BASE_I"
      fi
      if [ "$effective" -lt "$MIN_I" ]; then
        effective="$MIN_I"
      fi
      if [ "$effective" -gt "$BASE_I" ]; then
        effective="$BASE_I"
      fi
      if [ "$effective" -ne "$CURRENT_I" ]; then
        if "$NVSMI" -i "$PCI" -pl "$effective" >/dev/null 2>&1; then
          log "power limit: ''${effective}W (temp ''${TEMP_I}C, target ''${TEMP_LIMIT}C, base ''${BASE_I}W)"
        else
          log "failed to set power limit: ''${effective}W"
        fi
      fi
      sleep 2
    done
  '';

  settingsText = lib.concatStringsSep "\n" (
    lib.mapAttrsToList (name: value: "${name}=\"${toString value}\"") cfg.settings
  ) + "\n";
in
{
  options.services.nvidia-overlay = {
    enable = lib.mkEnableOption "nvidia-overlay (MangoHud + optional always-on-top desktop overlay)";
    settings = lib.mkOption {
      type = lib.types.attrsOf (lib.types.either lib.types.str lib.types.int);
      default = { };
      example = {
        POSITION = "top-right";
        PRESET = "nvidia";
        STYLE = "clean";
        DESKTOP_OVERLAY = "0";
        LANGUAGE = "en";
      };
      description = "Default nvidia-overlay settings written to /etc/nvidia-overlay/settings.conf.";
    };
    powerControl = {
      enable = lib.mkEnableOption "GPU power limit and software temperature cap service";
      allowedUsers = lib.mkOption {
        type = lib.types.listOf lib.types.str;
        default = [ ];
        example = [ "alice" ];
        description = "Users allowed to change the GPU power limit and temperature cap without a password through the power helper.";
      };
    };
  };

  config = lib.mkMerge [
    (lib.mkIf cfg.enable {
      environment.systemPackages = [
        pkgs.mangohud
        pkgs.socat
        pkgs.vulkan-tools
        overlay-python
      ];

      environment.sessionVariables.MANGOHUD = "1";

      environment.etc = lib.mkIf (cfg.settings != { }) {
        "nvidia-overlay/settings.conf".text = settingsText;
      };
    })
    (lib.mkIf powerCfg.enable {
      environment.systemPackages = [ powerHelper ];

      security.sudo.extraRules = map (user: {
        users = [ user ];
        commands = [
          {
            command = "${powerHelper}/bin/nvidia-overlay-power-helper";
            options = [ "NOPASSWD" ];
          }
        ];
      }) powerCfg.allowedUsers;

      systemd.services.nvidia-overlay-power = {
        description = "NVIDIA-overlay GPU power limit and temperature cap";
        wantedBy = [ "multi-user.target" ];
        after = [ "systemd-modules-load.service" ];
        serviceConfig = {
          Type = "simple";
          ExecStart = "${powerDaemon}";
          Restart = "always";
          RestartSec = 3;
        };
      };
    })
  ];
}
