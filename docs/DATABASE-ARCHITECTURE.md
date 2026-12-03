# Football data ownership

```mermaid
flowchart TD
    Sources[Internet football sources] --> Hydra[HYDRA acquisition]
    Hydra --> Validation[Identity and observation validation]
    Validation --> SQLite[(SQLite evidence and portable cache)]
    SQLite --> Projection[Current fixture projection]
    Projection --> Maria[(MariaDB operational state)]
    Maria --> PHP[PHP API]
    PHP --> Apache[Apache]
    Apache --> UI[Match Centre]
    SQLite --> Portable[Standalone Python and portable Windows]
```

| Records | Owner | Consumers and conflict rule |
|---|---|---|
| Captures, revisions, market snapshots, identities, provenance, forecast snapshots, analysis and task receipts | SQLite football engines | Python validates before writing. Historical source disagreements travel with each fixture. |
| Current fixtures, competition index, provider health and snapshot metadata | Derived MariaDB projection | The PHP writer reads the engine snapshot. Other consumers read committed rows. An older generation cannot replace a newer one. |
| Shared web settings | MariaDB | The first projection seeds settings from the selected portable installation. Subsequent web edits validate in the engine and commit centrally. HTTP workers receive the current values for that request. |
| Portable settings and mobile preferences | Respective portable installation | CLI/standalone writes affect the selected local installation. Android uses its own app-private state. |

A projection contains the SQLite source IDs, capture hashes and retrieval timestamps, together with its generation timestamp and schema version. Fixture payload fingerprints include competition identity and kickoff. A single MariaDB advisory lock serializes snapshot production and settings changes. An InnoDB transaction applies changed fixtures, removes fixtures outside the current projection, and publishes matching provider status and metadata. A repeatable transaction reads the set. A failure rolls back the whole write. Database migrations run under a separate provisioning identity.

HTTP reads reuse a projection for up to 30 seconds. Refresh and settings changes republish immediately. The SQLite writer lease remains authoritative for source work, including concurrent PHP and Python processes. If the operational database goes offline, PHP reads SQLite using the installation’s portable settings. On recovery the next projection regenerates current rows from the evidence store. Shared settings survive that rebuild.

The SQLite database retains its existing application tables and WAL mode. `PRAGMA user_version` is zero in the original schema. The System page also reports SQLite’s schema cookie and the explicit MariaDB migration version. Copy a live SQLite database with its online backup API. Save the private MariaDB configuration and operational settings using the workstation’s normal protected backup procedure.
