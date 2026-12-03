// The runtime accepts fixed verbs and emits JSON. It owns no public socket.
package main

import (
	"bufio"
	"crypto/sha256"
	"encoding/json"
	"errors"
	"flag"
	"fmt"
	"github.com/chatgptopenaiagi/dragonhydra-football-live/native/living"
	guardian "github.com/chatgptopenaiagi/dragonhydra-football-live/native/windows"
	"golang.org/x/sys/windows"
	"os"
	"path/filepath"
	"time"
)

type cache struct {
	At       time.Time
	Previous int64
	State    living.Snapshot
	Delta    living.Delta
}

func persist(path string, v any) error {
	f, e := os.CreateTemp(filepath.Dir(path), "receipt-*.tmp")
	if e != nil {
		return e
	}
	defer os.Remove(f.Name())
	e = json.NewEncoder(f).Encode(v)
	if err := f.Close(); e == nil {
		e = err
	}
	if e != nil {
		return e
	}
	return os.Rename(f.Name(), path)
}
func logChange(dir string, d living.Delta) {
	if len(d.Events) == 0 {
		return
	}
	p := filepath.Join(dir, "events.jsonl")
	if s, e := os.Stat(p); e == nil && s.Size() >= 256<<10 {
		os.Rename(p, p+".previous")
	}
	f, e := os.OpenFile(p, os.O_CREATE|os.O_APPEND|os.O_WRONLY, 0600)
	if e == nil {
		defer f.Close()
		json.NewEncoder(f).Encode(map[string]any{"at": d.Changed, "revision": d.Revision, "events": d.Events, "health": d.Health, "mode": d.Mode})
	}
}
func sample(p guardian.Paths, deep, force, offline bool) (cache, error) {
	dir := filepath.Join(p.State, "living")
	if e := os.MkdirAll(dir, 0700); e != nil {
		return cache{}, errors.New("RUNTIME_STORAGE_UNAVAILABLE")
	}
	lock, e := os.OpenFile(filepath.Join(dir, "writer.lock"), os.O_CREATE|os.O_RDWR, 0600)
	if e != nil {
		return cache{}, errors.New("RUNTIME_LOCK_UNAVAILABLE")
	}
	defer lock.Close()
	ov := windows.Overlapped{}
	deadline := time.Now().Add(9 * time.Second)
	for {
		e = windows.LockFileEx(windows.Handle(lock.Fd()), windows.LOCKFILE_EXCLUSIVE_LOCK|windows.LOCKFILE_FAIL_IMMEDIATELY, 0, 1, 0, &ov)
		if e == nil {
			break
		}
		if time.Now().After(deadline) {
			return cache{}, errors.New("RUNTIME_BUSY")
		}
		time.Sleep(50 * time.Millisecond)
	}
	defer windows.UnlockFileEx(windows.Handle(lock.Fd()), 0, 1, 0, &ov)
	// The cache is local to the selected application installation and operating mode.
	id := sha256.Sum256([]byte(fmt.Sprintf("%s|%t", p.App, offline)))
	path := filepath.Join(dir, fmt.Sprintf("state-%x.json", id[:6]))
	var c cache
	if raw, e := os.ReadFile(path); e == nil && len(raw) < 256<<10 {
		json.Unmarshal(raw, &c)
	}
	age := time.Since(c.At)
	if !force && !deep && c.State.Version == 1 && age >= 0 && age < 25*time.Second {
		return c, nil
	}
	a := guardian.WindowsAdapter{Paths: p, Deep: deep, Forced: offline}
	now := time.Now()
	s, d := living.Evaluate(c.State, a.Observe(), now)
	if c.State.Version == 0 {
		s.Revision = now.UnixMilli()
		d.Revision = s.Revision
	}
	c = cache{At: now, Previous: d.From, State: s, Delta: d}
	if e := persist(path, c); e != nil {
		return c, errors.New("RECEIPT_WRITE_FAILED")
	}
	logChange(dir, d)
	return c, nil
}
func payload(c cache, revision int64) any {
	if revision == c.State.Revision {
		d := c.Delta
		d.From = revision
		d.Events = []string{}
		d.Components = map[string]living.Component{}
		return d
	}
	if revision > 0 && revision == c.Previous {
		return c.Delta
	}
	return c.State
}
func main() {
	if e := living.Validate(); e != nil {
		die("INVALID_MANIFEST")
	}
	op := "diagnose"
	if len(os.Args) > 1 {
		op = os.Args[1]
	}
	flags := flag.NewFlagSet(op, flag.ExitOnError)
	since := flags.Int64("since", -1, "last revision")
	offline := flags.Bool("offline", false, "choose local cache")
	verbose := flags.Bool("paths", false, "include local diagnostic locations")
	flags.Bool("json", true, "emit JSON")
	if len(os.Args) > 2 {
		flags.Parse(os.Args[2:])
	}
	p := guardian.Discover()
	switch op {
	case "repair":
		if e := guardian.Prepare(p, true); e != nil {
			die(e.Error())
		}
	case "start":
		if e := guardian.Start(p); e != nil {
			die(e.Error())
		}
	case "verify", "diagnose", "sample", "watch":
	default:
		die("UNKNOWN_OPERATION")
	}
	emit := func(deep, force bool, rev int64) living.Snapshot {
		p = guardian.Discover()
		c, e := sample(p, deep, force, *offline)
		if e != nil {
			die(e.Error())
		}
		v := payload(c, rev)
		if *verbose {
			v = map[string]any{"snapshot": c.State, "application_root": p.App, "xampp_root": p.Xampp, "state_root": p.State, "sqlite_file": p.SQLite, "logs": filepath.Join(p.State, "living"), "http_port": p.Config.HTTP, "mariadb_port": p.Config.SQL}
		}
		json.NewEncoder(os.Stdout).Encode(v)
		return c.State
	}
	s := emit(op == "verify", op != "sample", *since)
	if op != "watch" {
		return
	}
	input := make(chan string)
	go func() {
		defer close(input)
		scan := bufio.NewScanner(os.Stdin)
		scan.Buffer(make([]byte, 128), 256)
		for scan.Scan() {
			input <- scan.Text()
		}
	}()
	failures := 0
	for {
		delay := living.Backoff(failures)
		timer := time.NewTimer(delay)
		select {
		case verb, open := <-input:
			timer.Stop()
			if !open || verb == "quit" {
				return
			}
			if verb != "check" {
				continue
			}
		case <-timer.C:
		}
		next := emit(false, true, s.Revision)
		s = next
		if s.Health == living.Failed || s.Health == living.Degraded {
			failures++
		} else {
			failures = 0
		}
	}
}
func die(reason string) {
	json.NewEncoder(os.Stdout).Encode(map[string]string{"error": reason})
	os.Exit(2)
}
