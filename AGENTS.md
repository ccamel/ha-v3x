# AGENTS.md

## Project

ha-v3x is an open-source Home Assistant custom integration providing
read-only observability of V3X user accounts.

- Integration domain: `v3x`
- Distribution: Home Assistant Marketplace

## Engineering

- Favor idiomatic Python and native Home Assistant abstractions.
- Prefer simplicity, explicit behavior and minimal dependencies.
- Use type annotations throughout the codebase.
- Target applicable Silver Integration Quality Scale requirements.
- Follow current official recommendations when inherited template
  conventions differ.

References:

- [Home Assistant Contributors](https://contributors.home-assistant.io/)
- [Integration Quality Scale](https://developers.home-assistant.io/docs/core/integration-quality-scale/)
- [Marketplace](https://contributors.home-assistant.io/marketplace/)

## Development environment

The development environment is managed through Nix Flakes,
direnv and uv.

- Provision system dependencies through Nix.
- Manage Python dependencies through uv.
- Execute development commands within the Nix environment.

## API knowledge

The API contract is established through documentation, specifications
and response samples explicitly supplied by the maintainer.

- Distinguish established semantics from assumptions.
- Surface ambiguities when they affect implementation decisions.
- Use synthetic or anonymized fixtures.
- Keep development and testing independent of live API access.

## Documentation

- Use English for code, comments, documentation and GitHub contributions.
- Write documentation for its intended audience.
- Maintain a single source of truth for each piece of information.
- Prefer executable configuration over procedural documentation.
- Document non-obvious decisions and their rationale close to the
  relevant implementation.
- Avoid duplicating information readily available from the repository
  or authoritative upstream documentation.
- Keep execution reports, investigation notes and transient project
  state outside the repository.

## Commit conventions

Follow [Conventional Commits 1.0.0](https://www.conventionalcommits.org/en/v1.0.0/).

- Write in English, using the imperative mood.
- Use a lowercase initial letter and no trailing punctuation.
- Limit the header to 72 characters.
- Prefer subject-only commits.
- Apply the same conventions to pull request titles.
- Validate commit messages with `just lint-message` before committing.

Commit types drive semantic versioning and user-facing release notes.
Choose the type according to the impact on Home Assistant users.

- `feat` is reserved for new user-facing integration capabilities.
- `fix` is reserved for corrections to user-facing integration behavior.
- `perf` is reserved for integration runtime performance improvements.
- `build` covers development environments, tooling and dependencies.
- `ci` covers continuous integration and delivery automation.
- `chore` covers repository maintenance.

Development tooling, documentation, tests, refactoring and repository
maintenance must never be classified as product features or fixes.

- Select the most specific scope according to its declared
  responsibility in [commitlint.config.cjs](commitlint.config.cjs).
  The commitlint configuration is the authoritative source for
  scope definitions and permitted type/scope combinations.

Describe user-facing changes in terms of observable behavior and
user impact.

Document breaking changes using a `BREAKING CHANGE:` footer
explaining their consequences and required migration steps.

## Working agreement

- Keep changes focused on the current task.
- Preserve unrelated work.
- Resolve routine implementation decisions autonomously.
- Surface consequential architectural decisions and trade-offs.
- Include relevant tests and documentation with each change.
- Commit locally as cohesive, independently reviewable increments
  are completed and verified.
- Determine commit boundaries by intent rather than files.
- Run applicable quality checks and report any unverified results.
- Treat CI as the source of truth for acceptance.
- Modify this file only when explicitly requested.
- Push, publish or rewrite existing history only when explicitly
  requested.
