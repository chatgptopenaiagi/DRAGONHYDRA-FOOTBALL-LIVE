# DRAGONHYDRA FOOTBALL LIVE

Browse today’s association football fixtures, live scores, tomorrow’s matches and the current month. Open a match to see its teams, competition, kickoff, source timestamps, observed bookmaker prices and DragonHydra’s pre-match probabilities and fair decimal odds.

![The local Match Centre with observed odds and source evidence](docs/screenshots/xampp-b2/match-centre.png)

## Living Runtime

The System page shows the active backend, SQLite cache, XAMPP services, network and optional AI. Windows can switch to a local cache while the Match Centre is open. Android uses the same Go runtime contract and can pair with a desktop over HTTPS. [Runtime guide](docs/LIVING-RUNTIME.md) · [System page screenshot](docs/screenshots/living-b3/runtime-system.png)

## Run it

- **Windows** — unpack the portable ZIP and open **DragonHydraFootballLive.exe**, or run the per-user setup. The desktop window opens the match centre and shows XAMPP health or starts its portable SQLite backend.
- **Android** — install the beta APK. It includes a dated fixture snapshot, direct ESPN refresh and an optional paired desktop connection. This beta uses an Android development signature.
- **Python** — install the wheel and run `dhfl refresh`, then `dhfl today`. The offline installation archive includes the wheel and timezone dependencies.
- **XAMPP** — browse the shared MariaDB fixture projection with SQLite evidence and offline fallback. [Local web instructions](docs/XAMPP.md)

Public sources work without an account. Other providers accept operator-configured credentials. Offline captures retain their timestamps. Score coverage and model availability vary by competition. Team-specific estimates require prior results. Qwen analysis runs on demand, and optional Codex review uses explicit request and response files.

[Release downloads](https://github.com/chatgptopenaiagi/DRAGONHYDRA-FOOTBALL-LIVE/releases) · [Sources](docs/SOURCES.md) · [Odds](docs/ODDS-ENGINE.md) · [AI](docs/AI-AGENTS.md) · [Acceptance](docs/TESTING.md) · [Limitations](docs/KNOWN-LIMITATIONS.md)


[XAMPP stabilization acceptance](docs/XAMPP-ACCEPTANCE.md) · [Initial beta acceptance](docs/BETA-ACCEPTANCE.md) · [Beta.2 download verification](releases/v0.1.0-beta.2/DELIVERY-RECEIPT.json) · [Android match view](docs/screenshots/android-match.png)
