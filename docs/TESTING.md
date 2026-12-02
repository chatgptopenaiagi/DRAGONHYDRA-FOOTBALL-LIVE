# Acceptance

Run python -m unittest discover -s tests -v from an installed development environment. The deterministic cases cover football filtering, provider errors, HTML drift, reconciliation, conflicting reports, market history, forecast sums, model absence, timezone boundaries, database reads/writes and task deduplication.

Live and packaging acceptance add a real acquisition, browser navigation with Playwright, source and odds inspection, clean wheel installation, portable EXE launch, isolated per-user installer verification and dedicated Android emulator startup. The checkout’s TEST-REPORT.json records which checks actually ran. Screenshots are actual renders. The SHA256SUMS.txt release asset validates downloads.

