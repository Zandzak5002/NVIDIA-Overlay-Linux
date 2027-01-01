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
```

`tests/check.sh` validates shell syntax, Python compilation, shellcheck (when
installed) and `nix flake check`. `tests/run-tests.sh` runs the installer in a
temporary home directory and checks configuration generation, settings
handling, doctor output, uninstall and the settings model.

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
