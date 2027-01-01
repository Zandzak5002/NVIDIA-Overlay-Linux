
{ config, lib, pkgs, ... }:

let
  cfg = config.services.nvidia-overlay;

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
  };

  config = lib.mkIf cfg.enable {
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
  };
}
