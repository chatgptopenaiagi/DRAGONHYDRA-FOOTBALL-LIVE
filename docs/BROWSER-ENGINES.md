# Browser engine selection

Observed repository heads on 2026-12-03. These are research references. The Windows package pins Electron 45.6.0 in its npm lockfile. Android retains the platform WebView.

| Project and observed commit | Engineering finding |
|---|---|
| [KDE/falkon @ fc4b68ee13](https://github.com/KDE/falkon/commit/fc4b68ee13ced024ec4b576db8aba1b84dea355b) | A complete browser built on Qt WebEngine. Reusing it would introduce a separate browser application. |
| [LadybirdBrowser/ladybird @ 03eba10dcc](https://github.com/LadybirdBrowser/ladybird/commit/03eba10dcc66930d26630297e4bcbfa1fea39503) | Independent browser with its own engine. It does not supply Chromium embedding. |
| [OtterBrowser/otter-browser @ 63b8e6c770](https://github.com/OtterBrowser/otter-browser/commit/63b8e6c77099fd9cae77e197b02bde68b55f0b76) | A browser application with its own Qt-based UI and backend abstraction. |
| [WebKit/WebKit @ 9c907247f7](https://github.com/WebKit/WebKit/commit/9c907247f730613790b8a7e4a8959f636ff2739c) | WebKit includes the embedded WPE port, a different engine and platform integration. |
| [chromium/chromium @ 74164867f3](https://github.com/chromium/chromium/commit/74164867f338d61985c6040d7977393ea416e9a5) | Chromium provides the rendering engine. Building the full browser adds a Chromium toolchain to the release. |
| [chromiumembedded/cef @ c09953878f](https://github.com/chromiumembedded/cef/commit/c09953878f41889979b8c4c186ddbc0153bee2ab) | Chromium embedding through a native C/C++ API. DHFL would need a native host and JavaScript bindings. |
| [electron/electron @ bca345b7e1](https://github.com/electron/electron/commit/bca345b7e12e686966b5a249124938aa8c87631a) | Selected Windows host. Its binary distribution includes Chromium and exposes sandboxed windows and independent session partitions to the main process. |
| [qt/qtwebengine @ 069ebee0d1](https://github.com/qt/qtwebengine/commit/069ebee0d1f27c008e1b9a7bf60860b38e134aa4) | Chromium embedding through Qt. The current desktop UI does not use Qt. |
| [servo/servo @ ec9d436879](https://github.com/servo/servo/commit/ec9d4368798e177c84afa8156431f609ada30fb5) | Independent Rust browser engine. It does not provide the selected Chromium runtime. |
| [textbrowser/dooble @ 10ee733051](https://github.com/textbrowser/dooble/commit/10ee733051637980b143139bd5d4a6bfa201ff6c) | A standalone Qt browser. Its application UI is outside the Match Centre workflow. |

[Electron security guidance](https://www.electronjs.org/docs/latest/tutorial/security) · [Session partitions](https://www.electronjs.org/docs/latest/api/session)
