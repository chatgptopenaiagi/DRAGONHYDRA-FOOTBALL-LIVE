# Go runtime contract

The module is rooted at `go.mod`. Platform-neutral evaluation, transition history, recovery decisions and bounded backoff live in `native/living`. `RUNTIME-MANIFEST.json` is embedded at build time. The Windows command checks its version and dependency graph on entry. The Android binding uses the same evaluator.

## JSON v1

A full message has `schema_version: 1`, `kind: "snapshot"`, platform, installation, mode, health, fallback, revision, last_change, next_action and a components object keyed by ID. Each component contains component_id, platform, status, reason_code, details, dependencies and observed_at. last_success is present after a successful observation. Status values are READY, STARTING, DEGRADED, OFFLINE, STALE, BLOCKED, FAILED, UNKNOWN and NOT_REQUIRED.

A delta carries the same top-level operating state, `kind: "delta"`, a base revision in `from`, changed component records and a list of semantic events. A read with the current revision returns an empty component map. Timestamps alone do not advance the revision. A reader encountering a skipped revision or incompatible shape requests a full snapshot. The UI starts with safe defaults while waiting for its first response.

Windows uses JSON on stdout. Verbs are `diagnose`, `start`, `verify`, `repair`, `sample` and `watch`. Add `--paths` to include local discovery paths in a diagnostic, `--since N` to request a delta, or `--offline` to evaluate cache mode. Watch accepts bounded `check` and `quit` lines on stdin and exits on EOF. The desktop keeps the pipe open only during its session. Python exposes `LivingRuntime.request()` in `dragonhydra_football_live.living` and `dhfl runtime diagnose`. Ordinary Python fixture reads and calculations work without Go or XAMPP.

State receipts live under the selected private state directory. A Windows file lock serializes updates, which replace the receipt atomically. Transition logs rotate at 256 KiB with one previous file. Short-lived samples reuse observations for 25 seconds. The session monitor normally samples after 30 seconds and backs off to four minutes after repeated degraded or failed observations. The web controller checks while visible and reacts to browser connectivity changes.

Run `go test ./...` and `node --test tests/runtime.test.cjs` from the checkout. Build the native deliverables using `tools/build-living.ps1`. The Android build also needs the pinned x/mobile tools, SDK, NDK and JDK. The Android build uses a private, temporary file-based Go module proxy and a content-derived module version. This keeps the checkout location out of Go build metadata. Both platforms trim paths and omit debug symbols. A separate release AAR contains the Android binding.
