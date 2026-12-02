# DRAGONHYDRA FOOTBALL LIVE

Browse today’s association football fixtures, live scores, tomorrow’s matches and the current month. Open a match to see its teams, competition, kickoff, source timestamps, observed bookmaker prices and DragonHydra’s pre-match probabilities and fair decimal odds.

![The local match centre with real fixtures and a selected match](docs/screenshots/match-centre.png)

## Run it

- **Windows** — unpack the portable ZIP and open **DragonHydraFootballLive.exe**, or run the per-user setup. The desktop window opens the match centre and owns the local backend.
- **Android** — install the beta APK. It includes a dated fixture snapshot, direct ESPN refresh and an optional paired desktop connection. This beta uses an Android development signature.
- **Python** — install the wheel and run `dhfl refresh`, then `dhfl today`. The offline installation archive includes the wheel and timezone dependencies.
- **XAMPP** — use the local bridge to browse the same SQLite fixture store. [Local web instructions](docs/XAMPP.md)

Public sources work without an account. Other providers accept operator-configured credentials. Offline captures retain their timestamps. Score coverage and model availability vary by competition. Team-specific estimates require prior results. Qwen analysis runs on demand, and optional Codex review uses explicit request and response files.

[Release downloads](https://github.com/chatgptopenaiagi/DRAGONHYDRA-FOOTBALL-LIVE/releases) · [Sources](docs/SOURCES.md) · [Odds](docs/ODDS-ENGINE.md) · [AI](docs/AI-AGENTS.md) · [Acceptance](docs/TESTING.md) · [Limitations](docs/KNOWN-LIMITATIONS.md)


[Beta acceptance report](docs/BETA-ACCEPTANCE.md) · [Public download verification](DELIVERY-RECEIPT.json) · [Android match view](docs/screenshots/android-match.png)
