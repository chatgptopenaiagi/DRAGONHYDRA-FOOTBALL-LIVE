package guardian

import (
	"context"
	"crypto/sha256"
	"encoding/binary"
	"encoding/json"
	"fmt"
	"github.com/chatgptopenaiagi/dragonhydra-football-live/native/living"
	"golang.org/x/sys/windows"
	"io"
	"net"
	"net/http"
	"os"
	"os/exec"
	"path/filepath"
	"strconv"
	"strings"
	"syscall"
	"time"
	"unsafe"
)

var owners = windows.NewLazySystemDLL("iphlpapi.dll").NewProc("GetExtendedTcpTable")

func portOwner(port int, expected string) (string, bool) {
	var size uint32
	owners.Call(0, uintptr(unsafe.Pointer(&size)), 0, 2, 3, 0)
	if size < 4 || size > 4<<20 {
		return "UNKNOWN", false
	}
	b := make([]byte, size)
	rc, _, _ := owners.Call(uintptr(unsafe.Pointer(&b[0])), uintptr(unsafe.Pointer(&size)), 0, 2, 3, 0)
	if rc != 0 {
		return "UNKNOWN", false
	}
	for i, n := 4, int(binary.LittleEndian.Uint32(b)); n > 0 && i+24 <= len(b); n, i = n-1, i+24 {
		row := b[i:]
		if int(binary.BigEndian.Uint16(row[8:])) != port {
			continue
		}
		ip := net.IP(row[4:8])
		if !ip.IsUnspecified() && !ip.Equal(net.IPv4(127, 0, 0, 1)) {
			continue
		}
		handle, e := windows.OpenProcess(windows.PROCESS_QUERY_LIMITED_INFORMATION, false, binary.LittleEndian.Uint32(row[20:]))
		if e != nil {
			return "UNKNOWN", true
		}
		buf := make([]uint16, 32768)
		count := uint32(len(buf))
		e = windows.QueryFullProcessImageName(handle, 0, &buf[0], &count)
		windows.CloseHandle(handle)
		if e != nil {
			return "UNKNOWN", true
		}
		if strings.EqualFold(filepath.Clean(windows.UTF16ToString(buf)), expected) {
			return "EXPECTED_OWNER", true
		}
		return "OTHER_PROCESS", true
	}
	return "FREE", false
}
func listener(port int, exe string) living.Fact {
	owner, occupied := portOwner(port, exe)
	if owner == "OTHER_PROCESS" {
		return living.F(living.Blocked, "OTHER_PROCESS")
	}
	if _, err := os.Stat(exe); err != nil {
		return living.F(living.Offline, "BINARY_MISSING")
	}
	if owner == "UNKNOWN" {
		return living.F(living.Unknown, "UNKNOWN_OWNER")
	}
	if !occupied {
		return living.F(living.Offline, owner)
	}
	c, e := net.DialTimeout("tcp", fmt.Sprintf("127.0.0.1:%d", port), 400*time.Millisecond)
	if e != nil {
		return living.F(living.Offline, "PORT_UNREACHABLE")
	}
	c.Close()
	return living.F(living.Ready, owner)
}
func localJSON(url string, dst any) bool {
	client := http.Client{Timeout: 5 * time.Second, CheckRedirect: func(*http.Request, []*http.Request) error { return http.ErrUseLastResponse }}
	resp, e := client.Get(url)
	if e != nil {
		return false
	}
	defer resp.Body.Close()
	if resp.StatusCode != 200 {
		return false
	}
	return json.NewDecoder(io.LimitReader(resp.Body, 512<<10)).Decode(dst) == nil
}
func run(exe string, args ...string) (string, bool) {
	ctx, cancel := context.WithTimeout(context.Background(), 4*time.Second)
	defer cancel()
	cmd := exec.CommandContext(ctx, exe, args...)
	cmd.SysProcAttr = &syscall.SysProcAttr{HideWindow: true}
	out, e := cmd.Output()
	return strings.TrimSpace(string(out)), e == nil
}

type WindowsAdapter struct {
	Paths        Paths
	Deep, Forced bool
}

func (a WindowsAdapter) Observe() living.Observation {
	p := a.Paths
	f := map[string]living.Fact{}
	f["filesystem"] = living.F(living.Ready, "APP_DIRECTORY")
	if _, e := os.Stat(p.App); e != nil {
		f["filesystem"] = living.F(living.Failed, "APP_DIRECTORY_MISSING")
	}
	f["config"] = living.F(living.Ready, "VALID")
	if p.Bad {
		f["config"] = living.F(living.Failed, "INVALID_CONFIGURATION")
	}
	f["sqlite"] = sqliteHealth(p.SQLite, a.Deep)
	php := filepath.Join(p.Xampp, "php", "php.exe")
	apache := filepath.Join(p.Xampp, "apache", "bin", "httpd.exe")
	sql := filepath.Join(p.Xampp, "mysql", "bin", "mysqld.exe")
	if _, e := os.Stat(apache); e == nil {
		f["xampp"] = living.Fact{Status: living.Ready, Reason: "XAMPP_PRESENT", Details: fmt.Sprintf("%x", sha256.Sum256([]byte(strings.ToLower(p.Xampp))))[:12]}
	} else {
		f["xampp"] = living.F(living.Offline, "XAMPP_ABSENT")
	}
	f["apache"] = listener(p.Config.HTTP, apache)
	ap := f["apache"]
	ap.Details = strconv.Itoa(p.Config.HTTP)
	f["apache"] = ap
	f["mariadb"] = listener(p.Config.SQL, sql)
	if f["apache"].Status == living.Ready && a.Deep {
		if _, ok := run(apache, "-t", "-d", filepath.Join(p.Xampp, "apache")); !ok {
			f["apache"] = living.F(living.Failed, "APACHE_CONFIG_INVALID")
		}
	}
	f["php"] = living.F(living.Offline, "PHP_MISSING")
	if _, e := os.Stat(php); e == nil {
		if out, ok := run(php, "-r", "echo extension_loaded('pdo_mysql') && extension_loaded('pdo_sqlite') ? PHP_VERSION : '';"); ok && out != "" {
			f["php"] = living.F(living.Ready, "PDO_READY")
			v := f["php"]
			v.Details = out
			f["php"] = v
		} else {
			f["php"] = living.F(living.Failed, "PHP_PDO_UNAVAILABLE")
		}
	}
	f["database"] = living.F(living.Offline, "SCHEMA_UNVERIFIED")
	f["bridge"] = living.F(living.Offline, "BRIDGE_UNAVAILABLE")
	f["football"] = living.F(living.Offline, "FIXTURES_UNAVAILABLE")
	if f["sqlite"].Status == living.Ready || f["sqlite"].Status == living.Degraded {
		f["football"] = living.F(living.Degraded, "PORTABLE_CACHE")
	}
	var status struct {
		Schema  string `json:"schema_version"`
		Backend struct {
			Apache, PHP, MariaDB, SQLite string
			Schema                       int `json:"mariadb_schema"`
		}
		Football map[string]int
		Last     string `json:"last_refresh"`
		AI       struct {
			Demand map[string]bool `json:"on_demand"`
			Models []string
			Codex  bool
		}
	}
	valid := !a.Forced && !p.Bad && f["apache"].Status == living.Ready && f["php"].Status == living.Ready && localJSON(fmt.Sprintf("http://127.0.0.1:%d/dragonhydra-football-live/bridge.php?view=status", p.Config.HTTP), &status) && status.Schema == "1" && status.Backend.PHP == "READY" && status.Football != nil
	if valid {
		f["bridge"] = living.F(living.Ready, "BRIDGE_CONTRACT_V1")
		if status.Backend.MariaDB == "READY" && status.Backend.Schema >= 1 && f["mariadb"].Status == living.Ready {
			f["database"] = living.F(living.Ready, "SCHEMA_"+strconv.Itoa(status.Backend.Schema))
		}
		if status.Backend.SQLite == "READY" {
			f["football"] = living.F(living.Ready, "API_READY")
		} else {
			f["football"] = living.F(living.Degraded, "EVIDENCE_UNAVAILABLE")
		}
		v := f["football"]
		if _, e := time.Parse(time.RFC3339Nano, status.Last); e == nil {
			v.Details = status.Last
		}
		f["football"] = v
	} else if f["mariadb"].Status == living.Ready && f["php"].Status == living.Ready {
		// The fixed PHP query uses the same private identity as the deployment. It emits only a schema number.
		script := "$c=json_decode(file_get_contents($argv[1]),true,flags:JSON_THROW_ON_ERROR);$d=new PDO('mysql:host=127.0.0.1;port='.(int)$argv[2].';dbname=dragonhydra_football_live;charset=utf8mb4',$c['user'],$c['password'],[PDO::ATTR_TIMEOUT=>2]);echo (int)$d->query('SELECT MAX(version) FROM schema_migrations')->fetchColumn();"
		if out, ok := run(php, "-d", "display_errors=0", "-r", script, "--", filepath.Join(os.Getenv("ProgramData"), "DragonHydraFootballLive", "private", "operational.json"), strconv.Itoa(p.Config.SQL)); ok && out == "1" {
			f["database"] = living.F(living.Ready, "SCHEMA_1")
		}
	}
	f["network"] = living.F(living.Offline, "NO_ACTIVE_INTERFACE")
	ifaces, err := net.Interfaces()
	if err != nil {
		f["network"] = living.F(living.Unknown, "NETWORK_UNOBSERVED")
	} else {
		for _, iface := range ifaces {
			if iface.Flags&net.FlagUp != 0 && iface.Flags&net.FlagLoopback == 0 {
				addr, _ := iface.Addrs()
				if len(addr) > 0 {
					f["network"] = living.F(living.Ready, "ACTIVE_INTERFACE")
					break
				}
			}
		}
	}
	for _, size := range []string{"4B", "30B"} {
		id := "qwen_" + strings.ToLower(size)
		f[id] = living.F(living.Unknown, "MODEL_UNOBSERVED")
		if valid {
			f[id] = living.F(living.Offline, "MODEL_UNAVAILABLE")
			if status.AI.Demand[size] {
				f[id] = living.F(living.Ready, "ON_DEMAND")
			}
			for _, m := range status.AI.Models {
				if strings.Contains(strings.ToLower(m), strings.ToLower(size)) {
					f[id] = living.F(living.Ready, "MODEL_LOADED")
				}
			}
		}
	}
	f["codex"] = living.F(living.Offline, "CLI_ABSENT")
	if _, e := exec.LookPath("codex"); e == nil || valid && status.AI.Codex {
		f["codex"] = living.F(living.Ready, "CLI_AVAILABLE")
	}
	browserFacts(p.State, f)
	return living.Observation{Platform: "windows", Installation: p.Installation, Forced: a.Forced, Facts: f}
}
