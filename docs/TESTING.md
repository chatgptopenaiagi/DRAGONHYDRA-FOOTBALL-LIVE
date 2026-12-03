# Acceptance

Run python -m unittest discover -s tests -v from an installed development environment. The deterministic cases cover football filtering, provider errors, HTML drift, reconciliation, conflicting reports, market history, forecast sums, model absence, timezone boundaries, database reads/writes and task deduplication.

Live and packaging acceptance add a real acquisition, browser navigation with Playwright, source and odds inspection, clean wheel installation, portable EXE launch, isolated per-user installer verification and dedicated Android emulator startup. The checkout’s TEST-REPORT.json records which checks actually ran. Screenshots are actual renders. The SHA256SUMS.txt release asset validates downloads.

For the XAMPP integration, run `tools/check-web-contract.py` against the deployed URL with Playwright Chromium, then `tools/browser-check.py` with a new screenshot directory. The first check injects partial and malformed responses. The second uses the actual backend and Refresh button. Run `tests/xampp-integration.php` with the runtime Python and an existing SQLite state directory to exercise an isolated disposable MariaDB schema. Run `tools/check-xampp-fallback.py` for real PHP/PDO outage paths and `tools/check-windows.py` against the candidate package directory for portable, installer and offline acceptance.


For beta.4, run `node --test tests/cognitive.test.cjs tests/runtime.test.cjs` and `go test ./...`. The Windows package test uses bundled Chromium in an isolated installation. It runs a normal launch, verifies a separate source window, checks cookie isolation with a test marker, exercises renderer recovery and checks the SQLite and missing-Electron paths. The Android instrumentation opens the shared research workspaces both offline and with a desktop configured. Qwen and Codex availability are separately recorded. A protocol replay tests Codex streaming when the isolated desktop profile has no account.
