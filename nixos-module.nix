# NixOS module for nvidia-overlay.
#
# Usage in /etc/nixos/configuration.nix:
#
#   imports = [ /path/to/nvidia-overlay/nixos-module.nix ];
#   services.nvidia-overlay.enable = true;
#
# Or via the flake:
#   imports = [ inputs.nvidia-overlay.nixosModules.default ];
#   services.nvidia-overlay.enable = true;
#
# This installs system-wide: mangohud, socat, yad, vulkan-tools and the
# GTK overlay runtime (nvidia-overlay-python), and sets MANGOHUD=1 in the
# session. Afterwards just run `./install.sh` as a normal user (it will skip
# the nix-profile part automatically).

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
in
{
  options.services.nvidia-overlay = {
    enable = lib.mkEnableOption "nvidia-overlay (MangoHud + optional always-on-top desktop overlay)";
  };

  config = lib.mkIf cfg.enable {
    environment.systemPackages = [
      pkgs.mangohud
      pkgs.socat
      pkgs.yad
      pkgs.vulkan-tools
      overlay-python
    ];

    # Automatically enable the overlay for all Vulkan apps
    environment.sessionVariables.MANGOHUD = "1";
  };
}
