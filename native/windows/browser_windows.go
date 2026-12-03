package guardian

import (
	"encoding/json"
	"github.com/chatgptopenaiagi/dragonhydra-football-live/native/living"
	"os"
	"path/filepath"
	"strconv"
	"time"
)

func browserFacts(dir string, facts map[string]living.Fact) {
	var state struct {
		Engine   string  `json:"browser_engine"`
		Version  string  `json:"browser_version"`
		Renderer string  `json:"renderer_health"`
		API      string  `json:"api_state"`
		Qwen     string  `json:"qwen_state"`
		Codex    string  `json:"codex_state"`
		Tabs     int     `json:"source_tabs"`
		Seen     float64 `json:"seen"`
	}
	file := filepath.Join(dir, "browser-health.json")
	info, err := os.Stat(file)
	if err != nil || info.Size() > 4096 {
		return
	}
	data, err := os.ReadFile(file)
	if err != nil || json.Unmarshal(data, &state) != nil || state.Seen > float64(time.Now().Unix()+5) || time.Since(time.Unix(int64(state.Seen), 0)) > 95*time.Second {
		return
	}
	for k, v := range map[string]string{"renderer_health": state.Renderer, "api_state": state.API, "qwen_state": state.Qwen, "codex_state": state.Codex} {
		facts[k] = living.F(v, "DESKTOP_OBSERVATION")
	}
	if state.Engine == "Chromium" && len(state.Version) <= 32 && state.Tabs >= 0 && state.Tabs <= 11 {
		for k, v := range map[string]string{"browser_engine": state.Engine, "browser_version": state.Version, "source_tabs": strconv.Itoa(state.Tabs)} {
			f := living.F(living.Ready, "DESKTOP_OBSERVATION")
			f.Details = v
			facts[k] = f
		}
	}
}
