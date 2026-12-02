# Network and data boundaries

Football providers use fixed HTTPS endpoints. The public page scraper follows an allowlisted fixture link. Credential-bearing requests do not follow redirects or persist raw responses. Cache and evidence URLs omit authentication parameters. Source strings are escaped before rendering. Browser assets contain no third-party scripts.

The desktop API accepts loopback Host values and same-origin JSON writes with a custom header. XAMPP adds a loopback peer check. The optional companion requires explicit binding, TLS and a private bearer token, with a constrained snapshot and AI interface. The UI never accepts shell commands. Local inference uses structured messages and only an explicitly configured executable and GGUF. Keys must be supplied by the operator through runtime configuration.

Runtime logs, databases, raw captures, model paths, handoff files, local settings and signing material are excluded from Git and distribution. GitHub CI checks tracked inputs for credentials and private file types. Marketplace credentials and production signing keys are unnecessary for normal offline use.

