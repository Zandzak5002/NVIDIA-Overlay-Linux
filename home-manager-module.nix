self:
{ config, lib, pkgs, ... }:

let
  cfg = config.services.nvidia-overlay;
  system = pkgs.stdenv.hostPlatform.system;
  overlayRuntime = if builtins.hasAttr system self.packages then self.packages.${system}.overlay-python else null;

  settingsText = lib.concatStringsSep "\n" (
    lib.mapAttrsToList (name: value: "${name}=\"${toString value}\"") cfg.settings
  ) + "\n";
in
{
  options.services.nvidia-overlay = {
    enable = lib.mkEnableOption "nvidia-overlay settings and runtime";
    settings = lib.mkOption {
      type = lib.types.attrsOf (lib.types.either lib.types.str lib.types.int);
      default = { };
      example = {
        POSITION = "top-right";
        PRESET = "minimal";
        STYLE = "clean";
        DESKTOP_OVERLAY = "0";
        MONITOR = "primary";
        SHOW_LABELS = "0";
        SHOW_SEPARATORS = "1";
        ACCENT = "76B900";
        FONT_SIZE = "20";
      };
      description = "nvidia-overlay settings written to ~/.config/nvidia-overlay/settings.conf.";
    };
  };

  config = lib.mkIf cfg.enable {
    home.packages = [ pkgs.mangohud pkgs.socat ] ++ lib.optionals (overlayRuntime != null) [ overlayRuntime ];
    home.sessionVariables.MANGOHUD = "1";
    xdg.configFile."nvidia-overlay/settings.conf" = lib.mkIf (cfg.settings != { }) {
      text = settingsText;
    };
  };
}
