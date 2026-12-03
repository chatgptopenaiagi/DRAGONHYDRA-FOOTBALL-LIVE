// Package living evaluates native observations. Only adapters perform I/O.
package living

import (
	"encoding/json"
	"errors"
	manifest "github.com/chatgptopenaiagi/dragonhydra-football-live"
	"reflect"
	"sort"
	"time"
)

const Version = 1
const (
	Ready       = "READY"
	Starting    = "STARTING"
	Degraded    = "DEGRADED"
	Offline     = "OFFLINE"
	Stale       = "STALE"
	Blocked     = "BLOCKED"
	Failed      = "FAILED"
	Unknown     = "UNKNOWN"
	NotRequired = "NOT_REQUIRED"
)

var states = map[string]bool{Ready: true, Starting: true, Degraded: true, Offline: true, Stale: true, Blocked: true, Failed: true, Unknown: true, NotRequired: true}

type Fact struct {
	Status  string `json:"status"`
	Reason  string `json:"reason_code"`
	Details string `json:"details"`
}

func F(s, r string) Fact { return Fact{Status: s, Reason: r} }

type Component struct {
	Fact
	ID           string   `json:"component_id"`
	Platform     string   `json:"platform"`
	Dependencies []string `json:"dependencies"`
	Observed     string   `json:"observed_at"`
	Success      string   `json:"last_success,omitempty"`
}
type Observation struct {
	Platform, Installation    string
	Forced, Paired, Connected bool
	Facts                     map[string]Fact
}
type PlatformAdapter interface{ Observe() Observation }
type Snapshot struct {
	Next         string               `json:"next_action"`
	Version      int                  `json:"schema_version"`
	Kind         string               `json:"kind"`
	Platform     string               `json:"platform"`
	Installation string               `json:"installation"`
	Mode         string               `json:"mode"`
	Health       string               `json:"health"`
	Fallback     bool                 `json:"fallback"`
	Revision     int64                `json:"revision"`
	Changed      string               `json:"last_change"`
	Components   map[string]Component `json:"components"`
}
type Delta struct {
	Next         string               `json:"next_action"`
	Version      int                  `json:"schema_version"`
	Kind         string               `json:"kind"`
	From         int64                `json:"from"`
	Revision     int64                `json:"revision"`
	Platform     string               `json:"platform"`
	Installation string               `json:"installation"`
	Mode         string               `json:"mode"`
	Health       string               `json:"health"`
	Fallback     bool                 `json:"fallback"`
	Changed      string               `json:"last_change"`
	Components   map[string]Component `json:"components"`
	Events       []string             `json:"events"`
}

var Graph = map[string][]string{"filesystem": {}, "config": {"filesystem"}, "sqlite": {"filesystem"}, "xampp": {"config"}, "apache": {"xampp"}, "mariadb": {"xampp"}, "database": {"mariadb"}, "php": {"xampp"}, "bridge": {"apache", "php"}, "football": {"config"}, "network": {}, "qwen_4b": {"config"}, "qwen_30b": {"config"}, "codex": {"config"}, "browser_engine": {"config"}, "browser_version": {"browser_engine"}, "renderer_health": {"browser_engine"}, "source_tabs": {"browser_engine"}, "codex_state": {"codex"}, "qwen_state": {"config"}, "api_state": {"config"}}

func Order(graph map[string][]string) ([]string, error) {
	var order []string
	visited := map[string]int{}
	keys := make([]string, 0, len(graph))
	for key := range graph {
		keys = append(keys, key)
	}
	sort.Strings(keys)
	var visit func(string) error
	visit = func(key string) error {
		if visited[key] == 2 {
			return nil
		}
		deps, ok := graph[key]
		if !ok || visited[key] == 1 {
			return errors.New("invalid dependency graph")
		}
		visited[key] = 1
		for _, dep := range deps {
			if err := visit(dep); err != nil {
				return err
			}
		}
		visited[key] = 2
		order = append(order, key)
		return nil
	}
	for _, key := range keys {
		if err := visit(key); err != nil {
			return nil, err
		}
	}
	return order, nil
}
func ValidateManifest(raw []byte) error {
	var m struct {
		Version            int `json:"contract_version"`
		Schema             int `json:"minimum_mariadb_schema"`
		Required, Optional []string
	}
	if json.Unmarshal(raw, &m) != nil || m.Version != Version || m.Schema != 1 {
		return errors.New("unsupported runtime manifest")
	}
	seen := map[string]bool{}
	for _, id := range append(m.Required, m.Optional...) {
		if _, ok := Graph[id]; !ok || seen[id] {
			return errors.New("invalid component")
		}
		seen[id] = true
	}
	if len(seen) != len(Graph) {
		return errors.New("incomplete manifest")
	}
	_, err := Order(Graph)
	return err
}
func Validate() error { return ValidateManifest(manifest.JSON) }
func Evaluate(previous Snapshot, o Observation, at time.Time) (Snapshot, Delta) {
	stamp := at.UTC().Format(time.RFC3339Nano)
	if previous.Version != Version || previous.Platform != o.Platform {
		previous = Snapshot{}
	}
	s := Snapshot{Version: Version, Kind: "snapshot", Platform: o.Platform, Installation: o.Installation, Revision: previous.Revision, Changed: previous.Changed, Components: map[string]Component{}}
	d := Delta{Version: Version, Kind: "delta", From: previous.Revision, Components: map[string]Component{}, Events: []string{}}
	order, _ := Order(Graph)
	for _, id := range order {
		fact := o.Facts[id]
		if !states[fact.Status] {
			fact = F(Unknown, "NOT_OBSERVED")
		}
		old := previous.Components[id]
		c := Component{Fact: fact, ID: id, Platform: o.Platform, Dependencies: Graph[id], Observed: stamp, Success: old.Success}
		if fact.Status == Ready {
			c.Success = stamp
		}
		s.Components[id] = c
		if !reflect.DeepEqual(fact, old.Fact) {
			d.Components[id] = c
			d.Events = append(d.Events, id+"."+fact.Reason)
		}
	}
	ready := func(id string) bool { return s.Components[id].Status == Ready }
	cache := ready("sqlite") || s.Components["sqlite"].Status == Degraded
	s.Mode = "LOCAL_CACHE"
	s.Health = Degraded
	s.Fallback = true
	if o.Platform == "android" {
		switch {
		case o.Forced || s.Components["network"].Status == Offline:
			s.Mode = "LOCAL_OFFLINE"
		case o.Connected:
			s.Mode = "DESKTOP_CONNECTED"
			s.Health = Ready
			s.Fallback = false
		case o.Paired:
			s.Mode = "REMOTE_CONFIGURED"
		case cache:
			s.Health = Ready
			s.Fallback = false
		}
	} else if !o.Forced && ready("bridge") {
		s.Mode = "EXISTING_XAMPP"
		if o.Installation == "portable_backend" {
			s.Mode = "PORTABLE_BACKEND"
		}
		s.Fallback = !ready("database") || !ready("football")
		if !s.Fallback {
			s.Health = Ready
		}
	} else if o.Forced || s.Components["network"].Status == Offline {
		s.Mode = "LOCAL_OFFLINE"
	}
	projectionAvailable := ready("bridge") && ready("database") && s.Components["football"].Status == Degraded
	if !cache && !ready("football") && !projectionAvailable {
		s.Health = Failed
	}
	if s.Components["config"].Status == Failed && s.Health == Ready {
		s.Health = Degraded
	}
	if s.Mode == "LOCAL_OFFLINE" && cache {
		s.Health = Offline
	}
	if s.Components["sqlite"].Status == Failed && s.Health == Ready {
		s.Health = Degraded
	}
	switch {
	case s.Components["config"].Status == Failed:
		s.Next = "REVIEW_CONFIGURATION"
	case s.Health == Failed:
		s.Next = "RESTORE_CACHE_OR_BACKEND"
	case s.Mode == "REMOTE_CONFIGURED":
		s.Next = "RETRY_PAIRED_ENDPOINT"
	case s.Mode == "LOCAL_OFFLINE":
		s.Next = "BROWSE_OFFLINE"
	case s.Fallback:
		s.Next = "USE_CACHE_AND_RECHECK"
	default:
		s.Next = "OPEN_MATCH_CENTRE"
	}
	d.Next = s.Next
	if previous.Mode != s.Mode {
		d.Events = append(d.Events, "mode."+s.Mode)
	}
	if previous.Fallback != s.Fallback {
		d.Events = append(d.Events, "fallback.changed")
	}
	if len(d.Events) > 0 || s.Health != previous.Health || s.Installation != previous.Installation {
		s.Revision++
		s.Changed = stamp
	}
	d.Revision = s.Revision
	d.Platform = s.Platform
	d.Installation = s.Installation
	d.Mode = s.Mode
	d.Health = s.Health
	d.Fallback = s.Fallback
	d.Changed = s.Changed
	return s, d
}
func Backoff(failures int) time.Duration {
	d := 30 * time.Second
	for i := 0; i < failures && d < 4*time.Minute; i++ {
		d *= 2
	}
	return d
}
