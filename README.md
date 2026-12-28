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
**Add integration** to add V3X. Enter your API key and an HTTPS base URL
such as `https://v3x.example:8443/service`. Do not include credentials,
a query string or a fragment in the URL. V3X verifies your account using
your profile. You can add multiple accounts, but each account only once.

To change the URL or replace your key, select **Reconfigure** from the
account menu. Leave the key blank to keep it at the same address. If you
change the host, port or base path, enter a key for the new address.
If V3X rejects your key during setup or polling, follow Home Assistant's
reauthentication prompt to enter a replacement.

Both actions require the same account and keep your entities, history and
polling settings. You do not need to remove and re-add the integration.

## Entities

Each account appears as one device with sensors that refresh together:

- Under **Diagnostics**, **Role** shows your account role as reported by
  V3X. **Account creation** and **Last login** show when you created your
  account and last signed in. **Last visit** keeps the Paris calendar date
  even if Home Assistant uses a different time zone. If V3X has no record
  of a login or visit, the corresponding sensor shows **Unknown**.
- **Sharing ratio** shows your current ratio.
- **Minimum ratio** and **Ratio warning threshold** show the limits
  V3X sets for your account. **Ratio status** reports V3X's assessment
  rather than comparing those limits locally. Use `warn` (Warning) or
  `limited` (Limited) to trigger a notification and `ok` (Healthy) for
  recovery. An unrecognized status leaves only this sensor **Unknown**.
- **Active warnings** and **Unresolved hit and runs** show current counts.
  **Hit and run limit** is the blocking threshold. **Hit and run exemption**
  is on when V3X reports that your account is exempt.
- **Uploads counted toward ratio** and **Downloads counted toward ratio**
  show the volumes V3X uses for your sharing ratio.
  **Actual downloads (including freeleech)** shows all downloaded data,
  even when it does not count toward your ratio.
- **Buffer** is the difference V3X reports between uploads and downloads
  counted toward your ratio. It can be negative. All four transfer
  sensors use bytes and display in GiB by default.
- **Seeding** and **Leeching** count the releases you are currently
  seeding and downloading, respectively.
- **Seed time** tracks cumulative seeding time in seconds. Home Assistant
  displays it in days to two decimal places by default.
- **Level**, **Experience** (XP), **Next level experience** (XP) and
  **Prestige** show the values reported by V3X, including decreases.
  At maximum level, only **Next level experience** shows **Unknown**.
- **Bonus points** shows your current balance. **Bonus points per hour**
  shows how many points you earn from seeding each hour. Home Assistant
  displays two decimal places by default but records the full rate.
- **Freeleech tokens** and **Remaining invites** show how many tokens
  and invitations you have available.
- **Freeleech** is on when personal or global freeleech applies to
  your account. **Global freeleech** tracks the site-wide period.
  Use either binary sensor turning on to trigger a notification.
- **Freeleech expiration** and **Global freeleech expiration** show
  when each period ends. Use a time trigger with a negative offset
  for a reminder before expiration. If V3X provides no end time,
  that timestamp shows **Unknown** even if the period is active.

The polling interval defaults to 15 minutes and can be changed in the
integration options for each account. When V3X reports an end time
for an active freeleech period, Home Assistant also checks the account
at that time. Only a response from V3X can turn freeleech off. Server
rate limits may delay updates.

## Privacy & Trust

This integration is designed around three principles:

- **Read-only.** Your account remains under your control.
- **Minimal access.** Only the information required to monitor
  your account is requested.
- **Privacy by design.** No telemetry, analytics or third-party
  data collection.

You can download diagnostics from the integration's menu in Home Assistant.
V3X diagnostics contain operational status, not account details, credentials,
connection details or profile values. Review the downloaded file before
sharing it: Home Assistant may include additional system information.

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
