set shell := ["bash", "-euo", "pipefail", "-c"]

# List all public recipes and their parameters.
default:
    @just --list --unsorted

# Regenerate the integration's PNG icons from assets/logo.svg.
[group('Development')]
brand:
    resvg --width 256 --height 256 assets/logo.svg custom_components/v3x/brand/icon.png
    resvg --width 512 --height 512 assets/logo.svg custom_components/v3x/brand/icon@2x.png

# Run Home Assistant at http://localhost:8123 with persistent state in config/.
[group('Development')]
run: (_run "info")

# Run the same Home Assistant instance with debug logging.
[group('Development')]
run-debug: (_run "debug")

# Run as a module so Home Assistant discovers custom_components at the repository root.
runtime := "uv run --locked --no-default-groups --group runtime"

_run $HA_LOG_LEVEL:
    @if [[ ! -f config/configuration.yaml ]]; then {{runtime}} python scripts/initialize.py; fi
    {{runtime}} python -m homeassistant --config config --verbose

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
check: lint check-format check-types check-nix check-brand test

# Run all static linters without inspecting Git history.
[group('Quality')]
lint: lint-editorconfig lint-markdown lint-yaml lint-json lint-nix lint-actions lint-python

# Apply all supported formatters.
[group('Quality')]
format: format-python format-nix format-markdown format-yaml

# Exact sync prevents obsolete pytest plugins from auto-loading.
_pytest *args:
    uv run --locked --exact pytest {{args}}

# Run the Python test suite.
[group('Quality')]
test: _pytest

# Run the Python test suite with coverage reporting.
[group('Quality')]
coverage: (_pytest "--cov" "--cov-report=term-missing")

# Check tracked and unignored files against EditorConfig.
[group('Linters')]
lint-editorconfig:
    git ls-files -z --cached --others --exclude-standard --deduplicate | while IFS= read -r -d '' file; do if [[ -f "$file" ]]; then printf '%s\0' "$file"; fi; done | xargs -0 editorconfig-checker --

# Lint repository Markdown files.
[group('Linters')]
lint-markdown:
    markdownlint-cli2 '**/*.md' '#.direnv' '#**/.venv' '#config' '#CHANGELOG.md'

# Lint repository YAML files.
[group('Linters')]
lint-yaml:
    yamllint --strict .

# Validate repository JSON files.
[group('Linters')]
lint-json:
    git ls-files -z --cached --others --exclude-standard --deduplicate -- '*.json' | while IFS= read -r -d '' file; do if [[ -f "$file" ]]; then python -c 'import json, sys; json.load(open(sys.argv[1]), parse_constant=lambda value: sys.exit(f"{sys.argv[1]}: invalid JSON constant {value}"))' "$file"; fi; done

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
    uv run --locked --only-group lint ruff check .

# Check Python types with mypy.
[group('Checks')]
check-types:
    uv run --locked --no-default-groups --group typing mypy custom_components

# Check formatting without modifying files.
[group('Checks')]
check-format:
    uv run --locked --only-group lint ruff format --check .
    git ls-files -z --cached --others --exclude-standard --deduplicate -- '*.nix' | xargs -0 nixfmt --check
    git ls-files -z --cached --others --exclude-standard --deduplicate -- '*.md' '*.yaml' '*.yml' | while IFS= read -r -d '' file; do if [[ -f "$file" ]]; then printf '%s\0' "$file"; fi; done | xargs -0 prettier --check --

# Validate flake outputs without building them.
[group('Checks')]
check-nix:
    nix flake check --no-build

# Check that committed brand icons match the SVG source.
[group('Checks')]
check-brand:
    @tmp=$(mktemp -d); trap 'rm -rf "$tmp"' EXIT; \
    for size in 256 512; do \
        if [[ $size == 256 ]]; then name=icon.png; else name=icon@2x.png; fi; \
        resvg --width "$size" --height "$size" assets/logo.svg "$tmp/$name"; \
        if ! cmp -s "$tmp/$name" "custom_components/v3x/brand/$name"; then \
            echo "$name is missing or outdated; run just brand" >&2; exit 1; \
        fi; \
    done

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
    uv run --locked --only-group lint ruff format .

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
