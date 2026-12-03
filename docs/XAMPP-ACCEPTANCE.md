# XAMPP stabilization acceptance

On December 3, 2026 the deployed Match Centre rendered **58 Today fixtures** in Europe/Vienna. The same snapshot contained 62 tomorrow, 543 in the next seven days, 1,648 in December and zero verified live fixtures. The most recent successful acquisition completed at **06:22:54.923553 UTC**. That morning SQLite recorded 298 OpenLigaDB fixture revisions and 39 Football-Data.co.uk revisions. The final manual Refresh reused cached source results and added zero fixture revisions and zero market snapshots. ESPN was blocked, and seven providers required credentials.

![Today fixtures with observed market and source evidence](screenshots/xampp-b2/match-centre.png)

## Regression and contract

The unmodified browser rendered a valid bridge snapshot. Replaying HTTP 200 with an empty JSON object reproduced the reported TypeError at `app.js:59:249`. The call was `load() → data() → S = response → S.settings.refresh_interval`. The original failing response was unavailable. The established Python default and the observed production interval were both 300 seconds.

The corrected deployed page passed first render with the response held pending, twelve complete or partial settings payloads, an invalid snapshot envelope, malformed action JSON and a refresh timeout. Search, Today, Tomorrow, week, month, Live, match detail, observed odds, fair odds, provenance, providers, AI, backend status and mobile layout passed against the normal URL. The final Chromium run recorded zero page exceptions and zero console errors. A central settings write persisted and invalid input returned HTTP 422.

![System backend status](screenshots/xampp-b2/backend.png)

## Storage and clients

- Apache 2.4.65, PHP 8.5.12 and MariaDB 10.11.16 served the production URL. PDO MySQL and PDO SQLite were loaded. The local application identity was scoped to loopback and its generated secret was absent from the returned snapshot.
- SQLite integrity returned `ok`; the foreign-key check returned zero rows. A disposable MariaDB schema passed migration replay, Unicode, deterministic projection, old-generation rejection, rollback and central settings persistence. HTTP outage probes returned 1,648 stale rows with either database unavailable and zero rows with both unavailable. Live was zero in every degraded case.
- The isolated Windows portable and per-user installer each opened the shared backend, displayed fixtures, refreshed and opened match detail. Both closed cleanly. With the configured Apache port unavailable, the portable launcher served 1,648 stale cache entries on its own loopback port.
- A fresh Python environment installed the candidate wheel from local files and ran outside the source tree. Import, Today retrieval, fixture detail, CLI JSON and fair odds passed.
- The development-signed Android APK installed on the dedicated x86_64 emulator, cold-started, rendered 58 cached fixtures, navigated to 62 tomorrow and opened forecast and observed market sections. Its direct source reported temporarily unavailable. Physical-device execution and paired desktop TLS were outside the verified run. [Android screenshot](screenshots/xampp-b2/android.png)
- The Python regression suite passed all 17 tests. The original release packages and screenshots retained their checkpoint SHA-256 values.
