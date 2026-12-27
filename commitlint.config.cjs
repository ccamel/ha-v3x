module.exports = {
  extends: ["@commitlint/config-conventional"],
  defaultIgnores: false,
  plugins: [{
    rules: {
      "scope-single": ({ scope }) => [
        !scope || ![",", "/", "\\"].some((separator) => scope.includes(separator)),
        "scope must be a single scope",
      ],
    },
  }],
  rules: {
    "scope-single": [2, "always"],
    "header-max-length": [2, "always", 72],
    "scope-empty": [2, "never"],
    "scope-enum": [2, "always", [
      "account", "auth", "config", "sharing", "progression", "rewards",
      "health", "freeleech", "diagnostics", "i18n", "api", "dev", "deps",
      "readme", "agents", "ci", "repo",
    ]],
    "subject-case": [2, "never", ["sentence-case", "start-case", "pascal-case", "upper-case"]],
  },
};
