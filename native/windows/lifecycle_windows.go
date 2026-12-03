package guardian

import (
	"encoding/json"
	"errors"
	"github.com/chatgptopenaiagi/dragonhydra-football-live/native/living"
	"golang.org/x/sys/windows/svc"
	"golang.org/x/sys/windows/svc/mgr"
	"os"
	"path/filepath"
	"strings"
	"time"
)

func Prepare(p Paths, repair bool) error {
	if p.Bad {
		return errors.New("INVALID_CONFIGURATION")
	}
	if e := os.MkdirAll(filepath.Join(p.State, "living"), 0700); e != nil {
		return errors.New("PRIVATE_STORAGE_UNAVAILABLE")
	}
	if repair {
		f, e := os.OpenFile(filepath.Join(p.State, "living.json"), os.O_CREATE|os.O_EXCL|os.O_WRONLY, 0600)
		if e == nil {
			defer f.Close()
			return json.NewEncoder(f).Encode(Config{})
		}
		if !os.IsExist(e) {
			return errors.New("CONFIG_CREATION_FAILED")
		}
	}
	return nil
}

// Only explicitly delegated DHFL services with the expected executable may start.
func Start(p Paths) error {
	if e := Prepare(p, false); e != nil {
		return e
	}
	if !p.Config.Managed {
		return nil
	}
	m, e := mgr.Connect()
	if e != nil {
		return errors.New("SERVICE_CONTROL_UNAVAILABLE")
	}
	defer m.Disconnect()
	for _, s := range []struct {
		name, exe string
		port      int
	}{{"DHFLMariaDB", filepath.Join(p.Xampp, "mysql", "bin", "mysqld.exe"), p.Config.SQL}, {"DHFLApache", filepath.Join(p.Xampp, "apache", "bin", "httpd.exe"), p.Config.HTTP}} {
		owner, busy := portOwner(s.port, s.exe)
		if owner == "UNKNOWN" {
			return errors.New("PORT_OWNER_UNKNOWN")
		}
		if busy {
			if owner == "EXPECTED_OWNER" {
				continue
			}
			return errors.New("PORT_CONFLICT")
		}
		handle, e := m.OpenService(s.name)
		if e != nil {
			return errors.New("OWNED_SERVICE_UNAVAILABLE")
		}
		err := func() error {
			defer handle.Close()
			cfg, e := handle.Config()
			if e != nil {
				return errors.New("SERVICE_CONFIG_UNAVAILABLE")
			}
			argv, e := splitArgs(cfg.BinaryPathName)
			if e != nil || len(argv) == 0 || !strings.EqualFold(filepath.Clean(argv[0]), s.exe) {
				return errors.New("SERVICE_OWNER_MISMATCH")
			}
			st, e := handle.Query()
			if e != nil {
				return errors.New("SERVICE_STATUS_UNAVAILABLE")
			}
			if st.State == svc.Stopped {
				if e = handle.Start(); e != nil {
					return errors.New("SERVICE_START_FAILED")
				}
			}
			deadline := time.Now().Add(8 * time.Second)
			for time.Now().Before(deadline) {
				if listener(s.port, s.exe).Status == living.Ready {
					return nil
				}
				time.Sleep(250 * time.Millisecond)
			}
			return errors.New("READINESS_TIMEOUT")
		}()
		if err != nil {
			return err
		}
	}
	return nil
}
