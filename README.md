# nvidia-overlay

<p align="center">
  <img src="templates/nvidia-overlay.png" alt="NVIDIA-overlay icon" width="128" height="128">
</p>

NVIDIA App-style performance overlay for **NixOS**, built on
[MangoHud](https://github.com/flightlessmango/MangoHud). Works on **KDE Plasma
and GNOME** (Wayland and X11) and on any **NVIDIA GPU** (RTX 3050, RTX 4060, ...
are detected automatically).

## Features

- Two styles (selectable in the GUI or via `settings.conf`):
  - **clean** (default): small, transparent, white text with bold values -
    like the NVIDIA App statistics bar;
  - **nvidia**: colored labels on a dark bar (NVIDIA green).
- The default is the **in-game MangoHud overlay** (lightweight, with real FPS):
  `RTX 4060  38%  56°C  51% FAN  1470MHz  24.0W | CPU  26%  47°C  4100MHz | ...`
- Optional (off by default): an **always-on-top overlay across the whole
  desktop / all apps** (clean or nvidia style). Note that this is a
  transparent window that redraws every second and polls `nvidia-smi`, which
  adds KWin compositing work and can block direct scan-out. Enable it in the
  GUI or with `DESKTOP_OVERLAY="1"` if you want it anyway.
- **Alt+R** toggles the overlay on/off (in-game and, if enabled, also the
  desktop overlay); **Alt+F11** cycles the position.
- Choose **where** the HUD is placed (6 positions), **what** it shows
  (presets or per-statistic checkboxes), its **offset from the edge** and on
  which **monitor**.
- Only the NVIDIA GPU is shown (the Intel/AMD iGPU is filtered out).
- Automatic **Modrinth App / Minecraft** integration (including the sandboxed
  launch environment Modrinth uses).
- Installs in your own nix profile: **no sudo** and no changes to
  `configuration.nix` required.

## Quick start without cloning (flake)

The repository is a flake exposing the full installer as `nvidia-overlay`:

```bash
nix shell github:Zandzak5002/NVIDIA-Overlay-Linux#nvidia-overlay
nvidia-overlay
```

Or run it directly in one command:

```bash
nix run github:Zandzak5002/NVIDIA-Overlay-Linux#nvidia-overlay -- --yes
```

A local git checkout also works:

```bash
nix shell 'git+file:///path/to/nvidia-overlay#nvidia-overlay' -c nvidia-overlay
```

`nvidia-overlay` is the complete installer (supports `--help`, `--status`,
`--apply`, `--reconfigure`, `--uninstall`). It writes to `~/.config` and
`~/.local/share`, so the setup persists after leaving the `nix shell`. Remove
it later with `nvidia-overlay --uninstall` (or
`~/.local/share/nvidia-overlay/app/install.sh --uninstall`).

If flakes are not enabled yet, add
`--extra-experimental-features 'nix-command flakes'` to the `nix` command.

## Install from a checkout or archive

```bash
tar xzf nvidia-overlay.tar.gz
cd nvidia-overlay
./install.sh
```

Or clone the git repository and run `./install.sh` from the checkout.

Run it as a **normal user** (not with sudo). The installer asks:

- **Where should the HUD be placed?** (top-left, top-right, bottom-left,
  bottom-right, top-center, bottom-center)
- **Which statistics?** NVIDIA App style, minimal, full or custom.

The installer then:

- installs missing packages in your nix profile (`mangohud`, `socat`, `yad`,
  and optionally `vulkan-tools` and `sqlite-interactive`; internet is needed
  the first time). The GTK overlay runtime (`nvidia-overlay-python`) is only
  installed when you enable the optional desktop overlay;
- detects your NVIDIA GPU (`nvidia-smi`, with sysfs fallback) and sets the
  PCI address + HUD label (e.g. `RTX 4060`);
- generates `~/.config/MangoHud/MangoHud.conf` (clean style);
- enables `MANGOHUD=1` for all Vulkan apps
  (`~/.config/environment.d/50-nvidia-overlay.conf` + `~/.profile`);
- keeps the **desktop overlay off** by default (no autostart, no polling
  window); it is only started and autostarted when `DESKTOP_OVERLAY="1"`;
- configures the **Alt+R** shortcut:
  - **KDE Plasma**: via KGlobalAccel;
  - **GNOME**: as a custom shortcut via `gsettings`;
- configures Modrinth App (if present) so Minecraft launches through the
  correct wrapper.

**Log out and back in once** (or reboot) so `MANGOHUD=1` is active for your
whole session. In the current session it already applies to newly started
apps.

## System-wide via `configuration.nix` (optional)

Instead of installing packages in your nix profile, you can use the NixOS
module declaratively. Copy `nixos-module.nix` into `/etc/nixos/` and add this
to `/etc/nixos/configuration.nix`:

```nix
{
  imports = [
    ./hardware-configuration.nix
    ./nixos-module.nix
  ];

  services.nvidia-overlay.enable = true;
}
```

Then run `sudo nixos-rebuild switch` and run `./install.sh` as a normal user.
The installer sees that `mangohud`, `socat`, `yad` and `nvidia-overlay-python`
are already available and skips the nix-profile part. The module also sets
`MANGOHUD=1` in the session.

With flakes you can use it as a flake input instead:

```nix
{
  inputs.nvidia-overlay.url = "github:Zandzak5002/NVIDIA-Overlay-Linux";

  imports = [ inputs.nvidia-overlay.nixosModules.default ];
  services.nvidia-overlay.enable = true;
}
```

The standalone runtime can be tried with
`nix shell github:Zandzak5002/NVIDIA-Overlay-Linux#overlay-python`. Flake
outputs: `packages.<sys>.nvidia-overlay` (installer),
`packages.<sys>.overlay-python` (GTK runtime),
`apps.<sys>.nvidia-overlay`, `nixosModules.default` and
`nixosModules.nvidia-overlay`.

## Testing

```bash
vkcube
```

A spinning cube appears with the overlay on top. Press **Alt+R** to
hide/show it and **Alt+F11** to cycle the position.

The desktop itself has no overlay by default (only the in-game MangoHud
overlay). If you enable **"Overlay over whole desktop / all apps"** in the
GUI, the always-on-top overlay appears across all windows and the in-game
overlay takes over when a game with MangoHud is running.

For Minecraft (via Modrinth App): close Modrinth App completely, reopen it
and start Minecraft.

## Customizing (GUI)

The easiest way is the application menu entry **"NVIDIA-overlay settings"**.
It opens one window where you can change:

- **Position** of the HUD (top-left, top-right, bottom-left, bottom-right,
  top-center, bottom-center);
- **Style**: *Clean (small, transparent, white)* or *NVIDIA App (colored)*;
- **Overlay over whole desktop / all apps (optional; always on top)** - off by
  default (extra KWin compositing/scan-out cost); tick to enable (this also
  installs the required GTK runtime automatically);
- **Show labels** in the desktop overlay (off = values only, e.g.
  `N/A  N/A  42%  45°C  1177MHz  17.2W  51%  |  1.8GiB  |  23%  47°C  4100MHz  |  7.4GiB`,
  with a `|` between the FPS / GPU / VRAM / CPU / RAM groups);
- **Which statistics** to show (checkboxes: FPS, 1% low, frametime,
  GPU usage/temp/clock/power/fan, VRAM, CPU, RAM, ...);
- **GPU name** in the HUD (automatic, e.g. `RTX 4060`);
- **Accent color** (only used with the *nvidia* style) and **font size**;
- **Horizontal distance** and **height / vertical distance** in pixels from
  the chosen edge (e.g. with *top-left*, height 12 means 12 px below the top
  edge; a higher value moves it further down). This moves both the desktop
  overlay and the in-game HUD.

After pressing **Save**, the settings are applied immediately and the window
**stays open**: the form is reopened with your new values (the title shows
"saved") so you can adjust several things without reopening the app. Close it
with **Cancel** or the window close button. **Defaults** resets everything to
the clean style. The GUI uses `yad` (GTK) and looks the same on KDE and GNOME.

From a terminal:

```bash
~/.local/share/nvidia-overlay/settings-gui.sh
~/.local/share/nvidia-overlay/configure.sh
```

The first opens the graphical settings, the second the text wizard.

All settings are also stored in `~/.config/nvidia-overlay/settings.conf`:

```bash
POSITION="top-left"
PRESET="nvidia"
METRICS="fps fps_1pct gpu_usage gpu_temp gpu_clock gpu_mem_clock gpu_power gpu_fan vram cpu_usage cpu_temp cpu_clock ram"
GPU_PCI="0000:01:00.0"
GPU_LABEL="RTX 4060"
STYLE="clean"
DESKTOP_OVERLAY="0"
MONITOR="primary"
SHOW_LABELS="1"
ACCENT="76B900"
FONT_SIZE="20"
OFFSET_X="12"
OFFSET_Y="12"
```

- `POSITION`: `top-left`, `top-right`, `bottom-left`, `bottom-right`,
  `top-center` or `bottom-center`.
- `METRICS`: any combination of `fps`, `fps_1pct`, `frametime`,
  `frametime_graph`, `gpu_usage`, `gpu_temp`, `gpu_clock`, `gpu_mem_clock`,
  `gpu_power`, `gpu_fan`, `vram`, `cpu_usage`, `cpu_temp`, `cpu_clock`, `ram`.
- `GPU_PCI` / `GPU_LABEL`: auto-detected; override manually if needed.
- `STYLE`: `clean` (small, transparent, white) or `nvidia` (colored on a dark
  bar).
- `DESKTOP_OVERLAY`: `1` for the optional always-on-top overlay across the
  whole desktop; `0` (default) keeps only the in-game overlay.
- `MONITOR`: `primary` or a screen number (`0`, `1`, ...).
- `SHOW_LABELS`: `1` shows labels; `0` shows values only, separated by `|`
  between the FPS / GPU / VRAM / CPU / RAM groups.
- `ACCENT`: NVIDIA green, only used with `STYLE="nvidia"`.
- `FONT_SIZE`, `OFFSET_X`, `OFFSET_Y`: font size and distance from the chosen
  edge in pixels.

Apply changes without questions:

```bash
./install.sh --apply
```

Or run the wizard again:

```bash
./install.sh --reconfigure
```

CLI examples:

```bash
./install.sh --yes --position top-right --preset minimal
./install.sh --yes --position bottom-left --metrics "fps,fps_1pct,gpu_usage,gpu_temp,gpu_clock,gpu_power,gpu_fan,vram,cpu_usage,cpu_temp,ram"
```

`./install.sh --help` lists all options.

## Desktop, games and OpenGL

- **In-game overlay (default)**: MangoHud renders inside the game/app itself
  (Vulkan layer or OpenGL preload) and shows real FPS.
- **Desktop overlay (optional, off by default)**: `desktop-overlay.py`
  is a transparent, click-through XWayland window that stays above all
  windows and shows the same statistics (FPS shows `N/A` outside a game). It
  hides automatically while a MangoHud app runs and takes over when no game is
  active. Enable it in the GUI or with `DESKTOP_OVERLAY="1"`.
- **Alt+R** toggles the in-game MangoHud overlays (and the desktop overlay if
  enabled) via the KDE/GNOME shortcut and `toggle.sh`.
- **Vulkan games**: receive the in-game overlay automatically (via
  `MANGOHUD=1`).
- **Minecraft via Modrinth App**: configured automatically by the installer.
- **Other OpenGL games** (Steam, emulators, standalone games):
  - Steam: add `mangohud %command%` to the game's launch options;
  - or start the game with `mangohud <program>`.

## Status and uninstall

```bash
./install.sh --status
./install.sh --uninstall
```

`--status` shows GPU, settings, overlay sockets and shortcut; `--uninstall`
removes the overlay integration after asking for confirmation.

Uninstalling keeps the packages in your nix profile; the installer prints how
to remove those as well if desired.

## Sharing

This directory is self-contained. Share it as an archive:

```bash
tar czf nvidia-overlay.tar.gz -C /path/to/parent nvidia-overlay
```

The recipient extracts it and runs `./install.sh`, or uses the flake directly
as shown in "Quick start without cloning".

## Directory layout (modular)

```
nvidia-overlay/
├── install.sh
├── nixos-module.nix
├── flake.nix, flake.lock
├── lib/
│   ├── common.sh
│   ├── gpu.sh
│   ├── config.sh
│   ├── packages.sh
│   ├── env.sh
│   ├── shortcut.sh
│   ├── desktop.sh
│   └── minecraft.sh
├── templates/
│   ├── MangoHud.conf.in
│   ├── toggle.sh.in
│   ├── desktop-overlay.py
│   ├── start-desktop-overlay.sh.in
│   ├── autostart.desktop.in
│   ├── minecraft-wrapper.sh.in
│   ├── configure.sh.in
│   ├── settings-gui.sh
│   ├── settings.desktop.in
│   ├── nvidia-overlay.svg
│   ├── nvidia-overlay.png
│   └── kglobalaccel.desktop.in
└── README.md
```

## How it works (short)

- MangoHud renders the in-game overlay in the game/app itself (Vulkan layer
  or OpenGL preload) and is the default (lightweight, with real FPS).
- Optional (off by default): the **desktop overlay**
  (`desktop-overlay.py`), a transparent click-through XWayland window that
  stays above all windows and shows the same statistics (FPS shows `N/A`
  outside a game). It is only installed/started when `DESKTOP_OVERLAY="1"`.
- `control=mangohud-%p` in the MangoHud config opens an abstract Unix socket
  per game. `toggle.sh` sends `:hud;` to it and sends `SIGUSR1` to the desktop
  overlay, so everything toggles at once. This also works in native Wayland
  games, where MangoHud's own key listener is not reliable.
- The KDE/GNOME Alt+R shortcut calls `toggle.sh`.
- The style (`clean` or `nvidia`) controls both the MangoHud config (colors,
  transparency, font size) and the desktop overlay appearance.
- The installer detects the NVIDIA GPU and sets `pci_dev` + `gpu_text`, so
  only the NVIDIA card and the correct name (e.g. `RTX 4060`) are shown.

## Troubleshooting

- **Desktop overlay not visible**: this is the default (it is off to avoid
  extra compositing/scan-out work). To enable it, tick **"Overlay over whole
  desktop / all apps"** in the GUI (or set `DESKTOP_OVERLAY="1"` in
  `settings.conf`) and run `./install.sh --apply`. If it is enabled and still
  not visible: check `./install.sh --status`; it hides while a MangoHud app
  (e.g. a Vulkan game or `vkcube`) is running, and **Alt+R** also hides it.
- **No overlay after logging in**: log out and back in, or check with
  `./install.sh --status` whether `MANGOHUD=1` is in your session.
- **Monitor**: the desktop overlay defaults to the primary monitor; set
  `MONITOR="0"` or `MONITOR="1"` in `settings.conf` for another monitor and
  run `./install.sh --apply`.
- **Alt+R does nothing**: check that `vkcube` runs with the overlay and press
  Alt+R. If the shortcut does not work in GNOME: Settings -> Keyboard ->
  Shortcuts -> Custom -> `NVIDIA-overlay on/off` (command
  `~/.local/share/nvidia-overlay/toggle.sh`, key `Alt+R`). In KDE: System
  Settings -> Shortcuts -> Custom Shortcuts.
- **Minecraft still shows the default MangoHud overlay**: Modrinth App must be
  fully closed and reopened. Check Modrinth App -> Settings -> Launch hooks ->
  Wrapper: it must be `~/.local/share/nvidia-overlay/minecraft-wrapper.sh`.
- **Wrong/no GPU name**: set `GPU_LABEL` and `GPU_PCI` manually via
  `--gpu-label` / `--pci-dev` or in `settings.conf`, then run `--apply`.
  Find the PCI address with
  `nvidia-smi --query-gpu=name,pci.bus_id --format=csv`.

## License

MIT - see [LICENSE](LICENSE).
