package guardian

import (
	"github.com/chatgptopenaiagi/dragonhydra-football-live/native/living"
	"golang.org/x/sys/windows"
	"os"
	"syscall"
	"unsafe"
)

var sqlite = windows.NewLazySystemDLL("winsqlite3.dll")

func sqlcall(name string, args ...uintptr) uintptr {
	r, _, _ := sqlite.NewProc(name).Call(args...)
	return r
}
func bytesPtr(s string) *byte { v, _ := syscall.BytePtrFromString(s); return v }
func sqliteHealth(path string, deep bool) living.Fact {
	if _, e := os.Stat(path); os.IsNotExist(e) {
		return living.F(living.Offline, "DATABASE_MISSING")
	}
	if sqlite.Load() != nil {
		return living.F(living.Unknown, "SQLITE_DRIVER_UNAVAILABLE")
	}
	var db, stmt uintptr
	code := sqlcall("sqlite3_open_v2", uintptr(unsafe.Pointer(bytesPtr(path))), uintptr(unsafe.Pointer(&db)), 1, 0)
	if db != 0 {
		defer sqlcall("sqlite3_close", db)
	}
	if code != 0 {
		return living.F(living.Failed, "SQLITE_OPEN_FAILED")
	}
	sqlcall("sqlite3_busy_timeout", db, 500)
	query := "SELECT count(*)=3 FROM sqlite_master WHERE type='table' AND name IN ('captures','fixtures','revisions')"
	if deep {
		query += " AND (SELECT quick_check FROM pragma_quick_check LIMIT 1)='ok'"
	}
	code = sqlcall("sqlite3_prepare_v2", db, uintptr(unsafe.Pointer(bytesPtr(query))), ^uintptr(0), uintptr(unsafe.Pointer(&stmt)), 0)
	if stmt != 0 {
		defer sqlcall("sqlite3_finalize", stmt)
	}
	if code == 5 || code == 6 {
		return living.F(living.Blocked, "SQLITE_BUSY")
	}
	if code == 11 || code == 26 {
		return living.F(living.Failed, "SQLITE_CORRUPT")
	}
	if code != 0 {
		return living.F(living.Failed, "SQLITE_QUERY_FAILED")
	}
	rc := sqlcall("sqlite3_step", stmt)
	if rc == 5 || rc == 6 {
		return living.F(living.Blocked, "SQLITE_BUSY")
	}
	if rc != 100 || sqlcall("sqlite3_column_int", stmt, 0) != 1 {
		return living.F(living.Failed, "SQLITE_SCHEMA_OR_INTEGRITY")
	}
	f, err := os.OpenFile(path, os.O_RDWR, 0)
	if err != nil {
		return living.F(living.Degraded, "SQLITE_READ_ONLY")
	}
	f.Close()
	return living.F(living.Ready, "SQLITE_VERIFIED")
}
