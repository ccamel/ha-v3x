set shell := ["bash", "-euo", "pipefail", "-c"]

# List all public recipes and their parameters.
default:
    @just --list --unsorted

# Run Home Assistant at http://localhost:8123 with persistent state in config/.
[group('Development')]
run: (_run "info")

# Run the same Home Assistant instance with debug logging.
[group('Development')]
run-debug: (_run "debug")

# Python -m finds custom_components at the project root. Only the server needs
# newer orjson: 3.11.9 can segfault freeing cached Fragments on Python 3.14.
_run $HA_LOG_LEVEL:
    @if [[ ! -f config/configuration.yaml ]]; then uv run --locked python scripts/initialize.py; fi
    uv run --locked --group runtime --with orjson==3.13.0 env -u UV_PYTHON python -m homeassistant --config config --verbose

# Delete the local Home Assistant configuration, credentials and history.
[group('Development')]
[confirm("Permanently delete all Home Assistant data in config/?")]
reset:
    rm -rf -- config

# Remove bytecode, tool caches and test reports without touching Home Assistant.
[group('Development')]
clean:
    rm -rf -- __pycache__ .pytest_cache .mypy_cache .ruff_cache .uv_cache htmlcov
    rm -f -- *.py[co] .coverage .coverage.* coverage.xml junit*.xml
    find custom_components scripts tests \( -type d -name __pycache__ -o -type f -name '*.py[co]' \) -prune -exec rm -rf -- {} +

# Run working-tree lint, formatting checks, types, flake validation and tests.
[group('Quality')]
check: lint check-format check-types check-nix test

# Run all static linters without inspecting Git history.
[group('Quality')]
lint: lint-editorconfig lint-markdown lint-yaml lint-nix lint-actions lint-python

# Apply all supported formatters.
[group('Quality')]
format: format-python format-nix format-markdown format-yaml

# Run the Python test suite.
[group('Quality')]
test:
    uv run --locked pytest

# Run the Python test suite with coverage reporting.
[group('Quality')]
coverage:
    uv run --locked pytest --cov --cov-report=term-missing

# Check tracked and unignored files against EditorConfig.
[group('Linters')]
lint-editorconfig:
    git ls-files -z --cached --others --exclude-standard --deduplicate | while IFS= read -r -d '' file; do if [[ -f "$file" ]]; then printf '%s\0' "$file"; fi; done | xargs -0 editorconfig-checker --

# Lint repository Markdown files.
[group('Linters')]
lint-markdown:
    markdownlint-cli2 '**/*.md' '#.direnv' '#.venv' '#config'

# Lint repository YAML files.
[group('Linters')]
lint-yaml:
    yamllint --strict .

# Check Nix expressions for errors and unused declarations.
[group('Linters')]
lint-nix:
    statix check .
    deadnix --fail . --exclude config

# Validate GitHub Actions workflows.
[group('Linters')]
lint-actions:
    actionlint

# Lint Python files with Ruff.
[group('Linters')]
lint-python:
    uv run --locked ruff check .

# Check Python types with mypy.
[group('Checks')]
check-types:
    uv run --locked mypy custom_components

# Check formatting without modifying files.
[group('Checks')]
check-format:
    uv run --locked ruff format --check .
    git ls-files -z --cached --others --exclude-standard --deduplicate -- '*.nix' | xargs -0 nixfmt --check
    git ls-files -z --cached --others --exclude-standard --deduplicate -- '*.md' '*.yaml' '*.yml' | while IFS= read -r -d '' file; do if [[ -f "$file" ]]; then printf '%s\0' "$file"; fi; done | xargs -0 prettier --check --

# Validate flake outputs without building them.
[group('Checks')]
check-nix:
    nix flake check --no-build

# Validate an arbitrary commit message.
[group('Commits')]
lint-message message:
    printf '%s\n' {{quote(message)}} | commitlint

# Validate the latest commit message.
[group('Commits')]
lint-commit:
    git log -1 --format=%B | commitlint

# Validate commit messages in the range from exclusive to inclusive.
[group('Commits')]
lint-commits from to:
    commitlint --from {{quote(from)}} --to {{quote(to)}}

# Format Python files with Ruff.
[group('Formatters')]
format-python:
    uv run --locked ruff format .

# Format all Nix files.
[group('Formatters')]
format-nix:
    git ls-files -z --cached --others --exclude-standard --deduplicate -- '*.nix' | xargs -0 nixfmt

# Format repository Markdown files.
[group('Formatters')]
format-markdown:
    git ls-files -z --cached --others --exclude-standard --deduplicate -- '*.md' | while IFS= read -r -d '' file; do if [[ -f "$file" ]]; then printf '%s\0' "$file"; fi; done | xargs -0 prettier --write --

# Format repository YAML files.
[group('Formatters')]
format-yaml:
    git ls-files -z --cached --others --exclude-standard --deduplicate -- '*.yaml' '*.yml' | while IFS= read -r -d '' file; do if [[ -f "$file" ]]; then printf '%s\0' "$file"; fi; done | xargs -0 prettier --write --
