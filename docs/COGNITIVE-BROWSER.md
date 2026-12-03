# Cognitive Browser Intelligence

## Windows and XAMPP

Launch the installed application or the extracted portable executable. Its Go runtime checks the configured XAMPP installation. The bundled Electron window opens the local Match Centre when the MariaDB projection and PHP bridge are ready. During an outage it opens the application-owned loopback gateway and reads the portable SQLite cache. The same window can return to XAMPP when it recovers. Cached fixtures retain their source timestamps. Chromium, the Go helper and the private gateway have the desktop application's lifetime.

## Source workspaces

Open **Browser intelligence**, choose WEB01 through WEB10 and select **Open isolated browser**. Each configured website has a separate in-memory Chromium session. Reopening a slot focuses its window. Closing the application discards the web sessions. The backend retains only the latest bounded observation and its change from the previous content. The complete page, browser history and cookies are outside this record.

The public browser allows the configured HTTPS origin. Third-party embeds, redirects to another domain and sites requiring additional hosts can be unavailable. An access challenge is reported as blocked. A page title can be available even when a site supplies no structured football fields. The extractor accepts a small set of fields from SportsEvent metadata. The fixture comparison shows their provider, timestamp and freshness alongside DragonHydra evidence. A workspace observation does not update a validated score or bookmaker price.

Open **Custom source / API → Configure source** for a JSON service. Enable the slot, choose API and specify its public HTTPS endpoint. GET and POST are supported. The request has no arbitrary body. Headers and query parameters in the form are public metadata. For example, an array response containing a team1 object can use the mapping `{"home":"0.team1.teamName","away":"0.team2.teamName","kickoff":"0.matchDateTimeUTC"}`. Choose **Fetch mapped fields** to acquire an observation. The interval sets freshness and the minimum delay between requests.

For an authenticated custom API, configure `DHFL_CUSTOM11_SECRET` and `DHFL_CUSTOM11_HOST` in the private backend process environment. Use the exact API hostname. Bearer authentication uses the Authorization header. API key authentication uses X-API-Key. Never enter a credential in the source URL, query editor or public headers. The backend pins a validated public address for each request, verifies TLS and rejects redirects. The renderer receives source status and the permitted mapped fields.

![Browser intelligence in the Windows package](screenshots/cognitive-b4/workspaces.png)

## Fixture review

Select a fixture in **AI workspace**. Explain and Ask for evidence use deterministic data. Analyze requests Qwen Quick. Research need requests Qwen Deep. Compare lists stored interpretations with their actor and model. Missing market prices stay unavailable. Source disagreements and model prose remain visible as separate evidence and interpretation.

Connect Codex opens an optional local app-server over stdio. Challenge submits the selected fixture's bounded evidence to an ephemeral read-only thread. Replies stream into the panel. It displays connection, thread, progress, approval status and final text. Interrupt stops the active turn. There is no engineering execution interface in the sports panel. The separate profile is the codex-profile folder under the desktop Chromium user data directory. An operator may configure an account there using the local Codex sign-in flow or supply a supported credential privately to the desktop process. AUTH_REQUIRED means the profile needs authentication. No account is required to browse fixtures.

The acceptance screenshot includes a concrete disagreement. For Leyton Orient and Peterboro, DragonHydra ordered the probabilities as home 54.8%, draw 25.5% and away 19.6%. Qwen transposed the last two labels in its explanation. The displayed forecast keeps its original values. Read the labeled H / D / A figures when using the forecast.

![A Qwen interpretation alongside the source forecast and Codex connection state](screenshots/cognitive-b4/ai-workspace.png)

## Interfaces and platforms

The versioned PHP resources are listed in [OpenAPI 3.1](../xampp/api/v1/openapi.json). With the default XAMPP deployment the document is served at `/dragonhydra-football-live/api/v1/openapi.json`. The events endpoint sends bounded runtime changes and supports Last-Event-ID. Health includes the browser's version, renderer health, active window count and cognitive subsystem availability. A browser-health report expires if the desktop stops reporting.

The desktop preload serves the trusted top-level Match Centre only. External windows use a sandbox, context isolation, web security and a separate network partition with no preload. They cannot open additional windows, initiate downloads or request device access. Background observation does not start AI inference.

The XAMPP browser UI can configure sources and read observations. Isolated native windows and streamed Codex interaction use the packaged Windows shell. Android uses its system WebView and the shared workspace UI. It reads source observations over an authenticated desktop connection or from its last cache. The Python distribution operates independently of Electron.
