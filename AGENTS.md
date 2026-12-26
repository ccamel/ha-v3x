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
- Limit the subject to 72 characters.
- Prefer subject-only commits.
- Apply the same subject conventions to pull request titles.

Use a controlled vocabulary for scopes:

- Product: `account`, `auth`, `config`, `sharing`, `progression`,
  `rewards`, `health`, `freeleech`, `diagnostics`, `i18n`.
- Engineering: `api`, `dev`, `deps`, `readme`, `agents`, `ci`, `repo`.

Always specify a scope. Choose the most specific applicable scope.
Reserve `repo` for repository-wide changes.

Commit subjects contribute to user-facing release notes.
Describe features and fixes in terms of observable behavior
and user impact.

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

