package guardian

import (
	"github.com/chatgptopenaiagi/dragonhydra-football-live/native/living"
	"net"
	"os"
	"path/filepath"
	"testing"
	"unsafe"
)

func TestPortConflict(t *testing.T) {
	s, e := net.Listen("tcp4", "127.0.0.1:0")
	if e != nil {
		t.Fatal(e)
	}
	defer s.Close()
	v := listener(s.Addr().(*net.TCPAddr).Port, filepath.Join(t.TempDir(), "httpd.exe"))
	if v.Status != living.Blocked || v.Reason != "OTHER_PROCESS" {
		t.Fatal(v)
	}
}
func TestSQLite(t *testing.T) {
	d := t.TempDir()
	file := filepath.Join(d, "football.sqlite3")
	if sqliteHealth(file, true).Status != living.Offline {
		t.Fatal("missing")
	}
	var db uintptr
	rc := sqlcall("sqlite3_open_v2", uintptr(unsafe.Pointer(bytesPtr(file))), uintptr(unsafe.Pointer(&db)), 6, 0)
	if rc != 0 {
		t.Fatal(rc)
	}
	rc = sqlcall("sqlite3_exec", db, uintptr(unsafe.Pointer(bytesPtr("CREATE TABLE fixtures(id);CREATE TABLE captures(id);CREATE TABLE revisions(id);"))), 0, 0, 0)
	sqlcall("sqlite3_close", db)
	if rc != 0 {
		t.Fatal(rc)
	}
	if f := sqliteHealth(file, true); f.Status != living.Ready {
		t.Fatal(f)
	}
	if e := os.Chmod(file, 0444); e != nil {
		t.Fatal(e)
	}
	if f := sqliteHealth(file, true); f.Reason != "SQLITE_READ_ONLY" {
		t.Fatal(f)
	}
	os.Chmod(file, 0666)
	os.WriteFile(file, []byte("broken database"), 0600)
	if f := sqliteHealth(file, true); f.Status != living.Failed {
		t.Fatal(f)
	}
}
func TestRelocationAndConfig(t *testing.T) {
	root := t.TempDir()
	state := filepath.Join(root, "data")
	t.Setenv("DHFL_APP_ROOT", root)
	t.Setenv("DHFL_HOME", state)
	t.Setenv("DHFL_XAMPP_ROOT", "")
	os.MkdirAll(filepath.Join(root, "backend", "apache", "bin"), 0700)
	os.WriteFile(filepath.Join(root, "backend", "apache", "bin", "httpd.exe"), nil, 0600)
	p := Discover()
	if p.Installation != "portable_backend" || p.Xampp != filepath.Join(root, "backend") {
		t.Fatal(p)
	}
	if e := Prepare(p, true); e != nil {
		t.Fatal(e)
	}
	file := filepath.Join(state, "living.json")
	os.WriteFile(file, []byte("{invalid"), 0600)
	p = Discover()
	if !p.Bad || Prepare(p, true) == nil {
		t.Fatal("invalid config overwritten")
	}
}
