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

![Installer wizard](docs/installer-gui.png)

![Settings window](docs/settings-gui.png)

![GPU monitor](docs/gpu-monitor.png)

![Mini monitor](docs/mini-monitor.png)

![HUD preview](docs/hud-preview.png)

The settings window is a single GTK3 window with a live preview and a GPU
monitor tab, while the HUD can be shown in the in-game MangoHud overlay or in
the optional always-on-top desktop overlay.

## Features

- Two styles (selectable in the GUI or via `settings.conf`):
  - **clean** (default): small, transparent, white text with bold values -
    like the NVIDIA App statistics bar;
  - **nvidia**: colored labels on a dark bar (NVIDIA green).
- Appearance controls: background color, background opacity (0-100), text
  color, corner radius (0-20), text outline thickness (0-5) and accent color
  with a color picker.
- **Adjustable HUD order**: in **Settings -> Statistics**, reorder the FPS,
  GPU, VRAM, CPU, RAM and frametime-graph blocks with the Up/Down buttons. The
  generated MangoHud config uses `legacy_layout=0` so blocks appear in that
  order (default: FPS first, then GPU, VRAM, CPU and RAM).
- **Power tab**: the GPU power limit and software temperature cap have their
  own **Power** tab in the settings window.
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
- Extra statistics: **average FPS**, **0.1% low FPS** and **GPU power limit**
  (in the Full preset and as checkboxes in the GUI).
- **English and Dutch** interface in the settings window and installer
  (`--lang en|nl`).
- **GPU power limit and temperature cap**: set a power limit percentage
  (50-100% of the default limit, e.g. 90% = 63 W on a 70 W GPU) and a
  software temperature cap in °C. A root systemd service monitors the GPU and
  lowers the power limit stepwise when the temperature target is exceeded,
  then restores it gradually. Settings are stored in
  `/etc/nvidia-overlay/power.conf` and reapplied automatically at boot, so
  they persist across reboots. On NixOS the helper, boot service and narrow
  sudo rule are installed declaratively with the NixOS module options below
  (`sudo nixos-rebuild switch` once); after that `nvidia-overlay --apply` (or
  `sudo nvidia-overlay --power-setup` once) applies the saved values and no
  password is needed afterwards.
  GeForce drivers have no writable hardware temperature limit, so the
  temperature cap works through dynamic power throttling.
- **GPU Monitor** (task-manager style, in the settings app or `nvidia-overlay
  --monitor`): live cards and rolling graphs for GPU usage, VRAM usage,
  temperature (plus memory/limit temperatures when the driver reports them),
  power, **fan speed (percentage and RPM)**, GPU clock, VRAM clock, CPU and
  RAM, plus a GPU process list (PID, type, process, GPU %, MEM % and VRAM in
  MiB). Includes Pause/Resume, Reset graphs, Copy stats, Export CSV, a
  configurable refresh interval and separate fan RPM / VRAM clock graphs.
  Open it from the **GPU Monitor** tab or with `nvidia-overlay --monitor`.
- **Graphical installer wizard**: open it with the **Installer...** button in
  the settings window, `./installer-gui.sh` or `./install.sh --installer-gui`.
  It walks through language, GPU detection, layout, statistics, appearance and
  a review page, then runs the installer with a live log and offers shortcuts
  to the settings app and GPU monitor. No terminal input required.
- **Mini monitor**: compact always-on-top window with GPU usage, temperature,
  fan %/RPM, power, VRAM, clock, CPU and RAM plus two mini graphs. Open it with
  the **Mini monitor** button in the GPU Monitor tab or with `nvidia-overlay
  --mini`; an "Always on top" checkbox is included.
- Only the NVIDIA GPU is shown (the Intel/AMD iGPU is filtered out).
- Automatic **Modrinth App / Minecraft** integration (including the sandboxed
  launch environment Modrinth uses).
- **Correct horizontal HUD alignment**: the installer adds a patched
  MangoHud (`mangohud-patched`) to your nix profile and a user Vulkan layer
  override in `~/.config/vulkan/implicit_layer.d/`, fixing MangoHud 0.8.4's
  horizontal top-right/middle-right/bottom-right positioning bug. Offsets are
  converted to signed MangoHud offsets per position (`hud_no_margin` +
  `horizontal_stretch=0`).
- **Steam**: `nvidia-overlay --steam` shows step-by-step launch options
  instructions and detected games, `--steam-apply` adds `mangohud %command%`
  to detected games (including Flatpak Steam) and `--steam-revert` restores
  the recorded previous launch options.
- **Profiles and settings export/import**: named profile save/load/delete
  (`--profile`, `--save-profile`, `--delete-profile`, `--list-profiles`) and
  `--export FILE` / `--import FILE`, plus controls in the settings app.
- **Launcher wrapper**: `nvidia-overlay-run` for Steam, PrismLauncher,
  ATLauncher, Lutris, Heroic and other launchers.
- Installs a `nvidia-overlay` command in `~/.local/bin`, with `--installer-gui`, `--status`,
  `--status --json`, `--apply`, `--doctor`, `--test`, `--reconfigure`,
  `--version`, `--toggle`, `--reset`, `--profile`, `--export`, `--import`,
  `--steam*`, `--gui`, `--monitor`, `--mini` and `--uninstall`, plus bash
  completion in `~/.local/share/bash-completion/completions/nvidia-overlay`.
- Full CLI control over every setting (`--style`, `--screen`, colors, opacity,
  corners, outline, font size, offsets, labels, separators, metrics, presets,
  language, GPU label/PCI).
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
`--doctor`, `--apply`, `--reconfigure`, `--steam`, `--profile`, `--export`,
`--import`, `--reset`, `--version` and `--uninstall`). It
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

Prefer a graphical installer? Run:

```bash
./installer-gui.sh
./install.sh --installer-gui
```

The wizard detects your GPU, lets you pick language, layout, statistics and
appearance, shows a summary and then installs everything while streaming the
installer log in the window. The runtime is bootstrapped through nix profile
if it is not installed yet.

Run it as a **normal user** (not with sudo). The terminal installer asks:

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
- installs the settings app, the graphical installer, icons, the
  `~/.local/bin/nvidia-overlay` command and the generic
  `~/.local/bin/nvidia-overlay-run` launcher wrapper.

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

  services.nvidia-overlay.settings = {
    POSITION = "top-right";
    PRESET = "nvidia";
    STYLE = "clean";
    DESKTOP_OVERLAY = "0";
    LANGUAGE = "en";
  };
}
```

`services.nvidia-overlay.settings` is optional; when set, the module writes
those defaults to `/etc/nvidia-overlay/settings.conf`, which the installer and
`nvidia-overlay` use as base defaults (your own
`~/.config/nvidia-overlay/settings.conf` still overrides them).

To enable persistent GPU power control, add the power-control options to the
same NixOS configuration:

```nix
{
  services.nvidia-overlay.powerControl = {
    enable = true;
    allowedUsers = [ "alice" ];
  };
}
```

Replace `alice` with your username. This declaratively installs the
`nvidia-overlay-power-helper` command, a NixOS sudoers rule allowing only the
listed users to run it without a password, and the
`nvidia-overlay-power.service` boot service. The helper writes only
`/etc/nvidia-overlay/power.conf` and `nvidia-smi` power-limit changes; the
service reapplies the saved settings after every boot.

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
`packages.<sys>.mangohud-patched` (MangoHud with horizontal alignment fix),
`apps.<sys>.nvidia-overlay`, `formatter.<sys>`, `nixosModules.default`,
`nixosModules.nvidia-overlay`, `homeManagerModules.default` and
`homeManagerModules.nvidia-overlay`. Supported systems: `x86_64-linux` and
`aarch64-linux`.

### Home Manager (optional)

With Home Manager you can manage the settings and session variable
declaratively:

```nix
{
  imports = [ inputs.nvidia-overlay.homeManagerModules.default ];

  services.nvidia-overlay = {
    enable = true;
    settings = {
      POSITION = "top-right";
      PRESET = "minimal";
      STYLE = "clean";
      SHOW_LABELS = "0";
      SHOW_SEPARATORS = "1";
    };
  };
}
```

This writes `~/.config/nvidia-overlay/settings.conf`, installs `mangohud`,
`socat` and the GTK runtime, and sets `MANGOHUD=1` in the session.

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

for a step-by-step guide with detected games. Or let the installer add it
automatically to all detected games (including Flatpak Steam):

```bash
nvidia-overlay --steam-apply
nvidia-overlay --steam-revert
```

`--steam-apply` prefixes existing launch options safely if needed (for
example `-novid` becomes `mangohud %command% -novid`) and records the old
values in `~/.config/nvidia-overlay/steam-changes.json` so
`--steam-revert` can restore them.

Manual steps:

1. Open Steam and go to **Library**.
2. Right-click a game and choose **Properties**.
3. Open the **General** tab and set **Launch Options**.
4. Enter `mangohud %command%`.
5. Close the window; the overlay appears the next time you launch the game.

## Customizing (GUI)

The easiest way is the single application menu entry **"NVIDIA-overlay"**
(or `~/.local/share/nvidia-overlay/settings-gui.sh`). It opens one GTK3
window using the normal GTK/KDE theme with simple muted section headings,
subtle tab-fade and hover transitions, a live HUD preview and five tabs:

- **Display**:
  - **Position** of the HUD (top-left, top-right, bottom-left, bottom-right,
    top-center, bottom-center);
  - **Monitor** (primary monitor or a specific monitor);
  - **Style**: *Clean (small, transparent, white)* or *NVIDIA App (colored)*;
  - **Preset**: NVIDIA App, Minimal, Full, FPS only or Custom;
  - **Language**: English or Nederlands;
  - **Profile**: load, save as, or delete named profiles;
  - **Overlay over whole desktop / all apps (optional; always on top)** - off
    by default (extra KWin compositing/scan-out cost); tick to enable (this
    also starts the optional desktop overlay);
  - **Show labels** in the overlay (off = values only);
  - **Show separators** (`|`) between the FPS / GPU / VRAM / CPU / RAM groups
    when labels are off.
- **Statistics**: per-statistic checkboxes: FPS, 1% low, average FPS, 0.1%
  low FPS, frametime, frametime graph, GPU usage/temp/clock/VRAM
  clock/power/power limit/fan, VRAM, CPU usage/temp/clock and RAM. Selecting
  a checkbox switches the preset to Custom. Below the checkboxes, **HUD
  order** lists the active blocks (FPS, Frametime graph, GPU, VRAM, CPU,
  RAM) with **Up** and **Down** buttons to change their order in the overlay.
- **Appearance**:
  - **Accent color** with a color picker (only used with the *nvidia* style);
  - **Background color**, **background opacity** (0-100), **text color**,
    **corner radius** (0-20) and **text outline thickness** (0-5, NVIDIA
    style);
  - **Font size**;
  - **Horizontal distance** and **height / vertical distance** in pixels from
    the chosen edge (a higher height moves the HUD further down for top
    positions or further up for bottom positions; this moves both the desktop
    overlay and the in-game HUD);
  - **GPU name in HUD** (automatic, e.g. `RTX 4060`);
  - **GPU PCI address** (optional override for multi-GPU systems).
- **Power**:
  - **Power limit** (50-100% of the default power limit, e.g. 90% = 63 W on
    a 70 W GPU) and **Max GPU temperature** (software temperature cap in °C,
    0 = off), with the current default/target wattage and setup hint.
- **GPU Monitor**:
  - live summary cards for GPU usage, VRAM, temperature, power, fan speed
    (percentage and RPM), GPU clock, CPU and RAM;
  - rolling graphs for GPU usage, VRAM usage, temperature, power, fan speed,
    fan RPM, GPU clock, VRAM clock, CPU usage and RAM usage;
  - GPU process list with PID, type, process name, GPU %, MEM % and VRAM in
    MiB (like a task manager for the GPU);
  - **Pause** / **Resume**, **Reset graphs**, **Copy stats** and **Export CSV**
    buttons, plus a refresh interval selector (1-10 seconds);
  - Can also be opened directly with `nvidia-overlay --monitor`; the toolbar
    includes **Mini monitor** to open the compact window.

On the **Display** tab you can also manage **profiles** (Default, Load,
Save as..., Delete) and **Export.../Import...** settings files.

The live preview below the tabs updates immediately while you change
position, style, metrics, labels, colors, opacity, corner radius, font size
and offsets. It is hidden while the GPU Monitor tab is active so the graphs
get the full window height.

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
the GPU Monitor tab, and the last two open the text wizard. `nvidia-overlay
--mini` opens the compact mini monitor window. The settings window also has
**Toggle HUD** (same as Alt+R), **Export.../Import...**, **Installer...** and
**Mini monitor** buttons, so everything is reachable from one app menu entry
and one window.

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
BACKGROUND_COLOR="000000"
BACKGROUND_ALPHA="auto"
TEXT_COLOR="FFFFFF"
ROUND_CORNERS="4"
OUTLINE_THICKNESS="1.0"
POWER_LIMIT_PCT="100"
TEMP_LIMIT_C="0"
FONT_SIZE="20"
OFFSET_X="12"
OFFSET_Y="12"
```

- `LANGUAGE`: `en` or `nl`.
- `POSITION`: `top-left`, `top-right`, `bottom-left`, `bottom-right`,
  `top-center` or `bottom-center`.
- `PRESET`: `nvidia`, `minimal`, `full`, `fps` or `custom`.
- `METRICS`: any combination of `fps`, `fps_1pct`, `fps_avg`, `fps_01`,
  `frametime`, `frametime_graph`, `gpu_usage`, `gpu_temp`, `gpu_clock`,
  `gpu_mem_clock`, `gpu_power`, `gpu_power_limit`, `gpu_fan`, `vram`,
  `cpu_usage`, `cpu_temp`, `cpu_clock`, `ram`.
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
- `BACKGROUND_COLOR` / `TEXT_COLOR`: hex colors for the HUD background and
  text.
- `BACKGROUND_ALPHA`: `auto` (0 for clean, 55 for nvidia) or 0-100.
- `ROUND_CORNERS`: corner radius 0-20 for the HUD/desktop overlay.
- `OUTLINE_THICKNESS`: text outline thickness 0-5 for the NVIDIA style.
- `POWER_LIMIT_PCT`: GPU power limit percentage 50-100 (100 = default).
- `TEMP_LIMIT_C`: software GPU temperature cap in °C (0 = off).
- `FONT_SIZE`, `OFFSET_X`, `OFFSET_Y`: font size and distance from the chosen
  edge in pixels.

Every setting can also be set from the command line, for example:

```bash
nvidia-overlay --yes --style nvidia --accent 76B900 --background-alpha 55 \
  --background-color 000000 --text-color FFFFFF --round-corners 4 \
  --outline 1.0 --font-size 20 --offset-x 12 --offset-y 12 --screen primary
```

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
nvidia-overlay --yes --style nvidia --background-alpha 55 --round-corners 6 --show-labels 1
nvidia-overlay --yes --power-limit 90 --temp-limit 80
nvidia-overlay --test
nvidia-overlay --installer-gui
nvidia-overlay --gui
nvidia-overlay --monitor
nvidia-overlay --mini
nvidia-overlay --save-profile gaming --position bottom-left --preset minimal
nvidia-overlay --profile gaming
nvidia-overlay --list-profiles
nvidia-overlay --export ~/nvidia-overlay-settings.conf
nvidia-overlay --import ~/nvidia-overlay-settings.conf
nvidia-overlay --reset
nvidia-overlay --status --json
nvidia-overlay --toggle
nvidia-overlay --version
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
  `nvidia-overlay --steam`), or let the installer do it with
  `nvidia-overlay --steam-apply` and undo it with
  `nvidia-overlay --steam-revert`.
- **PrismLauncher / ATLauncher / Heroic / Lutris** and other launchers: use
  the wrapper command `~/.local/bin/nvidia-overlay-run` where the launcher
  asks for a wrapper/prefix command (or start an OpenGL game with
  `nvidia-overlay-run <program>`). In PrismLauncher this is under Settings ->
  Custom Commands -> Wrapper command; in Heroic under Game Settings -> Wrapper
  command; in Lutris under System Options -> Command prefix; in ATLauncher
  under Settings -> Java/Minecraft arguments -> Wrapper command where
  available.
- **Other OpenGL games** (emulators, standalone games): start the game with
  `mangohud <program>` or `~/.local/bin/nvidia-overlay-run <program>`.

## Status, doctor and uninstall

```bash
nvidia-overlay --status
nvidia-overlay --status --json
nvidia-overlay --doctor
nvidia-overlay --power-status
nvidia-overlay --power-setup
nvidia-overlay --power-remove
nvidia-overlay --test
nvidia-overlay --toggle
nvidia-overlay --version
nvidia-overlay --uninstall
nvidia-overlay --uninstall --purge
nvidia-overlay --uninstall --no-steam-revert
```

`--status` shows GPU, settings, overlay sockets and shortcut; `--status
--json` prints the same information as JSON. `--power-status` shows the
configured power limit and temperature cap, the systemd service state, boot
persistence and the current GPU power limit/temperature. `--toggle` toggles
the overlay like Alt+R. `--test` starts `vkcube`/`vkgears` with MangoHud for about four
seconds and verifies that the overlay opens its control socket (and prints
the log on failure). `--doctor` runs a full diagnostic (GPU detection,
commands, MangoHud config vs settings, `MANGOHUD_CONFIG`/`MANGOHUD_CONFIGFILE`
conflicts, environment variables, settings app, mini monitor, completion,
icons, command, launcher wrapper, desktop overlay state, pending Steam
changes, shortcut, running overlays and writable config folder) and exits
non-zero if errors are found.

`--uninstall` removes the overlay integration after asking for confirmation.
It keeps the packages in your nix profile; `--uninstall --purge` also removes
the packages that the installer recorded as installed in your nix profile
(`mangohud`, `socat`, `overlay-python`, optionally `vulkan-tools` and
`sqlite-interactive`). Packages that were already present or managed
system-wide are left untouched.

Uninstalling removes the generated MangoHud config (a custom config without
the installer marker is kept), settings, profiles, settings app, icons,
desktop entries, bash completion and the `~/.local/bin/nvidia-overlay` and
`~/.local/bin/nvidia-overlay-run` commands. If Steam launch options were
changed with `--steam-apply`, uninstall restores them automatically; pass
`--no-steam-revert` to keep them.

## Development and tests

```bash
./tests/check.sh
./tests/run-tests.sh
./tests/run-gui-tests.sh
```

`tests/check.sh` runs shell syntax checks, Python compile checks, shellcheck
(via `nix shell nixpkgs#shellcheck` when it is not installed),
`nix flake check` and the GUI tests (set `NVIDIA_OVERLAY_SKIP_GUI=1` to skip
the GUI tests). `tests/run-tests.sh` runs the installer in a temporary HOME
directory and tests config generation, re-apply without backups, all CLI
setting options, profiles, export/import, reset, doctor output, Steam config
handling (including reverting launch options on uninstall), the settings
model and uninstall.
`tests/run-gui-tests.sh` opens the GTK windows (using `xvfb-run` when no
display is available) and checks the settings UI, installer wizard, profiles,
language switch, appearance controls, GPU monitor sampling, mini monitor and
CSV export.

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
├── installer-gui.sh
├── nixos-module.nix
├── home-manager-module.nix
├── flake.nix, flake.lock
├── lib/
│   ├── common.sh
│   ├── i18n.sh
│   ├── power.sh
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
│   ├── mangohud-horizontal-right.patch
│   ├── completion.bash
│   ├── power-helper.sh.in
│   ├── power-daemon.sh.in
│   ├── power.service.in
│   ├── toggle.sh.in
│   ├── desktop-overlay.py
│   ├── start-desktop-overlay.sh.in
│   ├── autostart.desktop.in
│   ├── minecraft-wrapper.sh.in
│   ├── configure.sh.in
│   ├── settings-gui.sh
│   ├── settings-gui.py
│   ├── installer-gui.py
│   ├── settings_gui_model.py
│   ├── gpu_monitor.py
│   ├── dropdown.py
│   ├── steam_config.py
│   ├── app.desktop.in
│   ├── nvidia-overlay-cli.sh.in
│   ├── run-wrapper.sh.in
│   ├── nvidia-overlay.svg
│   ├── nvidia-overlay.png
│   └── kglobalaccel.desktop.in
├── tests/
│   ├── check.sh
│   ├── run-tests.sh
│   ├── test-power-control.sh
│   ├── run-gui-tests.sh
│   └── gui-tests.py
├── docs/
│   ├── installer-gui.png
│   ├── settings-gui.png
│   ├── gpu-monitor.png
│   ├── mini-monitor.png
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
- The mini monitor window is part of the same GTK app (`settings-gui.py
  --mini`) and uses the same sampling helpers without the process list.
- The GPU Monitor tab samples `nvidia-smi` (and reads `/proc` for CPU/RAM) once
  per second in a background thread (interval adjustable from 1 to 10
  seconds), keeps 120 samples per graph and refreshes the process list every
  two seconds with `nvidia-smi pmon`. Fan RPM is read with `nvidia-settings -t
  -q GPUCurrentFanSpeedRPM`, extra temperatures with `temperature.memory` and
  `temperature.gpu.tlimit` when the driver reports them, and per-process VRAM
  with `nvidia-smi --query-compute-apps`.
- Profiles are stored in `~/.config/nvidia-overlay/profiles/NAME.conf`.
  Steam changes are recorded in
  `~/.config/nvidia-overlay/steam-changes.json` for `--steam-revert`.
- Power control on NixOS is declared through the NixOS module
  (`services.nvidia-overlay.powerControl`): it installs the store-owned helper
  `nvidia-overlay-power-helper`, a narrow sudoers rule for `allowedUsers`, and
  the always-enabled `nvidia-overlay-power.service` boot service. The app
  updates `/etc/nvidia-overlay/power.conf` through the helper, and the daemon
  reads it at boot and every 2 seconds, applying the power limit and reducing
  it stepwise when the temperature target is exceeded. Disabling both power
  limit (100%) and temperature cap (0) restores the default power limit and
  the daemon idles. On systems without this NixOS module, an imperative
  fallback still installs a root helper, unit and sudoers rule under `/etc`.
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
- **Steam overlay missing**: run `nvidia-overlay --steam-apply` and restart
  Steam, or add `mangohud %command%` manually; run `nvidia-overlay --steam`
  for the full steps. Undo automatic changes with
  `nvidia-overlay --steam-revert`.
- **Fan RPM shows N/A**: the driver or `nvidia-settings` does not report fan
  RPM on this system; the percentage from `nvidia-smi` still works.
- **HUD top-right appears top-left**: this was a MangoHud 0.8.4 bug in
  horizontal mode. Run `./install.sh --apply` so the installer installs the
  patched MangoHud (`mangohud-patched`), updates the user Vulkan layer
  override and regenerates `MangoHud.conf` with the correct signed offsets.
- **Minecraft 26.4 crashes with a Vulkan semaphore timeout when joining a
  server with shaders enabled** (`6s timeout reached when waiting for VK
  semaphore` in `VulkanCommandEncoder.submit`): this is an Iris/Complementary
  shader loading issue on Minecraft's Vulkan renderer, not caused by the
  overlay or the power/temperature cap. Join the server with the shaderpack
  disabled first and enable the shaders in-game after you are in the world;
  alternatively disable the shaderpack in Iris while using Vulkan.
- **Power limit or temperature cap not applied**: on NixOS add the
  `services.nvidia-overlay.powerControl` options to `/etc/nixos` (see
  "System-wide via `configuration.nix`"), run `sudo nixos-rebuild switch`, then
  run `sudo ~/.local/bin/nvidia-overlay --power-setup` once to apply the saved
  values. The helper and service come from the NixOS module; their runtime
  config lives in `/etc/nvidia-overlay/power.conf`. To remove power control,
  set `services.nvidia-overlay.powerControl.enable = false`, run
  `sudo nixos-rebuild switch`, and optionally `sudo nvidia-overlay
  --power-remove`. Check `nvidia-overlay --power-status` or
  `nvidia-overlay --doctor`.
- **Profile/export issues**: run `nvidia-overlay --list-profiles`; settings
  files and profiles are plain `KEY="value"` files.
- **Settings window or language**: run `nvidia-overlay --reconfigure --lang nl`
  (or `--lang en`) to change the saved language and reinstall the integration.

## License

MIT - see [LICENSE](LICENSE).
