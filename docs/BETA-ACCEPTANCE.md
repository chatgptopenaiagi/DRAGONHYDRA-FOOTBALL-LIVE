# DRAGONHYDRA FOOTBALL LIVE beta acceptance

The December 2, 2026 acceptance snapshot was taken at 15:15 UTC using the Europe/Vienna calendar. A fixture observed more than once contributes one fixture identity and may have multiple evidence and market records.

1. **Product root.** Independent DRAGONHYDRA-FOOTBALL-LIVE checkout. The local installation paths are recorded separately from the release.
2. **Donor.** DRAGONHYDRA-CORE-NEXT-LAB. Seven nested Git checkouts and the selected critical fingerprints matched before and after. The donor root has no Git worktree.
3. **Repository.** [chatgptopenaiagi/DRAGONHYDRA-FOOTBALL-LIVE](https://github.com/chatgptopenaiagi/DRAGONHYDRA-FOOTBALL-LIVE).
4. **Branches.** Development used feature/initial-football-live-platform. The accepted history was promoted to main.
5. **Commit.** The release tag resolves to f9511b6d550a3ecd0fe40ae4e69af91277d17786. The packaged runtime identifies build source 4f9b1b12d3c69f30e6bf6f2979f67dcba2d17ea4.
6. **Release.** [v0.1.0-beta.1 prerelease](https://github.com/chatgptopenaiagi/DRAGONHYDRA-FOOTBALL-LIVE/releases/tag/v0.1.0-beta.1).
7. **Reused donor engines.** OMNI football contracts, provider parsers, normalization, fingerprints, empirical league estimates, Elo and Poisson. The Android SDK and Windows installer recipes were adapted. The donor Tk resolver was required for the frozen GUI. [Source fingerprints](../SOURCE-MANIFEST.json)
8. **New modules.** Acquisition, transactional validation, identity reconciliation, current queries, market and model projections, task receipts, AI handoff and comparison, HTTP service, PHP bridge, desktop launcher and Android client.
9. **Database.** Product-owned SQLite with source captures, immutable revisions and quotes, identities, forecasts, AI analyses, task transitions, acquisition leases and settings. Integrity passed with zero foreign-key errors.
10. **Providers.** Eleven independent source configurations.
11. **Public scraper.** Football-Data.co.uk fixture page to a verified CSV link and validated column schema.
12. **APIs.** ESPN, OpenLigaDB, TheSportsDB, APIfootball.com, API-Sports, Highlightly, football-data.org, Sportmonks, AllSportsAPI and The Odds API. [Provider manifest](../PROVIDER-MANIFEST.json)
13. **Verified connections.** ESPN, Football-Data.co.uk and OpenLigaDB supplied fixture observations. The documented TheSportsDB endpoint returned zero soccer rows in this run.
14. **Credentials.** APIfootball.com, API-Sports, Highlightly, football-data.org, Sportmonks, AllSportsAPI and The Odds API reported AUTH_REQUIRED.
15. **Blocked sources.** No production adapter reported BLOCKED in the final sample. An earlier TheSportsDB demo-route probe returned HTTP 403.
16. **Fixtures.** 1,928 distinct fixture IDs across acquisition scope, which includes the OpenLigaDB season feed.
17. **Countries.** The month covered 36 identified countries. Country was unresolved for 259 fixture rows, including international competitions.
18. **Competitions.** 96 in the current-month view.
19. **Teams.** 1,113 distinct displayed names that month. The full store held 1,583 provider/competition-scoped team IDs.
20. **Current calendar.** 56 today, 58 tomorrow, 555 in the next seven days, 1,648 in December.
21. **Live observations.** Zero in-play reports in the acceptance sample. The live view’s freshness and score transitions passed controlled tests.
22. **Odds.** 761 stored bookmaker snapshots. 441 monthly fixtures had observed prices. Chelsea–Crystal Palace included DraftKings, Bet365, Betfred, Paddy Power and bwin.
23. **Models.** League frequency, venue-conditioned Poisson, Elo, regularized Poisson GLM, fitted Dixon–Coles, ensemble and optional Monte Carlo. The model pack used 1,525 completed matches across 11 competitions. It produced 500 eligible monthly fixture forecasts.
24. **AI architecture.** Loopback inference or a separately configured, app-owned GGUF process. Snapshot hashes and deltas bind interpretations to evidence.
25. **Qwen 4B.** Quick route implemented. A usable local 4B model was unavailable in the checked installations.
26. **Qwen 30B.** A local 30B model completed a deep fixture interpretation. The owned inference process was released afterward.
27. **Codex.** Installed CLI detected. The app produced a snapshot-bound request file. Automated tests verified response import and mismatched-snapshot rejection. An independent Codex review was outside the single-session execution.
28. **Agents.** The bounded task store journals state changes and hashes. Acquisition, analysis, review import and deduplication were exercised. Validation and pricing are deterministic stages.
29. **Windows.** Isolated portable launch acquired 34 captures. Browser checks and clean shutdown passed. The per-user setup installed executable bytes matching the portable, and the isolated test registration was removed.
30. **Android.** Universal Java/Dex APK, minimum API 26, target 35. Android development signature, v2 and v3 verified. The x86_64 emulator installed, launched, refreshed ESPN, searched and rendered real prices and forecasts. Physical-device execution and paired desktop TLS were untested. [Android match screenshot](screenshots/android-match.png)
31. **Python.** Clean wheel installation acquired 39 source rows and returned 14 local-day rows through the CLI. JSON, import, fixture detail and fair odds passed. An independent offline installation displayed 1,648 explicitly stale monthly fixtures.
32. **XAMPP.** Local bridge served the independently installed wheel. Browser checks passed for fixtures, navigation, search, odds, source evidence, AI status and mobile width. [Match centre screenshot](screenshots/match-centre.png)
33. **Tests.** Fifteen automated contract tests, Windows GitHub Actions on Python 3.11 and 3.13, and the platform checks above passed. [Test report](../TEST-REPORT.json)
34. **Failures.** Fixed the initial Windows Tk omission, Android navigation occlusion, phase-name mapping and bookmaker identification. Eight conflicting team-ID observations remained quarantined.
35. **Artifact sizes.** Launcher EXE 13,647,776 bytes. Setup 24,587,677. Portable ZIP 13,312,512. APK 271,262. Wheel 301,733. Source distribution 287,925. Python offline ZIP 552,290. Complete offline ZIP 15,076,490. [Package manifest](../PACKAGE-MANIFEST.json)
36. **SHA-256.** Local package checks, archive CRCs, nested offline-pack identities and downloaded checksums passed. [Checksums](../SHA256SUMS.txt)
37. **Upload.** Published seven distributions, four JSON manifests or reports, and the checksum list.
38. **Public download.** All 12 assets, totaling 54,402,424 bytes, matched local byte lengths and SHA-256 after anonymous HTTPS download. [Delivery receipt](../DELIVERY-RECEIPT.json)
39. **Limitations.** Coverage varies by source. Seven paid integrations lacked credentials. Forecasts are pre-match. Inference RAM/VRAM attribution and physical Android testing remain unverified. Optional news, weather, injury and lineup enrichment is inactive. [Known limitations](KNOWN-LIMITATIONS.md)
40. **Next action.** Open the local match centre or Windows launcher, select Today and open a fixture. For a new identity revision, inspect the eight quarantined observations and obtain provider-backed aliases before replay.
