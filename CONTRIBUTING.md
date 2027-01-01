# Contributing

Contributions are welcome, whether you're reporting a bug,
suggesting an improvement or submitting code.

## Reporting issues

Use [GitHub Issues](https://github.com/ccamel/ha-v3x/issues)
to report bugs or suggest improvements.

For bug reports, include:

- Home Assistant and integration versions.
- Steps to reproduce.
- Expected and observed behavior.
- Relevant logs, with sensitive information removed.

Never disclose API keys, credentials or personal account information.

## Contributing code

1. **Fork the repository** and create a branch for your changes.

2. **Follow the project conventions.** If you're working with an AI
   agent (Claude Code, Codex, Cursor, Gemini CLI, etc.), and you should,
   point it at [AGENTS.md](AGENTS.md).

3. **Implement your changes.** Keep them focused, independently
   reviewable and covered by appropriate tests.

4. **Validate your changes.** Run the relevant checks locally.
   CI is the source of truth for acceptance.

5. **Submit a pull request.** Describe the motivation and impact
   of your changes, reference related issues and ensure all
   required CI checks pass.

You're responsible for the code you submit, regardless of how
it was produced.

## Local development

Enter the Nix dev shell with `nix develop` or use `direnv allow`. Run
`uv sync --locked` to populate `.venv` with the development tools, test
dependencies and local Home Assistant runtime from the shared lockfile.
The `just` recipes also install dependencies from that lockfile. Test
recipes remove packages outside the lockfile so stale pytest plugins
cannot load.

Use `just check` for the local quality checks and `just run` to open Home
Assistant at <http://localhost:8123>. The instance discovers V3X from the
checkout and keeps its state in `config/`.

When updating Home Assistant, update `pytest-homeassistant` to the same
release and check the `runtime` pins against Core's integration manifests
before regenerating the lockfile.

## License

By contributing, you agree that your contributions will be
licensed under the project's [MIT License](LICENSE).
