# V3X for Home Assistant

[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

Monitor your V3X account directly from Home Assistant.

A lightweight, read-only custom integration designed to bring
your account statistics, activity and progression into your
Home Assistant dashboards and automations.

> [!NOTE]
> This integration is under active development and is not yet
> available for installation.

<!-- ha-marketplace:exclude-start -->

## Installation

Open the repository in the Home Assistant Marketplace and select
**Install**.

[![Open in Home Assistant Marketplace](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=ccamel&repository=ha-v3x&category=integration)

<!-- ha-marketplace:exclude-end -->

## Configuration

After installation, go to **Settings** > **Devices & services** and select
**Add integration** to add V3X. Enter your API base URL and API key; the
integration validates them against your account profile. Each account
appears as one device with five sensors: **Sharing ratio**, **Uploaded**,
**Downloaded**, **Real downloaded** and **Buffer**.

Home Assistant tracks the three transfer volumes as cumulative totals
and the buffer as a measurement that can go negative. All four use bytes
and display in GiB by default.

The polling interval defaults to 15 minutes and can be changed in the
integration options for each account. Server rate limits may delay
updates.

## Privacy & Trust

This integration is designed around three principles:

- **Read-only.** Your account remains under your control.
- **Minimal access.** Only the information required to monitor
  your account is requested.
- **Privacy by design.** No telemetry, analytics or third-party
  data collection.

## Contributing

Contributions are welcome.
See [CONTRIBUTING.md](CONTRIBUTING.md) to get started.

## Acknowledgements

This project was bootstrapped from
[ludeeus/integration_blueprint](https://github.com/ludeeus/integration_blueprint).

## Disclaimer

This is an independent community project, unaffiliated with
V3X or Home Assistant.

## License

[MIT](LICENSE)
