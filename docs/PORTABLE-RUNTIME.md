# Windows installation and relocation

Unpack the entire portable directory. Keep DragonHydraFootballLive.exe, dhfl-runtime.exe and RUNTIME-MANIFEST.json together. The launcher resolves its helper relative to its executable. The installer verifies all three against its package manifest. The installed layout has INSTALLATION.json and uses the ordinary per-user data directory. The portable launcher defaults to a state subdirectory beside the executable. Set DHFL_HOME for read-only media or a separate writable volume.

The desktop gateway opens on an ephemeral loopback port. Its private child process only emits JSON. Changing XAMPP availability updates future snapshot reads without changing the browser address. A failed write is reported to the user. The gateway does not replay an ambiguous POST against a different backend.

For a Python installation set DHFL_RUNTIME_EXE to the distributed helper if native diagnostics are desired. The wheel remains platform-independent. Missing native support is reported as UNKNOWN. Optional operator configuration lives in living.json under DHFL_HOME. An example configuration is:

```json
{"xampp":"backend","http_port":8088,"sql_port":3307,"start_dhfl_services":false}
```

Relative backend roots resolve against the application directory. DHFL_XAMPP_ROOT, DHFL_APACHE_PORT and DHFL_DB_PORT override local configuration. A backend subdirectory with the appropriate Apache layout selects PORTABLE_BACKEND when its PHP contract is verified. A separate portable XAMPP server pack is operator-supplied. The application packages contain the runtime and fixture cache.
