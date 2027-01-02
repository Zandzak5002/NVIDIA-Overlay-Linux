# Security Policy

## Reporting a vulnerability

Please report security issues privately via a GitHub Security Advisory on the
repository, or contact the maintainer through GitHub. Do not open a public
issue for vulnerabilities before a fix is available.

## What the installer touches

The installer runs as your normal user (never with `sudo`) and only writes
inside your home directory:

- `~/.config/nvidia-overlay/` (settings and installed package list)
- `~/.config/MangoHud/MangoHud.conf`
- `~/.config/environment.d/50-nvidia-overlay.conf`
- `~/.config/autostart/nvidia-overlay-desktop.desktop` (only when the
  optional desktop overlay is enabled)
- `~/.local/share/nvidia-overlay/`
- `~/.local/share/applications/nvidia-overlay-settings.desktop`
- `~/.local/share/icons/hicolor/`
- `~/.local/bin/nvidia-overlay`
- the marked block in `~/.profile`
- your nix profile via `nix profile add` when packages are missing

It may update the wrapper hook in Modrinth App settings so Minecraft launches
with MangoHud. It reads and updates `hook_wrapper` in place.

## No Modrinth database backups

The installer does not create copies or backups of the Modrinth App database
(`app.db`). That database contains account tokens and other private data, so
no copies are written to disk. The wrapper hook is updated in place with a
single SQL `UPDATE` statement. Uninstalling clears the hook when it still
matches the installed wrapper path.

## Steam launch options

`nvidia-overlay --steam-apply` edits Steam's `localconfig.vdf` in place with
an atomic temporary-file replacement. No backup copy of `localconfig.vdf` is
created. The undo information is stored in
`~/.config/nvidia-overlay/steam-changes.json` and contains only the
localconfig path, appid, game name and previous launch options. Use
`nvidia-overlay --steam-revert` to restore them.

## Launcher wrapper

`~/.local/bin/nvidia-overlay-run` is a small shell wrapper that sets
`MANGOHUD_CONFIGFILE` and `LD_LIBRARY_PATH` and executes `mangohud` with the
arguments it receives. It does not require root.

## Patched MangoHud layer

The installer adds the flake package `mangohud-patched` (MangoHud 0.8.4 with
a small backported horizontal alignment fix) to the user's nix profile and
copies a user Vulkan implicit layer manifest to
`~/.config/vulkan/implicit_layer.d/MangoHud.x86_64.json` pointing to that
patched library. Both live in the user's profile/home and require no root.
Uninstall removes the layer override; `--uninstall --purge` also removes the
profile package.

## GPU power control

On NixOS, power control is configured declaratively with
`services.nvidia-overlay.powerControl`. The NixOS module installs a store-owned
root helper (`nvidia-overlay-power-helper`), an always-enabled
`nvidia-overlay-power.service` boot daemon and a sudoers rule
(`security.sudo.extraRules`) that allows only the users listed in
`services.nvidia-overlay.powerControl.allowedUsers` to run that exact helper
without a password. The helper validates the action, power percentage,
temperature limit and PCI address before writing
`/etc/nvidia-overlay/power.conf`; it cannot run arbitrary commands. The root
daemon only reads that root-owned config and calls `nvidia-smi` to query
temperature/power limits and apply `-pl`. The settings file under the user's
home is never sourced as root.

The temperature cap is a software power-throttling mechanism, not a hardware
thermal limit. Set `services.nvidia-overlay.powerControl.enable = false` and
run `sudo nixos-rebuild switch` to remove the service and sudoers rule;
`nvidia-overlay --power-remove` restores the default power limit. On systems
without NixOS, `sudo nvidia-overlay --power-setup` still installs an imperative
helper, systemd unit and sudoers rule under `/etc`.

## GPU monitor

The GPU Monitor reads statistics with `nvidia-smi`, reads fan RPM with
`nvidia-settings -t -q GPUCurrentFanSpeedRPM`, reads process VRAM with
`nvidia-smi --query-compute-apps` and reads CPU/RAM numbers from `/proc`. It
does not change GPU settings, clocks, fan speeds or power limits and never
requires root. CSV exports only contain the sampled statistics you see in the
graphs.

## Secrets and logs

The graphical settings app writes installer output to
`${TMPDIR:-/tmp}/nvidia-overlay-gui.log` so errors can be shown in the
window. No account tokens or passwords are written to this log.

## Package removal

`nvidia-overlay --uninstall --purge` removes only the packages that were
recorded as installed by this installer in
`~/.config/nvidia-overlay/installed-packages.txt`. Packages that were already
present or installed system-wide through NixOS are left untouched.
