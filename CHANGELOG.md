# Changelog

All notable changes to this project are documented in this file.

## Unreleased

### Added

- One app menu entry **NVIDIA-overlay** instead of separate settings, monitor,
  mini monitor and installer entries; GPU Monitor is a tab, **Mini monitor**
  is a toolbar button and **Installer...** opens the setup wizard from the
  settings window. The desktop entry and windows use the app's own PNG icon
  (absolute path) so the taskbar and Start menu show our icon instead of a
  generic NVIDIA one.
- Smooth settings window transitions: subtle fade-in when switching tabs,
  animated hover/focus transitions for buttons, tabs, checkboxes and inputs,
  and muted section headings for a cleaner modern look.
- Simple native settings layout with bold section headings (General,
  Overlay, Colors, Layout, GPU, Power limits) and a neutral blue/cyan app
  icon instead of the green NVIDIA-style icon.
- Configurable HUD block order in **Settings -> Statistics** (`HUD order` with
  Up/Down buttons). `METRICS` order is now preserved by the model and CLI,
  and the generated MangoHud config uses `legacy_layout=0` with display
  options ordered as FPS, Frametime graph, GPU, VRAM, CPU and RAM blocks.
- New **Power** tab in the settings window containing the GPU power limit and
  temperature cap controls (moved out of Appearance).
- GPU power limit setting (`POWER_LIMIT_PCT`, 50-100% of the default limit,
  e.g. 90% = 63 W on a 70 W GPU) and a software GPU temperature cap
  (`TEMP_LIMIT_C`, 0 = off), configurable in the settings app, the graphical
  installer and via `--power-limit` / `--temp-limit`.
- Persistent root power-control setup through the NixOS module options
  `services.nvidia-overlay.powerControl.enable` and `allowedUsers`: the module
  installs the store-owned `nvidia-overlay-power-helper`, a narrow sudoers
  rule, `/etc/nvidia-overlay/power.conf` handling and the always-enabled
  `nvidia-overlay-power.service` boot daemon. The daemon reapplies the stored
  power limit after every reboot and dynamically lowers/restores it to enforce
  the temperature cap with hysteresis. `--power-setup` applies the saved
  values once the module is active, `--power-remove` restores the default and
  `--power-status` shows configured/current values and service state.
- `tests/test-power-control.sh` covers helper validation, applying/disabling
  power limits and the temperature-cap daemon, including restoring the default
  limit while disabled.

- Graphical installer wizard (`installer-gui.py`, `installer-gui.sh`,
  `nvidia-overlay --installer-gui` and app menu entry "NVIDIA-overlay
  installer") with language, GPU detection, layout, statistics, appearance,
  summary, live install log, progress status and buttons to open settings or
  the GPU monitor after installation.
- Appearance options in the GUI, `settings.conf`, MangoHud config and desktop
  overlay: background color, background opacity (0-100), text color, corner
  radius (0-20) and text outline thickness (0-5). Optional GPU PCI address
  override field in the GUI.
- Extra statistics: average FPS (`fps_avg`), 0.1% low FPS (`fps_01`) and GPU
  power limit (`gpu_power_limit`), including MangoHud `fps_metrics` handling
  and desktop overlay values.
- Compact always-on-top mini monitor window (`--mini` and app menu entry
  "NVIDIA-overlay mini monitor") with GPU/CPU/RAM/fan RPM cards and mini
  graphs.
- Bash completion for `nvidia-overlay` installed in
  `~/.local/share/bash-completion/completions/nvidia-overlay`.
- "Toggle HUD" button in the settings window (same as Alt+R).
- Named profiles: `--profile NAME`, `--save-profile NAME`, `--delete-profile
  NAME` and `--list-profiles`, plus profile load/save/delete controls in the
  settings app.
- Settings export/import: `--export FILE`, `--import FILE` and
  Export/Import buttons in the settings app.
- Steam launch options automation: `nvidia-overlay --steam-apply` adds
  `mangohud %command%` to detected Steam games (including Flatpak Steam) and
  `nvidia-overlay --steam-revert` restores the recorded previous launch
  options. The changes file only stores paths, appids, names and launch
  options; no Steam config backups are made.
- Extra GPU Monitor data: per-process VRAM in MiB, separate fan RPM and VRAM
  clock graphs, memory/limit temperatures when the driver reports them
  (otherwise N/A), configurable refresh interval and CSV history export.
- CLI quality-of-life options: `--version`, `--toggle`, `--reset`,
  `--status --json`, `--gui`, `--monitor` and desktop entry actions for GPU
  Monitor and toggling the overlay.
- Generic launcher wrapper `~/.local/bin/nvidia-overlay-run` for Steam,
  PrismLauncher, ATLauncher, Lutris, Heroic and other launchers.
- NixOS module `services.nvidia-overlay.settings` option and a Home Manager
  module (`homeManagerModules.default` / `homeManagerModules.nvidia-overlay`).
- Automated GUI tests in `tests/gui-tests.py` and `tests/run-gui-tests.sh`.
- Complete CLI control for all settings: `--style`, `--screen`,
  `--show-labels`, `--desktop-overlay`, `--accent`, `--background-color`,
  `--background-alpha`, `--text-color`, `--round-corners`, `--outline`,
  `--font-size`, `--offset-x` and `--offset-y`.
- `--test` mode that launches `vkcube`/`vkgears` with MangoHud for a few
  seconds and verifies the overlay control socket.
- Uninstall now automatically reverts Steam launch options recorded by
  `--steam-apply` (use `--no-steam-revert` to keep them); `--no-minecraft`
  is respected during uninstall too.
- Doctor checks for `MANGOHUD_CONFIG`/`MANGOHUD_CONFIGFILE` conflicts,
  `nvidia-settings`, mini monitor entry, bash completion and pending Steam
  changes.

- GTK3 single-window settings app (`settings-gui.py`) with tabs for Display,
  Statistics and Appearance, replacing the YAD dialogs.
- Live HUD preview that updates while changing position, style, metrics,
  labels, color, font size and offsets.
- GPU Monitor tab with task-manager style overview: summary cards and rolling
  graphs for GPU usage, VRAM, temperature, power, fan speed (percentage and
  RPM), GPU clock, CPU and RAM, plus a live GPU process list (PID, type,
  process, GPU %, MEM %).
- Fan RPM next to fan percentage in the GPU Monitor and the optional desktop
  overlay (via `nvidia-settings -t -q GPUCurrentFanSpeedRPM`).
- Pause/Resume, Reset graphs and Copy stats buttons in the GPU Monitor.
- Separate app menu entry "NVIDIA-overlay monitor" and `nvidia-overlay
  --monitor` / `nvidia-overlay --gui` shortcuts to open the graphical app.
- Preset selector in the settings app and installer: NVIDIA App, Minimal,
  Full, FPS only and Custom. The FPS only preset is available with
  `--preset fps`.
- Monitor selector in the settings app.
- Color picker for the accent color instead of typing a hex value.
- "Open config folder" and "Defaults" buttons in the settings app.
- Language selector (English / Nederlands) in the settings app and installer
  (`--lang en|nl`), stored as `LANGUAGE` in `settings.conf`.
- `SHOW_SEPARATORS` setting and `--separators` option to toggle the `|`
  separators in the values-only HUD.
- `nvidia-overlay --doctor` diagnostic command.
- `--uninstall --purge` to remove packages that the installer added to the
  nix profile.
- `--steam` option with step-by-step Steam launch options help, plus a
  prompt during interactive installs when Steam games are detected.
- `nvidia-overlay` command installed to `~/.local/bin/nvidia-overlay`.
- Test and check scripts: `tests/run-tests.sh` and `tests/check.sh`.
- Screenshots in the README (settings window, GPU monitor and HUD preview)
  and project badges.
- `CHANGELOG.md`, `SECURITY.md` and `CONTRIBUTING.md`.
- Flake support for `aarch64-linux` and a `formatter` output.

### Changed

- Settings are applied without closing the settings window; it stays open
  and shows the saved status.
- The settings window uses the custom application icon in the titlebar and
  taskbar.
- The installer no longer requires YAD; the GTK runtime is installed for the
  graphical settings app.
- Generated MangoHud configuration and `settings.conf` contain no comment
  lines.

### Fixed

- The Power tab and graphical installer now use the GPU hardware default power
  limit (`power.default_limit`, e.g. 70 W) for the percentage calculation
  instead of the current limit, so the hint shows `Default 70 W; 90% = 63 W`
  instead of treating an active 90% cap as the default.
- Documented the Minecraft 26.4 Vulkan semaphore-timeout crash when joining
  with Iris shaders enabled and the workaround of joining with shaders
  disabled first and enabling them in-game.
- Persistent GPU power control on NixOS now uses the declarative
  `services.nvidia-overlay.powerControl` NixOS module options instead of
  writing to immutable `/etc/systemd/system` and `/etc/sudoers.d`. The module
  installs a store-owned `nvidia-overlay-power-helper`, a NOPASSWD sudo rule
  for `allowedUsers` and an always-enabled `nvidia-overlay-power.service`
  daemon that reapplies `/etc/nvidia-overlay/power.conf` at boot and throttles
  on the temperature cap. Doctor now compares the signed MangoHud offsets
  generated per position and checks `hud_no_margin` and
  `horizontal_stretch=0`.
- Fixed horizontal HUD positions on the right (`top-right`, `bottom-right`)
  for MangoHud 0.8.4 by adding `mangohud-patched` (backported horizontal
  fit-width/right-align fix), installing a user Vulkan implicit layer
  override in `~/.config/vulkan/implicit_layer.d/MangoHud.x86_64.json`,
  using `horizontal_stretch=0` + `hud_no_margin` and converting edge offsets
  to signed MangoHud offsets per position. Also explicitly toggles
  `fps`/`gpu_stats`/`cpu_stats` so disabled statistics do not leak from
  MangoHud defaults.
- Replaced GTK3 `GtkComboBoxText` dropdowns with custom `MenuButton` +
  `Popover` dropdowns (`dropdown.py`) in the installer wizard and settings
  app so popups no longer close immediately (for example on touch input or
  right after a selection).
- Dropdown callbacks are deferred to idle so changing language, style, preset
  or statistics never interferes with the popup lifecycle.
- Desktop overlay respects `SHOW_LABELS=0` and `SHOW_SEPARATORS=0`.
- Uninstall removes the installed command, icons, desktop entry and
  generated MangoHud configuration (without touching a custom config).

## 1.0.0

### Added

- NVIDIA App-style MangoHud overlay for NixOS with clean and NVIDIA styles.
- Optional always-on-top desktop overlay across all apps.
- Alt+R toggle shortcut for KDE Plasma and GNOME, Alt+F11 position cycling.
- Interactive installer, `--apply`, `--status`, `--reconfigure` and
  `--uninstall`.
- Automatic NVIDIA GPU detection and Modrinth App / Minecraft wrapper hook.
- NixOS module and flake output `nvidia-overlay`.
- Custom application icon.
