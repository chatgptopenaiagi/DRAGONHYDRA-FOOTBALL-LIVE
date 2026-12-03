// Package mobile exposes a bounded Android binding. Java supplies Android OS observations.
package mobile

import (
	"encoding/json"
	"github.com/chatgptopenaiagi/dragonhydra-football-live/native/living"
	"strings"
	"sync"
	"time"
)

type AndroidAdapter struct {
	network, storage, companion string
	forced                      bool
	peer                        string
	stamp                       string
}

func (a AndroidAdapter) Observe() living.Observation {
	f := map[string]living.Fact{}
	for id := range living.Graph {
		f[id] = living.F(living.NotRequired, "DESKTOP_ONLY")
	}
	if browserVersion != "" {
		for k, v := range map[string]string{"browser_engine": "Chromium WebView", "browser_version": browserVersion, "renderer_health": "READY", "source_tabs": "0"} {
			fact := living.F(living.Ready, "ANDROID_WEBVIEW")
			fact.Details = v
			f[k] = fact
		}
	}
	f["filesystem"] = living.F(living.Ready, "APP_PRIVATE")
	f["config"] = living.F(living.Ready, "ANDROID_PREFERENCES")
	f["network"] = living.F(a.network, "ANDROID_CONNECTIVITY")
	f["sqlite"] = living.F(a.storage, "ANDROID_SQLITE")
	f["football"] = living.F(a.storage, "LOCAL_FIXTURES")
	if a.companion == "CONNECTED" && !a.forced {
		f["bridge"] = living.F(living.Ready, "PAIRED_TLS")
		f["football"] = living.F(living.Ready, "DESKTOP_FIXTURES")
		var evidence struct {
			Backend map[string]any
			AI      struct {
				Demand map[string]bool `json:"on_demand"`
				Models []string
				Codex  bool
			}
		}
		if json.Unmarshal([]byte(a.peer), &evidence) == nil {
			for _, id := range []string{"apache", "php", "mariadb"} {
				if evidence.Backend[id] == "READY" {
					f[id] = living.F(living.Ready, "PAIRED_DESKTOP")
				} else {
					f[id] = living.F(living.Unknown, "PEER_UNVERIFIED")
				}
			}
			for _, size := range []string{"4B", "30B"} {
				ok := evidence.AI.Demand[size]
				for _, m := range evidence.AI.Models {
					ok = ok || strings.Contains(strings.ToLower(m), strings.ToLower(size))
				}
				id := "qwen_" + strings.ToLower(size)
				if ok {
					f[id] = living.F(living.Ready, "PAIRED_DESKTOP")
				} else {
					f[id] = living.F(living.Offline, "PEER_MODEL_UNAVAILABLE")
				}
			}
			if evidence.AI.Codex {
				f["codex"] = living.F(living.Ready, "PAIRED_DESKTOP")
			}
		}
	} else if a.companion == "CONFIGURED" {
		f["bridge"] = living.F(living.Offline, "DESKTOP_UNREACHABLE")
	}
	if _, err := time.Parse(time.RFC3339Nano, a.stamp); err == nil {
		v := f["football"]
		v.Details = a.stamp
		f["football"] = v
	}
	return living.Observation{Platform: "android", Installation: "apk", Forced: a.forced, Paired: a.companion != "NONE", Connected: a.companion == "CONNECTED", Facts: f}
}

var state living.Snapshot
var lock sync.Mutex
var browserVersion string

// SetBrowserVersion records the Android OS WebView provider version.
func SetBrowserVersion(version string) {
	lock.Lock()
	defer lock.Unlock()
	if len(version) <= 48 {
		browserVersion = version
	}
}

var last living.Delta

func GetRuntimeState() string {
	lock.Lock()
	defer lock.Unlock()
	b, _ := json.Marshal(state)
	return string(b)
}
func GetLastDelta() string {
	lock.Lock()
	defer lock.Unlock()
	b, _ := json.Marshal(last)
	return string(b)
}
func GetHealth() string { lock.Lock(); defer lock.Unlock(); return state.Health }
func Restore(raw string) {
	lock.Lock()
	defer lock.Unlock()
	if state.Version != 0 || len(raw) > 65536 {
		return
	}
	var s living.Snapshot
	if json.Unmarshal([]byte(raw), &s) == nil && s.Version == 1 && s.Platform == "android" && s.Revision > 0 {
		state = s
	}
}

// Observe returns a full snapshot for a new reader, otherwise a semantic delta.
func Observe(network, storage, companion, peer, stamp string, offline bool, revision int64) string {
	lock.Lock()
	defer lock.Unlock()
	if companion != "CONNECTED" && companion != "CONFIGURED" {
		companion = "NONE"
	}
	next, delta := living.Evaluate(state, AndroidAdapter{network, storage, companion, offline, peer, stamp}.Observe(), time.Now())
	var out any = next
	if state.Version == 1 && revision == delta.From {
		out = delta
	}
	last = delta
	state = next
	b, _ := json.Marshal(out)
	return string(b)
}
func ContractVersion() int { return living.Version }
