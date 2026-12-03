package living

import (
	"testing"
	"time"
)

func TestOrderAndManifest(t *testing.T) {
	if Validate() != nil || ValidateManifest([]byte("{}")) == nil {
		t.Fatal("manifest")
	}
	seq, err := Order(Graph)
	if err != nil {
		t.Fatal(err)
	}
	seen := map[string]bool{}
	for _, id := range seq {
		for _, d := range Graph[id] {
			if !seen[d] {
				t.Fatal("order", id)
			}
		}
		seen[id] = true
	}
	if _, e := Order(map[string][]string{"a": {"b"}, "b": {"a"}}); e == nil {
		t.Fatal("cycle")
	}
}
func TestModesAndDeltas(t *testing.T) {
	now := time.Now()
	facts := map[string]Fact{"bridge": F(Ready, "OK"), "football": F(Ready, "API"), "sqlite": F(Ready, "CACHE"), "database": F(Ready, "SCHEMA"), "config": F(Ready, "VALID")}
	o := Observation{Platform: "windows", Installation: "portable", Facts: facts}
	s, d := Evaluate(Snapshot{}, o, now)
	if s.Health != Ready || s.Mode != "EXISTING_XAMPP" || len(d.Events) == 0 {
		t.Fatal(s.Mode)
	}
	same, d := Evaluate(s, o, now.Add(time.Minute))
	if len(d.Events) != 0 || len(d.Components) != 0 || s.Revision != same.Revision {
		t.Fatal("heartbeat emitted semantic changes")
	}
	facts["database"] = F(Offline, "SQL_DOWN")
	next, d := Evaluate(s, o, now.Add(time.Minute))
	if next.Health != Degraded || !next.Fallback || len(d.Components) != 1 || d.From != s.Revision {
		t.Fatal(d)
	}
	if next.Components["database"].Success != s.Components["database"].Success {
		t.Fatal("last success lost")
	}
	facts["bridge"] = F(Offline, "NO_HTTP")
	facts["football"] = F(Degraded, "CACHE")
	cache, _ := Evaluate(next, o, now)
	if cache.Mode != "LOCAL_CACHE" {
		t.Fatal(cache.Mode)
	}
	o.Forced = true
	off, _ := Evaluate(cache, o, now)
	if off.Mode != "LOCAL_OFFLINE" || off.Health != Offline {
		t.Fatal(off.Mode)
	}
	facts["sqlite"] = F(Failed, "CORRUPT")
	facts["football"] = F(Offline, "NONE")
	failed, _ := Evaluate(off, o, now)
	if failed.Health != Failed {
		t.Fatal(failed.Health)
	}
	if Backoff(50) != 240*time.Second {
		t.Fatal("unbounded retry")
	}
}
func TestSharedProjectionSurvivesMissingEvidence(t *testing.T) {
	o := Observation{Platform: "windows", Facts: map[string]Fact{"bridge": F(Ready, "VERIFIED"), "database": F(Ready, "SCHEMA"), "football": F(Degraded, "EVIDENCE_UNAVAILABLE"), "sqlite": F(Failed, "CORRUPT")}}
	s, _ := Evaluate(Snapshot{}, o, time.Now())
	if s.Health != Degraded || !s.Fallback {
		t.Fatal(s.Health)
	}
}
func TestAndroidModes(t *testing.T) {
	o := Observation{Platform: "android", Facts: map[string]Fact{"network": F(Ready, "LINK"), "sqlite": F(Ready, "OK"), "football": F(Ready, "CACHE")}}
	for _, x := range []struct {
		paired, connected, force bool
		mode                     string
	}{{false, false, false, "LOCAL_CACHE"}, {true, false, false, "REMOTE_CONFIGURED"}, {true, true, false, "DESKTOP_CONNECTED"}, {true, true, true, "LOCAL_OFFLINE"}} {
		o.Paired, o.Connected, o.Forced = x.paired, x.connected, x.force
		s, _ := Evaluate(Snapshot{}, o, time.Now())
		if s.Mode != x.mode {
			t.Fatal(s.Mode)
		}
	}
}
