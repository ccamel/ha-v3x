<!-- markdownlint-disable MD041 -->
<div align="center">

<img src="custom_components/v3x/brand/icon.png" alt="V3X integration icon" width="128">

# V3X for Home Assistant

**Monitor your V3X account directly from Home Assistant.**

[![License: MIT](https://img.shields.io/badge/license-MIT-blue)](LICENSE)
[![Latest release](https://img.shields.io/github/v/release/ccamel/ha-v3x?label=release)](https://github.com/ccamel/ha-v3x/releases)
[![Home Assistant 2026.10.4+](https://img.shields.io/badge/Home%20Assistant-2026.10.4%2B-blue)](https://www.home-assistant.io/)
[![CI checks](https://img.shields.io/github/check-suites/ccamel/ha-v3x/main?label=CI)](https://github.com/ccamel/ha-v3x/actions)

</div>

V3X is a private, French-language BitTorrent tracker.

This integration allows existing V3X members to monitor their
personal account statistics through the service's dedicated
read-only Profile API, directly within Home Assistant.

While the service and its documentation are available exclusively
in French, the integration supports both English and French.

## Features

- Track sharing ratio, transfers, seeding and downloading.
- Follow account level, experience, prestige, rewards and invitations.
- Monitor freeleech and refresh when a reported active period expires.
- Watch ratio health, warnings and hit-and-run restrictions.
- Use entity history and statistics in dashboards and automations.
- Configure multiple accounts and a separate polling interval for each.
- Use the integration in English or French.

<!-- ha-marketplace:exclude-start -->

## Installation

Requires Home Assistant **2026.10.4** or newer.

Until V3X is listed in the Marketplace catalog, you can install
it as a custom repository or manually.

### Home Assistant Marketplace

On Home Assistant versions with Marketplace, add the repository as a custom
integration before catalog inclusion:

1. Open **Marketplace** and choose **Custom repositories** from its menu.
2. Add `https://github.com/ccamel/ha-v3x` with category **Integration**.
3. Find **V3X** in Marketplace and install it, then restart Home Assistant.

You can also open the repository in Marketplace using the official badge:

[![Open in Home Assistant Marketplace](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=ccamel&repository=ha-v3x&category=integration)

Home Assistant 2026.10 users can use HACS 2.0.5 or newer to add the custom
repository and install the integration instead.

### Manual installation

1. Obtain an accessible copy of this repository.
2. Copy its `custom_components/v3x` directory to
   `<config>/custom_components/v3x`, where `<config>` is your Home Assistant
   configuration directory. Create `custom_components` if necessary.
3. Restart Home Assistant.

Installing the files does not connect an account. Complete the configuration
below after restarting.

<!-- ha-marketplace:exclude-end -->

## Configuration

### Prerequisites

An existing V3X account with access to the
Profile API is required.

The service's interface and API documentation are available
in French only and require authentication.

### Generate an API key

1. Sign in to your V3X account.
2. Open **Réglages → Intégrations** (Settings → Integrations)
   at `/settings?tab=integrations`.
3. Locate **Clés API à droits limités** (Restricted API keys).
4. Create a dedicated API key with only the **Mon profil (lecture)**
   (My profile, read-only) permission enabled.
5. Copy the generated key and store it securely. It is displayed
   only once.

No additional permissions are required. You can revoke the key
at any time from your account settings.

### Find the API base URL

1. Sign in to your V3X account.
2. Open the community Wiki.
3. Navigate to **API de profil (lecture seule)** (`/wiki/api-profil`).
4. Locate the example request to the `/api/me` endpoint.
5. Copy the HTTPS base URL preceding `/api/me`.

Always verify the API base URL against the documentation available
within your authenticated account before providing your API key.

### Connect to Home Assistant

1. Open **Settings → Devices & services → Add integration**.
2. Search for **V3X**.
3. Enter the API key and the HTTPS API base URL obtained above.
4. Submit the configuration.

Repeat these steps to configure additional accounts.

To change polling, open the account's **Configure** options and choose an
interval from 5 to 1440 minutes. The default is 15 minutes. When the service
reports an expiration time for an active freeleech period, the integration
also requests a refresh at that time, subject to rate limits. Only a service
response changes the freeleech state.

To change the service URL or replace a key, choose **Reconfigure** from the
account's integration menu. Leave the key blank to keep it at the same address;
if the host, port or base path changes, enter a key for the new address. When
Home Assistant prompts for reauthentication, enter a replacement key for the
same account. Both flows preserve the account's entities, history and polling
settings; a key for a different account is rejected.

## Available entities

Each account appears as one device. Its entities refresh together and can be
used in dashboards and automations. Home Assistant records history and, for
eligible sensors, long-term statistics according to your recorder settings.

### Sharing and transfers

| Entity                                 | Description                                                                 | Unit                      |
| -------------------------------------- | --------------------------------------------------------------------------- | ------------------------- |
| Sharing ratio                          | Current ratio reported by the service.                                      | —                         |
| Uploads counted toward ratio           | Uploaded volume included in the ratio.                                      | Bytes (GiB by default)    |
| Downloads counted toward ratio         | Downloaded volume included in the ratio.                                    | Bytes (GiB by default)    |
| Actual downloads (including freeleech) | All downloaded volume, including freeleech.                                 | Bytes (GiB by default)    |
| Buffer                                 | Reported difference between counted uploads and downloads; may be negative. | Bytes (GiB by default)    |
| Seeding                                | Releases currently being seeded.                                            | Count                     |
| Leeching                               | Releases currently being downloaded.                                        | Count                     |
| Seed time                              | Cumulative seeding time.                                                    | Seconds (days by default) |

Accounted downloads count toward your ratio; actual downloads also include
freeleech traffic that does not count toward it.

### Progression and rewards

| Entity                | Description                           | Unit  |
| --------------------- | ------------------------------------- | ----- |
| Level                 | Current account level.                | —     |
| Experience            | Current experience.                   | XP    |
| Next level experience | Experience target for the next level. | XP    |
| Prestige              | Current prestige.                     | —     |
| Bonus points          | Current points balance.               | pts   |
| Bonus points per hour | Seeding reward rate.                  | pts/h |
| Freeleech tokens      | Available tokens.                     | Count |
| Remaining invites     | Available invitations.                | Count |

### Freeleech

| Entity                      | Description                                   | Unit      |
| --------------------------- | --------------------------------------------- | --------- |
| Freeleech                   | Effective freeleech reported for the account. | On/off    |
| Freeleech expiration        | End time reported for account freeleech.      | Timestamp |
| Global freeleech            | Site-wide freeleech status.                   | On/off    |
| Global freeleech expiration | End time reported for site-wide freeleech.    | Timestamp |

Effective freeleech reflects whether personal or global freeleech applies to
your account; global freeleech tracks the site-wide period separately. The
integration exposes the service's reported states rather than calculating
one from the other. An expiration can be **Unknown** if no end time is
reported, even while freeleech is active.

### Account health and restrictions

| Entity                  | Description                                                                  | Unit   |
| ----------------------- | ---------------------------------------------------------------------------- | ------ |
| Minimum ratio           | Minimum ratio set by the service.                                            | —      |
| Ratio warning threshold | Ratio warning threshold set by the service.                                  | —      |
| Ratio status            | Service assessment: Healthy (`ok`), Warning (`warn`) or Limited (`limited`). | —      |
| Active warnings         | Current account warnings.                                                    | Count  |
| Unresolved hit and runs | Current unresolved hit-and-run count.                                        | Count  |
| Hit and run limit       | Blocking threshold for hit and runs.                                         | Count  |
| Hit and run exemption   | Whether the account is exempt from hit-and-run restrictions.                 | On/off |

Ratio status is reported by the service, not calculated from the thresholds.
An unrecognized status is **Unknown**.

### Diagnostics

These diagnostic entities provide account context rather than activity
measurements; they are grouped under **Diagnostics** on the device page.

| Entity           | Description                                                                 | Unit      |
| ---------------- | --------------------------------------------------------------------------- | --------- |
| Role             | Account role reported by the service.                                       | —         |
| Account creation | Account creation time.                                                      | Timestamp |
| Last login       | Most recent login time, if reported.                                        | Timestamp |
| Last visit       | Most recent visit date, as the Paris calendar date reported by the service. | Date      |

A missing login or visit, a missing sharing ratio, or an unavailable next-level
experience value can appear as **Unknown**. At maximum level, the next-level
experience may be unknown.

## Privacy & Trust

The integration reads authenticated account information; it does not modify
your account. Home Assistant communicates directly with the configured
service and processes responses locally. The integration sends no telemetry
or analytics and does not collect data through third parties.

You can download diagnostics from the integration's menu in Home Assistant.
The integration's diagnostic data contains operational status, not API keys,
connection details, account details or profile values. Home Assistant may add
environment metadata to the download. Review both the file contents and the
filename before sharing them publicly.

## Troubleshooting

- **Authentication failed:** Check the API key and service URL; use the
  reauthentication prompt or **Reconfigure** to replace the key. The key must
  belong to the same account.
- **Cannot connect:** Check the HTTPS base URL, network access from Home
  Assistant and the service's availability and certificate.
- **Rate limited:** Wait for the service's retry period. Consider increasing
  the polling interval if this happens repeatedly; refreshes can be delayed.
- **Entities unavailable:** Check connectivity and Home Assistant logs for
  failed updates or invalid service responses. A successful refresh restores
  the entities. **Unknown** can instead mean the service did not provide a
  value, as described above.

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md) to contribute.

## Disclaimer

This is an independent, community-maintained project. It is not officially
affiliated with V3X or Home Assistant.

## License and acknowledgements

Licensed under the [MIT License](LICENSE). This project was bootstrapped from
[ludeeus/integration_blueprint](https://github.com/ludeeus/integration_blueprint);
see the license for upstream copyright attribution.
