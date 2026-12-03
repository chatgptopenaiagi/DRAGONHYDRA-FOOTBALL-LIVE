package guardian

import (
	"encoding/json"
	"errors"
	"os"
	"path/filepath"
	"regexp"
	"strconv"
	"strings"
)

type Config struct {
	Xampp string `json:"xampp,omitempty"`
	HTTP  int    `json:"http_port,omitempty"`
	SQL   int    `json:"sql_port,omitempty"`
	// Only specially named, explicitly designated SCM services can be started.
	Managed bool `json:"start_dhfl_services,omitempty"`
}
type Paths struct {
	App, State, Xampp, SQLite, Installation string
	Config                                  Config
	Bad                                     bool
}

func Discover() Paths {
	exe, _ := os.Executable()
	app := filepath.Dir(exe)
	if root := os.Getenv("DHFL_APP_ROOT"); root != "" {
		app = root
	}
	state := os.Getenv("DHFL_HOME")
	if state == "" {
		_, portable := os.Stat(filepath.Join(app, "DragonHydraFootballLive.exe"))
		_, installed := os.Stat(filepath.Join(app, "INSTALLATION.json"))
		if _, err := os.Stat(filepath.Join(app, "portable.flag")); err == nil || portable == nil && os.IsNotExist(installed) {
			state = filepath.Join(app, "state")
		} else {
			state = filepath.Join(os.Getenv("LOCALAPPDATA"), "DragonHydraFootballLive")
		}
	}
	p := Paths{App: app, State: state, SQLite: filepath.Join(state, "football.sqlite3"), Installation: "portable"}
	if _, e := os.Stat(filepath.Join(app, "INSTALLATION.json")); e == nil {
		p.Installation = "installed"
	}
	raw, err := os.ReadFile(filepath.Join(state, "living.json"))
	if err == nil {
		dec := json.NewDecoder(strings.NewReader(string(raw)))
		dec.DisallowUnknownFields()
		if len(raw) > 8192 || !json.Valid(raw) || dec.Decode(&p.Config) != nil {
			p.Bad = true
		}
	} else if !errors.Is(err, os.ErrNotExist) {
		p.Bad = true
	}
	p.Xampp = os.Getenv("DHFL_XAMPP_ROOT")
	if p.Xampp == "" {
		p.Xampp = p.Config.Xampp
	}
	if p.Xampp == "" {
		pack := filepath.Join(app, "backend")
		if _, e := os.Stat(filepath.Join(pack, "apache", "bin", "httpd.exe")); e == nil {
			p.Xampp = pack
		} else {
			p.Xampp = `C:\xampp`
		}
	}
	if !filepath.IsAbs(p.Xampp) {
		p.Xampp = filepath.Join(app, p.Xampp)
	}
	p.Xampp = filepath.Clean(p.Xampp)
	if p.Xampp == filepath.Join(app, "backend") {
		p.Installation = "portable_backend"
	}
	if p.Config.HTTP == 0 {
		if raw, e := os.ReadFile(filepath.Join(p.Xampp, "apache", "conf", "httpd.conf")); e == nil && len(raw) < 2<<20 {
			match := regexp.MustCompile(`(?mi)^Listen[ \t]+(?:127\.0\.0\.1:)?([0-9]+)[ \t]*\r?$`).FindSubmatch(raw)
			if len(match) > 1 {
				p.Config.HTTP, _ = strconv.Atoi(string(match[1]))
			}
		}
	}
	for _, v := range []struct {
		key string
		ptr *int
		def int
	}{{"DHFL_APACHE_PORT", &p.Config.HTTP, 80}, {"DHFL_DB_PORT", &p.Config.SQL, 3306}} {
		if val := os.Getenv(v.key); val != "" {
			n, e := strconv.Atoi(val)
			if e != nil || n < 1 || n > 65535 {
				p.Bad = true
			}
			*v.ptr = n
		}
		if *v.ptr == 0 {
			*v.ptr = v.def
		}
		if *v.ptr < 1 || *v.ptr > 65535 {
			p.Bad = true
			*v.ptr = v.def
		}
	}
	return p
}
