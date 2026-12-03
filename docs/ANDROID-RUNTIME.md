# Android runtime and pairing

MatchCentre starts its private SQLite cache and observes OS connectivity before opening its WebView. The Java adapter supplies bounded observations to the Go Mobile AAR. The APK contains its Java binding and the Android native libraries for arm64-v8a, armeabi-v7a, x86 and x86_64. The shared JavaScript controller receives the same JSON schema as Windows. The native library runs in the Activity process.

SQLite stores a compressed fixture snapshot in ordered chunks inside a single transaction. Existing installations import their previous JSON cache; a fresh installation starts with the dated seed. Cached fixtures retain their provenance and stale labels. Runtime checkpoints survive Activity restarts in app-private preferences.

| Mode | Evidence |
|---|---|
| LOCAL_OFFLINE | The OS reports no usable network or the user selected offline mode. |
| LOCAL_CACHE | The local store is available and the app is using its own data. |
| REMOTE_CONFIGURED | A desktop endpoint is configured and a current authenticated connection has not been confirmed. |
| DESKTOP_CONNECTED | The configured HTTPS companion returned a valid authenticated health or fixture contract. |

Use **System → Desktop connection** to enter the HTTPS companion URL and pairing token. The host must match its certificate. A private, self-signed server can also be paired by explicitly entering its SHA-256 leaf-certificate fingerprint obtained from the desktop operator. The client checks the fingerprint, certificate validity and hostname. A changed certificate requires a new verified fingerprint. The bearer token stays in private preferences. Desktop health and fixtures use the authorized TLS companion, which reads the local XAMPP projection when available. Web or mobile requests cannot start Windows services through this channel.

The isolated instrumentation APK exercises the production entry points on WAE003. The test pairs with a temporary TLS companion, reads live XAMPP data, checks the System page, disconnects the peer and verifies SQLite access with airplane mode enabled. It restores the emulator’s previous networking settings. The instrumentation APK and temporary certificate, private key and token stay outside product packages. [Go Mobile binding interface](https://pkg.go.dev/golang.org/x/mobile/cmd/gomobile)
