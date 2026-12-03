// Package manifest embeds the distributed runtime contract.
package manifest

import _ "embed"

//go:embed RUNTIME-MANIFEST.json
var JSON []byte
