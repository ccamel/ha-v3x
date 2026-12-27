# Contributing

## Development environment

The supported development platforms are Apple Silicon macOS (`aarch64-darwin`)
and x86-64 Linux (`x86_64-linux`). Nix provides Python 3.14, uv, Git, GitHub CLI
and jq. No global Python installation or Python tools are needed.

### Prerequisites

1. Install [Nix](https://nixos.org/download/) with flakes enabled. If your installer
   does not enable them, add this to `~/.config/nix/nix.conf`:

   ```ini
   experimental-features = nix-command flakes
   ```

2. For automatic activation, install [direnv](https://direnv.net/) and
   [nix-direnv](https://github.com/nix-community/nix-direnv#installation).
   For example, with Nix's default user profile:

   ```sh
   nix profile install nixpkgs#direnv nixpkgs#nix-direnv
   ```

   Add this to `~/.config/direnv/direnvrc` (create the directory/file if needed):

   ```sh
   source "$HOME/.nix-profile/share/nix-direnv/direnvrc"
   ```

   Enable the direnv shell hook once in your shell configuration, for example
   `eval "$(direnv hook zsh)"` in `~/.zshrc`, or
   `eval "$(direnv hook bash)"` in `~/.bashrc`. Restart the shell.
   Home Manager users can instead enable `programs.direnv.enable` and
   `programs.direnv.nix-direnv.enable`, with their shell integration enabled.
   On macOS, install direnv through Nix rather than relying on Apple's Bash 3.2;
   nix-direnv requires Bash 4.4 or newer.

### Initial setup and activation

From the repository root:

```sh
direnv allow
```

The first activation downloads the pinned Nix dependencies and synchronizes
`.venv` from `uv.lock`. Later activations reuse the environment and uv cache.
Changes to either Python dependency file trigger direnv reloads. A failed Nix
evaluation does not silently reuse a stale environment.

Without direnv, enter the same environment directly:

```sh
nix develop
```

Non-interactive commands also synchronize dependencies before executing:

```sh
nix develop --command uv run ruff check .
```

Run these commands from the repository root. Activation exports `UV_PYTHON` as
an absolute Nix store interpreter path, sets `UV_PYTHON_DOWNLOADS=never`, and
adds `.venv/bin` to `PATH`. Nix's uv takes precedence over Home Assistant's
transitive uv installation. A synchronization error stops activation rather
than providing a partially provisioned shell.

Verify the interpreter and refresh dependencies inside the shell:

```sh
uv sync --locked
uv run python -c 'import os, sys; print(sys.executable); print(os.path.realpath(sys._base_executable))'
```

The first path should be in `.venv`; the resolved base interpreter should be in
`/nix/store`. Python downloads are also disabled in `pyproject.toml`.
Do not commit `.venv`, `.direnv`, caches or coverage output. Do commit both
`flake.lock` and `uv.lock`.

### Development commands

Run inside `nix develop` or an activated direnv environment:

```sh
uv sync --locked
uv run ruff check .
uv run ruff format --check .
uv run mypy custom_components
uv run pytest
uv run pytest --cov
```

To format and apply safe lint fixes:

```sh
uv run ruff format .
uv run ruff check . --fix
```

Ruff, strict mypy, pytest and coverage configuration live in `pyproject.toml`.
Tests belong under `tests/`. Pytest uses Home Assistant's asyncio conventions,
strict configuration/markers, and blocks outbound network sockets while allowing
Unix sockets for the event loop. Integration tests should use the plugin's
`enable_custom_integrations` fixture and synthetic or anonymized responses;
never depend on a live V3X account. Coverage measures branches and reports
missing lines in `custom_components`.

### Dependency decisions and updates

This is a non-packaged uv project. The integration continues to be distributed
as `custom_components/`, not as a Python wheel. Python development dependencies
live in the `dev` group, including the separately exportable `lint` group.
Integration runtime requirements remain the responsibility of each Home
Assistant `manifest.json`; the development group is not installed into users'
Home Assistant instances.

As investigated on 2026-12-27:

- The [latest stable Home Assistant release](https://github.com/home-assistant/core/releases/tag/2026.12.3)
  is **2026.12.3**, requiring Python **>=3.14.2** according to its
  [published metadata](https://pypi.org/pypi/homeassistant/2026.12.3/json).
- The latest published
  [pytest-homeassistant-custom-component 0.13.375 metadata](https://pypi.org/pypi/pytest-homeassistant-custom-component/0.13.375/json)
  pins **Home Assistant 2026.10.4**, **pytest 9.0.3**, **pytest-cov 7.1.0**,
  **pytest-asyncio 1.4.0**, **coverage 7.16.2** and **NumPy 2.3.2**.
  Use this matched set, not dependency overrides to force the newer core.
  [Home Assistant 2026.10.4](https://github.com/home-assistant/core/blob/2026.10.4/pyproject.toml)
  also requires Python >=3.14.2. The project constrains Python to 3.14.
  The uv constraint on **habluetooth 7.1.2** matches that release's
  [Bluetooth manifest](https://github.com/home-assistant/core/blob/2026.10.4/homeassistant/components/bluetooth/manifest.json):
  newer habluetooth removes an API used by the plugin's automatic fixtures.
- Ruff **0.17.8** and mypy **2.5.0** support that interpreter. Ruff retains the
  inherited all-rules policy and formatter-compatible exceptions. Mypy checks
  the integration strictly without reporting diagnostics inside dependencies.
- Nix pins nixpkgs 26.11 through `flake.lock`. The flake has no framework inputs.
  Linux receives the compiler runtime needed by native manylinux wheels on
  NixOS; platform-specific wheels and their hashes are retained in `uv.lock`.

Update Home Assistant and the test plugin together only when their published
constraints agree. Use `uv add --group dev PACKAGE` or edit `pyproject.toml`
and run `uv lock`. For lint-only dependencies, use `--group lint`. After changes,
refresh the legacy pip exports:

```sh
uv export --locked --only-group lint --no-hashes --no-emit-project --output-file requirements_lint.txt
uv export --locked --only-group dev --no-hashes --no-emit-project --output-file requirements_dev.txt
```

These generated exports preserve the inherited pip-based scripts, devcontainer
and lint workflow without maintaining a second set of dependency versions.
`requirements_common.txt` remains the legacy pip bootstrap. Neither it nor the
legacy devcontainer provisions the reproducible Nix environment; prefer Nix.
`scripts/lint` still formats and fixes files, rather than performing read-only
checks. CI, devcontainer modernization and dependency automation are separate
work; their existing configuration is retained.

For a deliberate Nix update, run `nix flake update nixpkgs`, re-enter the shell,
and validate both supported platforms before committing the new lockfile.

## Contributions

Use GitHub issues for bugs and feature discussions, and pull requests for code
changes. Include a short description, reproduction steps and expected behavior
for bugs. Keep changes focused, include relevant tests and documentation, and
follow the commit conventions in `AGENTS.md`.

By contributing, you agree that your contributions are licensed under the
repository's MIT License.
