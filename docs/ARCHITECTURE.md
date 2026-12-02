# Architecture

The application packages a football-only slice of the DragonHydra donor. HYDRA acquisition calls fixed provider contracts. A MEDUSA validation transaction checks sport, participant identity, competition, clock offsets, regulation score structure and price triples. Accepted observations enter SQLite. Invalid candidates roll back to a savepoint and emit a quarantine reason. A separate log records acquisition outcomes.

The OMNI donor supplies the provider classes, football record contracts, clock parser, content fingerprints, league-frequency estimator, Elo ratings and independent Poisson kernel. The product supplies current-time acquisition, entity reconciliation, the SQLite schema, forecast composition, UI, app-owned queue and mobile transport. The adapter dependencies and relative source fingerprints are in SOURCE-MANIFEST.json and engineering/donor-inventory.json.

The Windows and XAMPP clients share the Python service layer and HTML interface. Android uses the same interface, a bounded native bridge and either a desktop projection or a local mobile cache. The APK build and per-user setup reuse reviewed donor packaging code. The historical Joomla administration bridge, SQL Server control surface, mixed-sport views and virtual logistics datasets have no role in the football runtime.

SQLite indexes the kickoff and competition/team pairing. Each revision links to the capture hash, URL and clocks. A dedicated market table retains quotes by capture. Forecasts and AI interpretations have separate storage. Source observations can be replayed after parser changes using the original bytes and retrieval times. No permanent service installation is required.

