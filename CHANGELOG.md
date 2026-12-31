# Changelog

## [0.1.1](https://github.com/ccamel/ha-v3x/compare/0.1.0...0.1.1) (2026-12-31)


### Documentation

- Clarify the supported service and account requirements.
- Provide step-by-step instructions for generating a read-only API key.
- Explain how to locate and verify the API base URL.

## 0.1.0 (2026-12-28)


### Features

* **account:** expose role, account creation and recent activity ([b540dbd](https://github.com/ccamel/ha-v3x/commit/b540dbd313ab5c5e90343dc27dfdfa386b4b6311))
* **auth:** reconnect V3X accounts after API key rejection ([20067cc](https://github.com/ccamel/ha-v3x/commit/20067cc1a1f5825eb3b60f54650b19ed0b8c31d1))
* **brand:** introduce the V3X integration icon ([e6752aa](https://github.com/ccamel/ha-v3x/commit/e6752aa70388b386a22df07d3569a785d812235e))
* **config:** change the V3X service URL or API key in place ([5df9574](https://github.com/ccamel/ha-v3x/commit/5df9574947c341f29cc6c76c919cd8cbee86f70a))
* **diagnostics:** provide privacy-preserving diagnostics ([ea07900](https://github.com/ccamel/ha-v3x/commit/ea07900df6a7d52305a946c903528d21de71c74c))
* **freeleech:** expose effective and global freeleech periods ([c08bcd2](https://github.com/ccamel/ha-v3x/commit/c08bcd21c8ee8fb9c5d64dc0613238885df289c4))
* **freeleech:** refresh account status at known expirations ([e85cb99](https://github.com/ccamel/ha-v3x/commit/e85cb99d47cb003256b9ed0e1478861656e93652))
* **health:** expose ratio status, warnings and hit and runs ([5a3eb5d](https://github.com/ccamel/ha-v3x/commit/5a3eb5d1757ff78f7d5e781fa8a9fa2671967439))
* **progression:** expose account level, experience and prestige ([af76ef9](https://github.com/ccamel/ha-v3x/commit/af76ef955c5b66989ae46f1723d6ffa96b9e53c4))
* **rewards:** expose bonus points, hourly earnings, tokens and invites ([25a8bb8](https://github.com/ccamel/ha-v3x/commit/25a8bb836aefbc661eb8895f217c5a873706e041))
* **sharing:** expose seeding, leeching and cumulative seed time ([e5955f2](https://github.com/ccamel/ha-v3x/commit/e5955f2639f361970413844776622543e2b27525))
* **sharing:** expose transfer totals and download buffer per account ([27d53d3](https://github.com/ccamel/ha-v3x/commit/27d53d399263dd903b17aec56734f0ae82811671))
* **sharing:** monitor account sharing ratio ([9ea92e4](https://github.com/ccamel/ha-v3x/commit/9ea92e4d69b318565e8256c062e582ff954c0f06))
* **sharing:** provide consistent icons for sharing statistics ([62f05a3](https://github.com/ccamel/ha-v3x/commit/62f05a3e189e986031ae28ba6fb4b855bd8e08ff))


### Bug fixes

* **account:** respect rate limit retry deadlines ([8ac4566](https://github.com/ccamel/ha-v3x/commit/8ac456603ddcab47f253895f9eaf27c0ad468457))
* **auth:** reject unsafe V3X connections before sending API keys ([ed758de](https://github.com/ccamel/ha-v3x/commit/ed758de53f0f8122797017381a1c2604709c8121))
* **progression:** keep maximum-level accounts available ([d6faabb](https://github.com/ccamel/ha-v3x/commit/d6faabbcb755672fc7383ad3d9d84685bd811538))
* **sharing:** distinguish ratio traffic and allow transfer decreases ([e7a803b](https://github.com/ccamel/ha-v3x/commit/e7a803be8342bb10e8c3e22ea9f30a1eb7d119a9))
