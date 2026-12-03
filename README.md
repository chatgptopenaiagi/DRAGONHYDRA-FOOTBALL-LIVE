# DRAGONHYDRA FOOTBALL LIVE

Global football fixtures and current-match intelligence for **Windows, Android and Python**. Open a match to compare observed bookmaker prices with DragonHydra’s calculated probabilities and fair decimal odds. The portable editions carry dated offline fixtures. Qwen analysis and Codex review are optional and use your own configuration.

[Download the public prerelease](https://github.com/chatgptopenaiagi/DRAGONHYDRA-FOOTBALL-LIVE/releases/tag/v0.1.0-beta.5) · [Download matrix](https://chatgptopenaiagi.github.io/DRAGONHYDRA-FOOTBALL-LIVE/#downloads) · [Public delivery receipt](releases/v0.1.0-beta.5/PUBLIC-DELIVERY-RECEIPT.json) · [Public web deployment guide](public-web/README.md)

![Real Windows Match Centre showing a fixture, forecast and quoted market prices](public-web/www/assets/match-centre.png)

## Downloads and installation

| Platform | Package | Quick start |
| --- | --- | --- |
| Windows x64 | [Setup EXE](https://github.com/chatgptopenaiagi/DRAGONHYDRA-FOOTBALL-LIVE/releases/download/v0.1.0-beta.5/DRAGONHYDRA-Football-Live-0.1.0-beta.5-windows-x64-setup.exe) · [Portable ZIP](https://github.com/chatgptopenaiagi/DRAGONHYDRA-FOOTBALL-LIVE/releases/download/v0.1.0-beta.5/DRAGONHYDRA-Football-Live-0.1.0-beta.5-windows-x64-portable.zip) | Run setup or extract the entire ZIP and open DragonHydraFootballLive.exe. Windows builds are unsigned. |
| Android | [Development-signed APK](https://github.com/chatgptopenaiagi/DRAGONHYDRA-FOOTBALL-LIVE/releases/download/v0.1.0-beta.5/DRAGONHYDRA-Football-Live-0.1.0-beta.5-android-complete.apk) | Allow installation from your chosen download source. APK acceptance uses an emulator. |
| Python 3.11+ | [Wheel](https://github.com/chatgptopenaiagi/DRAGONHYDRA-FOOTBALL-LIVE/releases/download/v0.1.0-beta.5/dragonhydra_football_live-0.1.0b5-py3-none-any.whl) · [Source distribution](https://github.com/chatgptopenaiagi/DRAGONHYDRA-FOOTBALL-LIVE/releases/download/v0.1.0-beta.5/dragonhydra_football_live-0.1.0b5.tar.gz) · [Offline ZIP](https://github.com/chatgptopenaiagi/DRAGONHYDRA-FOOTBALL-LIVE/releases/download/v0.1.0-beta.5/DRAGONHYDRA-Football-Live-0.1.0-beta.5-python-offline.zip) | Install the wheel with pip. From the extracted offline ZIP run `python -m pip install --no-index --find-links wheels dragonhydra-football-live`. |
| Offline collection | [Complete pack](https://github.com/chatgptopenaiagi/DRAGONHYDRA-FOOTBALL-LIVE/releases/download/v0.1.0-beta.5/DRAGONHYDRA-Football-Live-0.1.0-beta.5-complete-offline-pack.zip) | Includes the portable application, APK, Python offline installer and public reference data. |
| Public hosting | [Independent web bundle](https://github.com/chatgptopenaiagi/DRAGONHYDRA-FOOTBALL-LIVE/releases/download/v0.1.0-beta.5/DRAGONHYDRA-Football-Live-0.1.0-beta.5-public-web.zip) | Serve its www directory on your own HTTPS host and schedule its private acquisition worker. |
| Verification | [SHA256SUMS](https://github.com/chatgptopenaiagi/DRAGONHYDRA-FOOTBALL-LIVE/releases/download/v0.1.0-beta.5/SHA256SUMS.txt) · [Package manifest](https://github.com/chatgptopenaiagi/DRAGONHYDRA-FOOTBALL-LIVE/releases/download/v0.1.0-beta.5/PACKAGE-MANIFEST.json) · [Test report](https://github.com/chatgptopenaiagi/DRAGONHYDRA-FOOTBALL-LIVE/releases/download/v0.1.0-beta.5/TEST-REPORT.json) | On Windows use `Get-FileHash -Algorithm SHA256 <file>` and compare the digest for that filename. |

Run `dhfl today` to read the available fixtures and `dhfl refresh` for provider acquisition. Use `dhfl --help` to inspect fixture, probability and JSON commands.

## Freshness and public access

Each refresh reports outbound HTTP requests, committed provider responses, materially changed fixtures, and changed prices separately. Cache hits and failed requests preserve the last successful acquisition time. The match and market views keep their own observation clocks. An unchanged undated quote retains its previous observation. LIVE requires a recent live score observation. FRESH and RECENT describe observation age. STALE and CACHED mark older or offline evidence. Coverage, provider quotas, source access and timezone affect the matches and prices you see.

The public web reader serves a cached football projection. Only the private scheduled worker acquires provider data. The public document root contains the reader and a rate-limited read API. Owner credentials, the XAMPP database and AI processes stay on their own systems. The standalone product supports a user-configured Qwen endpoint and optional local Codex. Browser Intelligence provides ten source slots and one custom slot on supported clients. The public reader exposes source status only.

## Cognitive Browser Intelligence

Windows opens the Match Centre in bundled Chromium. Under **Browser intelligence**, open a football site in its own window or configure a JSON API. Select a match in **AI workspace** to compare evidence, request Qwen analysis, or connect an optional local Codex reviewer. Android shows source observations through its system WebView. [Workspace guide](docs/COGNITIVE-BROWSER.md)

## Living Runtime

The System page shows the active backend, SQLite cache, XAMPP services, network and optional AI. Windows can switch to a local cache while the Match Centre is open. Android uses the same Go runtime contract and can pair with a desktop over HTTPS. [Runtime guide](docs/LIVING-RUNTIME.md) · [System page screenshot](docs/screenshots/living-b3/runtime-system.png)

## Run it

- **Windows** — unpack the portable ZIP and open **DragonHydraFootballLive.exe**, or run the per-user setup. The desktop window opens the match centre and shows XAMPP health or starts its portable SQLite backend.
- **Android** — install the beta APK. It includes a dated fixture snapshot, direct ESPN refresh and an optional paired desktop connection. This beta uses an Android development signature.
- **Python** — install the wheel and run `dhfl refresh`, then `dhfl today`. The offline installation archive includes the wheel and timezone dependencies.
- **XAMPP** — browse the shared MariaDB fixture projection with SQLite evidence and offline fallback. [Local web instructions](docs/XAMPP.md)

Public sources work without an account. Other providers accept operator-configured credentials. Offline captures retain their timestamps. Score coverage and model availability vary by competition. Team-specific estimates require prior results. Qwen analysis runs on demand, and desktop Codex review uses a local app-server session. Python retains its file-based review workflow.

[Release downloads](https://github.com/chatgptopenaiagi/DRAGONHYDRA-FOOTBALL-LIVE/releases) · [Sources](docs/SOURCES.md) · [Odds](docs/ODDS-ENGINE.md) · [AI](docs/AI-AGENTS.md) · [Acceptance](docs/TESTING.md) · [Limitations](docs/KNOWN-LIMITATIONS.md)


[XAMPP stabilization acceptance](docs/XAMPP-ACCEPTANCE.md) · [Initial beta acceptance](docs/BETA-ACCEPTANCE.md) · [Beta.2 download verification](releases/v0.1.0-beta.2/DELIVERY-RECEIPT.json) · [Android match view](docs/screenshots/android-match.png)
