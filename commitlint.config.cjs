const productScopes = {
  account: "Account information and profile",
  auth: "Authentication and credential management",
  config: "Integration configuration",
  sharing: "Sharing statistics and ratio",
  progression: "Experience, levels and prestige",
  rewards: "Points, tokens and invitations",
  health: "Account warnings and restrictions",
  freeleech: "Freeleech status and expiration",
  diagnostics: "Integration diagnostics",
  i18n: "Localization",
  brand: "Integration visual identity and branding assets",
};

const engineeringScopes = {
  api: "Internal API client and contract implementation",
  dev: "Development environment, tooling and contributor experience",
  deps: "Dependency management and version updates",
  readme: "Project presentation and README",
  agents: "AI agent instructions and skills",
  workflow: "Continuous integration and delivery automation",
  repo: "Repository administration, licensing and metadata",
};

const scopes = {
  ...productScopes,
  ...engineeringScopes,
};

const allowedScopes = {
  feat: Object.keys(productScopes),
  fix: Object.keys(productScopes),
  perf: Object.keys(productScopes),
  build: ["dev", "deps"],
  ci: ["workflow"],
  chore: ["repo"],
};

module.exports = {
  extends: ["@commitlint/config-conventional"],
  defaultIgnores: false,
  plugins: [{
    rules: {
      "scope-single": ({ scope }) => [
        !scope || ![",", "/", "\\"].some((separator) => scope.includes(separator)),
        "scope must be a single scope",
      ],
      "type-scope": ({ type, scope }) => [
        !Object.hasOwn(allowedScopes, type)
          || allowedScopes[type].includes(scope),
        `${type}(${scope}) is not an allowed type/scope combination`,
      ],
    },
  }],
  rules: {
    "scope-single": [2, "always"],
    "type-scope": [2, "always"],
    "header-max-length": [2, "always", 72],
    "scope-empty": [2, "never"],
    "scope-enum": [2, "always", Object.keys(scopes)],
    "subject-case": [2, "never", ["sentence-case", "start-case", "pascal-case", "upper-case"]],
  },
};
