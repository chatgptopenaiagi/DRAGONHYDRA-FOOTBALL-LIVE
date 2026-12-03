# XAMPP Match Centre

Open [the local Match Centre](http://localhost/dragonhydra-football-live/). Apache serves the fixture list, scripts and styles. The same-origin PHP bridge reads the MariaDB operational projection and runs the installed football engines for acquisition, analysis and projection updates. Open **System** to see PHP, database availability and schema versions, refresh timing and AI status. Open **Sources** for each provider’s last successful acquisition and access state.

## Configure a workstation

Use PowerShell 7, an existing XAMPP installation with PHP 8.1 or later, PDO MySQL, PDO SQLite, and a local MariaDB server. The dedicated SQLite3 PHP extension is optional. The Windows desktop and Python library can run from SQLite independently.

1. Install the wheel and timezone dependencies in a dedicated virtual environment. Choose a private directory outside htdocs for `DHFL_HOME`. For an existing installation, select its existing football state. On a new installation run the installed `dhfl refresh` once to initialize the evidence store.
2. Create a private directory outside htdocs for the MariaDB connection file. Grant access to the installing administrator and the account running Apache. The Windows deployment default is the `DragonHydraFootballLive/private` subdirectory of ProgramData. Restrict its ACL **before** provisioning.
3. Run the local provisioner with the administrative access already configured for the database. It targets the loopback server, creates the isolated database and local application identity and applies idempotent migrations. The CLI accepts optional environment variables `DHFL_DB_PORT`, `DHFL_DB_ADMIN` and `DHFL_DB_ADMIN_PASSWORD`. Supply sensitive values through the operator’s private environment. The generated application credential stays in the private directory. An existing account with a missing connection file requires the original private file or a reviewed account recovery.
4. Deploy into the existing product-owned Apache directory. The script accepts an alternate private connection-file path with `-OperationalConfig`. Example using operator-supplied paths:

```powershell
& "$XamppRoot/php/php.exe" tools/configure-xampp-db.php $PrivateDirectory
& ./tools/deploy-xampp.ps1 -DocumentRoot "$XamppRoot/htdocs" -Python $RuntimePython -State $FootballState -OperationalConfig "$PrivateDirectory/operational.json"
```

The default local HTTP and SQL ports are 80 and 3306. Set `DHFL_XAMPP_ROOT` or `DHFL_APACHE_PORT` when the desktop needs a different installation or HTTP port. The launcher probes the product bootstrap on loopback with an eight-second timeout. It opens the existing XAMPP site when available. If the probe fails it starts an application-owned loopback server and displays a portable-cache diagnostic. `DHFL_HOME` selects that portable store. Its existing evidence or packaged dated seed remains browsable. The desktop owns only its portable server and its own inference processes. Start or stop shared Apache and MariaDB through their existing XAMPP controls. Closing the desktop leaves shared services available to other applications.

## HTTP contract

`GET bridge.php` returns schema version 1, UTC server time, readiness, settings, backend health, calendar counts, fixtures, providers, AI and task status. `?view=status` omits the fixture array for health probes. Additional views are `today`, `tomorrow`, `week`, `month`, `live`, `providers`, `settings`, and `fixture`, `market` or `forecast` with `id`. Calendar boundaries follow the configured timezone. The established refresh default is 300 seconds. Valid settings persist integer values from 180 through 86400.

Mutations use JSON POST with a named operation and the `X-DHFL-Action: 1` header. The bridge checks the peer, Host and Origin, limits the body to 8 KiB and passes JSON to a fixed isolated Python command. MariaDB runs parameterized queries over loopback. Its web identity has database-scoped DML privileges. The parent database server retains its operator-managed listener and firewall policy. API responses disable caching, omit credentials and use ordinary HTTP errors for failed actions. Joomla and shared Apache configuration are outside the deployment.

## Failure and recovery

| Condition | User-visible behavior |
|---|---|
| MariaDB unavailable | PHP uses the SQLite evidence cache, labels fixtures stale, clears Live and declines shared writes. |
| SQLite unavailable | PHP can read the last committed MariaDB projection. Refresh and analysis report the unavailable evidence store. |
| Both databases unavailable | The bootstrap returns degraded health, default settings and empty fixture lists. |
| Apache or PHP unavailable | Windows opens its portable backend with a diagnostic. Restore the shared components and reopen the launcher to use them. |
| Missing settings or malformed response | The page remains navigable with initial defaults. A failed reload keeps the last usable fixture snapshot and labels it cached. |
| Blocked provider | Existing cooldown and request-cache rules apply. Source health and the original acquisition timestamp remain visible. |

The Refresh button disables itself during the request. The existing SQLite lease and task journal serialize acquisition across clients. Responses report available acquisition counts and duration. A repeated request may return a previous task receipt. A completed refresh can acquire zero new observations while provider caches or cooldowns are active.
