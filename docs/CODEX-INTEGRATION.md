# Optional Codex review

Enable Codex in System and select Codex review on a fixture. DHFL detects the installed CLI, hashes the normalized snapshot and writes handoff/<task-id>.json in its data directory. Review that file in an explicitly selected Codex session. The application does not attach to a conversation or launch another Codex process.

Return a JSON file containing task, snapshot, actor-independent model identifier in model, text, limitations and optional stance (HOME, DRAW, AWAY, INSUFFICIENT or UNKNOWN). Use dhfl import-review FILE. The importer checks the task ID and snapshot, then records a separate interpretation. Compare AI on the fixture shows the reports. OPENAI_API_KEY presence is reported as credential status only. This release routes assistant work through the configured local endpoint or Codex handoff.

