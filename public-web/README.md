# DHFL public web edition

Serve **only the `www/` directory** on an independent HTTPS host with PHP 8.1+, PDO and PDO SQLite. The visitor-facing match centre is at `/matches/`. The landing page at `/` lists verified desktop, Android and Python downloads. Use the actual released wheel for the separate scheduled acquisition worker.

1. Create a new private directory for `DHFL_PUBLIC_STATE` outside the document root. Give the web service write permission for its quota database and read access to the published fixture cache. Set environment variables through the service manager using `deployment/environment.example` as a reference. Configure PHP to log errors privately with `display_errors=Off`.
2. For SQLite, run `php server/import.php --init` to create a new public database. For MariaDB, create an empty database and separate reader and writer accounts. Set `DHFL_PUBLIC_DB_DRIVER=mysql` and the database host/name. Run the migration as the owner. Grant SELECT on `public_snapshot` to the web reader and INSERT/UPDATE/SELECT to the scheduled writer. Supply writer credentials only to the worker and reader credentials only to the web service. The service also uses SQLite for per-client rate limits in both modes.
3. Run `php deployment/configure.php` before serving files. It writes only the public API base URL. For another HTTPS origin, set `DHFL_PUBLIC_ALLOWED_ORIGINS` to the comma-separated frontend origins on the API service.
4. Install the released DHFL wheel in a dedicated Python 3.11+ environment. `python server/refresh.py --seed` imports the dated reference snapshot. `python server/refresh.py` acquires the configured sources in the private worker directory and publishes a bounded projection. Schedule the latter at your preferred interval. The default refresh lease is 900 seconds. Concurrent workers share a lease and provider-specific TTLs and cooldowns. Optional provider credentials belong exclusively in the worker environment, such as `DHFL_APISPORTS_KEY` when selecting `apisports`.
5. Check `GET /api/fixtures.php` and the match detail in `/matches/`. The reader displays the successful acquisition time, detected fixture and market changes, and each quote's observation time. A date shown as unavailable has no recorded value. Offline seed rows are marked cached.

| Classification | Interface | Operations |
| --- | --- | --- |
| PUBLIC_READ | GET/HEAD `/api/fixtures.php` | Read the published projection, with ETag support and up to 60 requests per client per minute by default. Client addresses come from the server connection. Behind a trusted proxy configure real-client addresses at the web server. |
| OWNER_ONLY | CLI `server/refresh.py`, `server/import.php`, schema migrations | Acquire, normalize and publish in a dedicated database. |
| INTERNAL_ONLY | Private acquisition state, logs and service configuration | Accessible to the operator through the host. |

Public visitors have no write routes. A read performs no provider requests. The projection contains fixture metadata, scores, source status, forecasts and observed prices. The public site has no Codex, Qwen, custom browser, runtime-management, filesystem or SQL administration interface. Use the application on your own device for optional AI and browser workspaces.

