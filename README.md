# nvidia-overlay

<p align="center">
  <img src="templates/nvidia-overlay.png" alt="NVIDIA-overlay icon" width="128" height="128">
</p>

<p align="center">
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-76B900" alt="License: MIT"></a>
  <img src="https://img.shields.io/badge/NixOS-26.11-5277C3" alt="NixOS 26.11">
  <img src="https://img.shields.io/badge/flake-enabled-76B900" alt="Flake enabled">
  <img src="https://img.shields.io/badge/GUI-GTK3-informational" alt="GUI: GTK3">
</p>

NVIDIA App-style performance overlay for **NixOS**, built on
[MangoHud](https://github.com/flightlessmango/MangoHud). Works on **KDE Plasma
and GNOME** (Wayland and X11) and on any **NVIDIA GPU** (RTX 3050, RTX 4060, ...
are detected automatically).

## Screenshots

![Settings window](docs/settings-gui.png)

![GPU monitor](docs/gpu-monitor.png)

![HUD preview](docs/hud-preview.png)

The settings window is a single GTK3 window with a live preview and a GPU
monitor tab, while the HUD can be shown in the in-game MangoHud overlay or in
the optional always-on-top desktop overlay.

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
- Choose **where** the HUD is placed (6 positions), on which **monitor**,
  **what** it shows (presets NVIDIA App / Minimal / Full / FPS only / Custom,
  or per-statistic checkboxes), its **offset from the edge**, **labels**,
  **separators** (`|`), **accent color** with a color picker and **font size**.
- **English and Dutch** interface in the settings window and installer
  (`--lang en|nl`).
- **GPU Monitor** (task-manager style, in the settings app or `nvidia-overlay
  --monitor`): live cards and rolling graphs for GPU usage, VRAM usage,
  temperature, power, **fan speed (percentage and RPM)**, GPU clock, CPU and
  RAM, plus a GPU process list (PID, type, process, GPU % and MEM %). Includes Pause/Resume,
  Reset graphs and Copy stats buttons. Also available as the app menu entry
  **"NVIDIA-overlay monitor"**.
- Only the NVIDIA GPU is shown (the Intel/AMD iGPU is filtered out).
- Automatic **Modrinth App / Minecraft** integration (including the sandboxed
  launch environment Modrinth uses).
- **Steam help**: `nvidia-overlay --steam` shows step-by-step launch options
  instructions and detected games.
- Installs a `nvidia-overlay` command in `~/.local/bin`, with `--status`,
  `--apply`, `--doctor`, `--reconfigure`, `--steam` and `--uninstall`.
- Custom application icon shown in the app menu, titlebar and taskbar.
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
`--doctor`, `--apply`, `--reconfigure`, `--steam` and `--uninstall`). It
writes to `~/.config` and `~/.local/share`, so the setup persists after
leaving the `nix shell`. After installation you can use the installed command
`~/.local/bin/nvidia-overlay` (or `nvidia-overlay` after logging out and back
in) or remove it later with `nvidia-overlay --uninstall`.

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

- **Language / Taal** (English or Nederlands);
- **Where should the HUD be placed?** (top-left, top-right, bottom-left,
  bottom-right, top-center, bottom-center);
- **Which statistics?** NVIDIA App style, minimal, full, FPS only or custom.

The installer then:

- installs missing packages in your nix profile (`mangohud`, `socat`,
  `nvidia-overlay-python` for the GTK settings app, and optionally
  `vulkan-tools` and `sqlite-interactive`; internet is needed the first
  time);
- detects your NVIDIA GPU (`nvidia-smi`, with sysfs fallback) and sets the
  PCI address + HUD label (e.g. `RTX 4060`);
- generates `~/.config/MangoHud/MangoHud.conf` (clean style);
- enables `MANGOHUD=1` for all Vulkan apps
  (`~/.config/environment.d/50-nvidia-overlay.conf` + `~/.profile`), and
  adds `~/.local/bin` to `PATH` there;
- keeps the **desktop overlay off** by default (no autostart, no polling
  window); it is only started and autostarted when `DESKTOP_OVERLAY="1"`;
- configures the **Alt+R** shortcut:
  - **KDE Plasma**: via KGlobalAccel;
  - **GNOME**: as a custom shortcut via `gsettings`;
- configures Modrinth App (if present) so Minecraft launches through the
  correct wrapper;
- installs the settings app, icons and the `~/.local/bin/nvidia-overlay`
  command.

**Log out and back in once** (or reboot) so `MANGOHUD=1` and the updated
`PATH` are active for your whole session. In the current session they
already apply to newly started apps.

If Steam games are detected, the interactive installer offers to show the
step-by-step Steam launch options help.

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
The installer sees that `mangohud`, `socat` and `nvidia-overlay-python` are
already available and skips the nix-profile part. The module also sets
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
`apps.<sys>.nvidia-overlay`, `formatter.<sys>`, `nixosModules.default` and
`nixosModules.nvidia-overlay`. Supported systems: `x86_64-linux` and
`aarch64-linux`.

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

### Steam

Steam games need the MangoHud wrapper in their launch options. Use:

```bash
nvidia-overlay --steam
```

for a step-by-step guide with detected games. In short:

1. Open Steam and go to **Library**.
2. Right-click a game and choose **Properties**.
3. Open the **General** tab and set **Launch Options**.
4. Enter `mangohud %command%`.
5. Close the window; the overlay appears the next time you launch the game.

## Customizing (GUI)

The easiest way is the application menu entry **"NVIDIA-overlay settings"**
(or `~/.local/share/nvidia-overlay/settings-gui.sh`). It opens one GTK3
window with a live HUD preview and four tabs:

- **Display**:
  - **Position** of the HUD (top-left, top-right, bottom-left, bottom-right,
    top-center, bottom-center);
  - **Monitor** (primary monitor or a specific monitor);
  - **Style**: *Clean (small, transparent, white)* or *NVIDIA App (colored)*;
  - **Preset**: NVIDIA App, Minimal, Full, FPS only or Custom;
  - **Language**: English or Nederlands;
  - **Overlay over whole desktop / all apps (optional; always on top)** - off
    by default (extra KWin compositing/scan-out cost); tick to enable (this
    also starts the optional desktop overlay);
  - **Show labels** in the overlay (off = values only);
  - **Show separators** (`|`) between the FPS / GPU / VRAM / CPU / RAM groups
    when labels are off.
- **Statistics**: per-statistic checkboxes: FPS, 1% low, frametime, frametime
  graph, GPU usage/temp/clock/VRAM clock/power/fan, VRAM, CPU
  usage/temp/clock and RAM. Selecting a checkbox switches the preset to
  Custom.
- **Appearance**:
  - **Accent color** with a color picker (only used with the *nvidia* style);
  - **Font size**;
  - **Horizontal distance** and **height / vertical distance** in pixels from
    the chosen edge (a higher height moves the HUD further down for top
    positions or further up for bottom positions; this moves both the desktop
    overlay and the in-game HUD);
  - **GPU name in HUD** (automatic, e.g. `RTX 4060`).
- **GPU Monitor**:
  - live summary cards for GPU usage, VRAM, temperature, power, fan speed
    (percentage and RPM), GPU clock, CPU and RAM;
  - rolling graphs for GPU usage, VRAM usage, temperature, power, fan speed
    (with percentage and RPM in the header), GPU clock, CPU usage and RAM
    usage;
  - GPU process list with PID, type, process name, GPU % and MEM % (like a
    task manager for the GPU);
  - **Pause** / **Resume**, **Reset graphs** and **Copy stats** buttons.
  - Can also be opened directly with `nvidia-overlay --monitor` or the app
    menu entry **"NVIDIA-overlay monitor"**.

The live preview below the tabs updates immediately while you change
position, style, metrics, labels, color, font size and offsets. It is hidden
while the GPU Monitor tab is active so the graphs get the full window height.

After pressing **Save**, the settings are applied immediately and the window
**stays open**: the status bar shows "Saved and applied." so you can adjust
several things without reopening the app. **Defaults** resets the form to the
clean style defaults (including the NVIDIA App preset) without applying until
you press Save. **Open config folder** opens `~/.config/nvidia-overlay/`.
Close the window with **Close** or the window close button.

From a terminal:

```bash
~/.local/share/nvidia-overlay/settings-gui.sh
nvidia-overlay --gui
nvidia-overlay --monitor
nvidia-overlay --reconfigure
~/.local/share/nvidia-overlay/configure.sh
```

The first two open the graphical settings, `--monitor` opens it directly on
the GPU Monitor tab, and the last two open the text wizard.

All settings are also stored in `~/.config/nvidia-overlay/settings.conf`:

```bash
SETTINGS_VERSION="2"
LANGUAGE="en"
POSITION="top-left"
PRESET="nvidia"
METRICS="fps fps_1pct gpu_usage gpu_temp gpu_clock gpu_mem_clock gpu_power gpu_fan vram cpu_usage cpu_temp cpu_clock ram"
GPU_PCI="0000:01:00.0"
GPU_LABEL="RTX 4060"
STYLE="clean"
DESKTOP_OVERLAY="0"
MONITOR="primary"
SHOW_LABELS="1"
SHOW_SEPARATORS="1"
ACCENT="76B900"
FONT_SIZE="20"
OFFSET_X="12"
OFFSET_Y="12"
```

- `LANGUAGE`: `en` or `nl`.
- `POSITION`: `top-left`, `top-right`, `bottom-left`, `bottom-right`,
  `top-center` or `bottom-center`.
- `PRESET`: `nvidia`, `minimal`, `full`, `fps` or `custom`.
- `METRICS`: any combination of `fps`, `fps_1pct`, `frametime`,
  `frametime_graph`, `gpu_usage`, `gpu_temp`, `gpu_clock`, `gpu_mem_clock`,
  `gpu_power`, `gpu_fan`, `vram`, `cpu_usage`, `cpu_temp`, `cpu_clock`, `ram`.
- `GPU_PCI` / `GPU_LABEL`: auto-detected; override manually if needed.
- `STYLE`: `clean` (small, transparent, white) or `nvidia` (colored on a dark
  bar).
- `DESKTOP_OVERLAY`: `1` for the optional always-on-top overlay across the
  whole desktop; `0` (default) keeps only the in-game overlay.
- `MONITOR`: `primary` or a screen number (`0`, `1`, ...).
- `SHOW_LABELS`: `1` shows labels; `0` shows values only.
- `SHOW_SEPARATORS`: `1` shows `|` between value groups when labels are off;
  `0` hides them.
- `ACCENT`: hex color, only used with `STYLE="nvidia"`.
- `FONT_SIZE`, `OFFSET_X`, `OFFSET_Y`: font size and distance from the chosen
  edge in pixels.

Apply changes without questions:

```bash
nvidia-overlay --apply
```

Or run the wizard again:

```bash
nvidia-overlay --reconfigure
```

CLI examples:

```bash
nvidia-overlay --yes --position top-right --preset minimal
nvidia-overlay --yes --preset fps --separators 0
nvidia-overlay --gui
nvidia-overlay --monitor
nvidia-overlay --yes --lang nl --position bottom-left --metrics "fps,fps_1pct,gpu_usage,gpu_temp,gpu_clock,gpu_power,gpu_fan,vram,cpu_usage,cpu_temp,ram"
```

`nvidia-overlay --help` lists all options.

## Desktop, games and OpenGL

- **In-game overlay (default)**: MangoHud renders inside the game/app itself
  (Vulkan layer or OpenGL preload) and shows real FPS.
- **Desktop overlay (optional, off by default)**: `desktop-overlay.py`
  is a transparent, click-through XWayland window that stays above all
  windows and shows the same statistics (FPS shows `N/A` outside a game).
  On NVIDIA, the desktop overlay shows GPU fan speed as percentage and RPM
  when RPM is available; the in-game MangoHud overlay itself reports fan
  speed as a percentage only. It
  hides automatically while a MangoHud app runs and takes over when no game is
  active. Enable it in the GUI or with `DESKTOP_OVERLAY="1"`.
- **Alt+R** toggles the in-game MangoHud overlays (and the desktop overlay if
  enabled) via the KDE/GNOME shortcut and `toggle.sh`.
- **Vulkan games**: receive the in-game overlay automatically (via
  `MANGOHUD=1`).
- **Minecraft via Modrinth App**: configured automatically by the installer.
- **Steam**: add `mangohud %command%` to the game's launch options (see
  `nvidia-overlay --steam`).
- **Other OpenGL games** (emulators, standalone games): start the game with
  `mangohud <program>`.

## Status, doctor and uninstall

```bash
nvidia-overlay --status
nvidia-overlay --doctor
nvidia-overlay --uninstall
nvidia-overlay --uninstall --purge
```

`--status` shows GPU, settings, overlay sockets and shortcut. `--doctor` runs
a full diagnostic (GPU detection, commands, MangoHud config vs settings,
environment variables, settings app, icons, command, desktop overlay state,
shortcut, running overlays and writable config folder) and exits non-zero if
errors are found.

`--uninstall` removes the overlay integration after asking for confirmation.
It keeps the packages in your nix profile; `--uninstall --purge` also removes
the packages that the installer recorded as installed in your nix profile
(`mangohud`, `socat`, `overlay-python`, optionally `vulkan-tools` and
`sqlite-interactive`). Packages that were already present or managed
system-wide are left untouched.

Uninstalling removes the generated MangoHud config (a custom config without
the installer marker is kept), settings, settings app, icons, desktop entry
and the `~/.local/bin/nvidia-overlay` command.

## Development and tests

```bash
./tests/check.sh
./tests/run-tests.sh
```

`tests/check.sh` runs shell syntax checks, Python compile checks, shellcheck
(via `nix shell nixpkgs#shellcheck` when it is not installed) and
`nix flake check`. `tests/run-tests.sh` runs the installer in a temporary
HOME directory and tests config generation, re-apply without backups,
language/preset/separator options, doctor output, the settings model and
uninstall.

See [CONTRIBUTING.md](CONTRIBUTING.md), [CHANGELOG.md](CHANGELOG.md) and
[SECURITY.md](SECURITY.md).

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
│   ├── i18n.sh
│   ├── gpu.sh
│   ├── config.sh
│   ├── packages.sh
│   ├── env.sh
│   ├── shortcut.sh
│   ├── desktop.sh
│   ├── minecraft.sh
│   ├── steam.sh
│   └── doctor.sh
├── templates/
│   ├── MangoHud.conf.in
│   ├── toggle.sh.in
│   ├── desktop-overlay.py
│   ├── start-desktop-overlay.sh.in
│   ├── autostart.desktop.in
│   ├── minecraft-wrapper.sh.in
│   ├── configure.sh.in
│   ├── settings-gui.sh
│   ├── settings-gui.py
│   ├── settings_gui_model.py
│   ├── gpu_monitor.py
│   ├── settings.desktop.in
│   ├── monitor.desktop.in
│   ├── nvidia-overlay-cli.sh.in
│   ├── nvidia-overlay.svg
│   ├── nvidia-overlay.png
│   └── kglobalaccel.desktop.in
├── tests/
│   ├── check.sh
│   └── run-tests.sh
├── docs/
│   ├── settings-gui.png
│   ├── gpu-monitor.png
│   └── hud-preview.png
├── CHANGELOG.md
├── CONTRIBUTING.md
├── SECURITY.md
└── README.md
```

## How it works (short)

- MangoHud renders the in-game overlay in the game/app itself (Vulkan layer
  or OpenGL preload) and is the default (lightweight, with real FPS).
- Optional (off by default): the **desktop overlay**
  (`desktop-overlay.py`), a transparent click-through XWayland window that
  stays above all windows and shows the same statistics (FPS shows `N/A`
  outside a game). It is only installed/started when `DESKTOP_OVERLAY="1"`.
- `settings-gui.py` is a GTK3 application run through the
  `nvidia-overlay-python` runtime. It writes `settings.conf` and runs
  `install.sh --apply` in the background; the window stays open.
- The GPU Monitor tab samples `nvidia-smi` (and reads `/proc` for CPU/RAM) once
  per second in a background thread, keeps 120 samples per graph and refreshes
  the process list every two seconds with `nvidia-smi pmon`. Fan RPM is read
  with `nvidia-settings -t -q GPUCurrentFanSpeedRPM`.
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
  `settings.conf`) and run `nvidia-overlay --apply`. If it is enabled and still
  not visible: run `nvidia-overlay --doctor` or `nvidia-overlay --status`; it
  hides while a MangoHud app (e.g. a Vulkan game or `vkcube`) is running, and
  **Alt+R** also hides it.
- **No overlay after logging in**: log out and back in, or check with
  `nvidia-overlay --doctor` whether `MANGOHUD=1` is in your session.
- **`nvidia-overlay: command not found`**: log out and back in (the installer
  adds `~/.local/bin` to `PATH` in `~/.profile`), or run
  `~/.local/bin/nvidia-overlay` directly.
- **Monitor**: choose it in the GUI (Display tab -> Monitor) or set
  `MONITOR="primary"` / `MONITOR="0"` / `MONITOR="1"` in `settings.conf` and
  run `nvidia-overlay --apply`.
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
- **Steam overlay missing**: add `mangohud %command%` to the game's launch
  options; run `nvidia-overlay --steam` for the full steps.
- **Settings window or language**: run `nvidia-overlay --reconfigure --lang nl`
  (or `--lang en`) to change the saved language and reinstall the integration.

## License

MIT - see [LICENSE](LICENSE).
