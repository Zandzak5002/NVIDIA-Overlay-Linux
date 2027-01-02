# Contributing

Contributions are welcome via issues and pull requests on GitHub.

## Guidelines

- Keep the project in English.
- Do not add comments to shell scripts, Python files, Nix files or template
  files. Keep code self-explanatory with clear names instead. Documentation
  files such as this one may of course contain prose.
- Do not include personal information, email addresses, account tokens or
  database backups in commits.
- Test your changes before opening a pull request.

## Development

Run the local checks:

```bash
./tests/check.sh
./tests/run-tests.sh
./tests/run-gui-tests.sh
./tests/test-power-control.sh
```

`tests/check.sh` validates shell syntax, Python compilation, shellcheck (when
installed), `nix flake check` and the GUI tests (set
`NVIDIA_OVERLAY_SKIP_GUI=1` to skip the GUI tests). `tests/run-tests.sh` runs
the installer in a temporary home directory and checks configuration
generation, settings handling, profiles, export/import, reset, doctor output,
steam config handling, uninstall and the settings model.
`tests/run-gui-tests.sh` opens the GTK windows (using `xvfb-run` when no
display is available) and checks the settings UI, installer wizard, profiles,
language switch, power controls, GPU monitor sampling, mini monitor and CSV
export. `tests/test-power-control.sh` tests the power-limit helper and
temperature-cap daemon with a fake `nvidia-smi` and `systemctl`.

## Manual testing

```bash
./install.sh --apply
./install.sh --status
./install.sh --doctor
~/.local/share/nvidia-overlay/settings-gui.sh
vkcube
```

Check the in-game overlay, the optional desktop overlay, the settings window
and the uninstall flow (`./install.sh --uninstall`).

## Commit messages

Use short, clear English commit messages describing the change.
