{
  description = "nvidia-overlay: NVIDIA-style performance overlay for NixOS (MangoHud + optional desktop overlay)";

  inputs.nixpkgs.url = "github:NixOS/nixpkgs/02a9f7a576edafdffba565cbfd9fabf5996e88f6";

  outputs = { self, nixpkgs }:
    let
      systems = [ "x86_64-linux" "aarch64-linux" ];
      forAllSystems = nixpkgs.lib.genAttrs systems;

      perSystem = system:
        let
          pkgs = nixpkgs.legacyPackages.${system};
          lib = pkgs.lib;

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

          mangohud-patched = pkgs.mangohud.overrideAttrs (old: {
            name = "mangohud-0.8.4-patched";
            patches = old.patches ++ [ ./templates/mangohud-horizontal-right.patch ];
          });

          projectSrc = lib.cleanSource ./.;
          nvidia-overlay = pkgs.runCommand "nvidia-overlay" {
            nativeBuildInputs = [ pkgs.makeWrapper ];
            meta.description = "nvidia-overlay installer (MangoHud + optional desktop overlay)";
            meta.mainProgram = "nvidia-overlay";
          } ''
            mkdir -p "$out/share/nvidia-overlay" "$out/bin"
            cp -r ${projectSrc}/. "$out/share/nvidia-overlay/"
            chmod -R u+w "$out/share/nvidia-overlay"
            chmod 755 "$out/share/nvidia-overlay/install.sh" \
                      "$out/share/nvidia-overlay/templates/settings-gui.sh" \
                      "$out/share/nvidia-overlay/templates/settings-gui.py"
            makeWrapper "$out/share/nvidia-overlay/install.sh" "$out/bin/nvidia-overlay"
          '';

          overlayApp = {
            type = "app";
            program = "${nvidia-overlay}/bin/nvidia-overlay";
          };
        in {
          packages = {
            nvidia-overlay = nvidia-overlay;
            overlay-python = overlay-python;
            mangohud-patched = mangohud-patched;
            default = nvidia-overlay;
          };
          apps = {
            nvidia-overlay = overlayApp;
            default = overlayApp;
          };
          formatter = pkgs.nixfmt;
        };
    in {
      packages = forAllSystems (system: (perSystem system).packages);
      apps = forAllSystems (system: (perSystem system).apps);
      formatter = forAllSystems (system: (perSystem system).formatter);

      nixosModules.default = import ./nixos-module.nix;
      nixosModules.nvidia-overlay = self.nixosModules.default;

      homeManagerModules.default = import ./home-manager-module.nix self;
      homeManagerModules.nvidia-overlay = self.homeManagerModules.default;
    };
}
