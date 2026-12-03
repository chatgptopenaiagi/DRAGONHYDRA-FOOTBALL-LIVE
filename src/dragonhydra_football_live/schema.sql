PRAGMA foreign_keys=ON;
CREATE TABLE IF NOT EXISTS captures(id TEXT PRIMARY KEY,provider TEXT,url TEXT,hash TEXT,retrieved_at TEXT,observed_at TEXT,parser TEXT);
CREATE TABLE IF NOT EXISTS sources(provider TEXT PRIMARY KEY,state TEXT,last_try TEXT,last_success TEXT,latency_ms INTEGER,fixtures INTEGER,error TEXT);
CREATE TABLE IF NOT EXISTS cache(url TEXT PRIMARY KEY,provider TEXT,at TEXT,ttl INTEGER);
CREATE TABLE IF NOT EXISTS teams(id TEXT PRIMARY KEY,name TEXT);
CREATE TABLE IF NOT EXISTS aliases(provider TEXT,competition TEXT,provider_id TEXT,name TEXT,team_id TEXT REFERENCES teams,PRIMARY KEY(provider,competition,provider_id));
CREATE INDEX IF NOT EXISTS alias_name ON aliases(competition,name);
CREATE TABLE IF NOT EXISTS competitions(id TEXT PRIMARY KEY,name TEXT,country TEXT);
CREATE TABLE IF NOT EXISTS fixtures(id TEXT PRIMARY KEY,competition TEXT REFERENCES competitions,home TEXT REFERENCES teams,away TEXT REFERENCES teams,event_at TEXT,season TEXT);
CREATE INDEX IF NOT EXISTS calendar ON fixtures(event_at);
CREATE INDEX IF NOT EXISTS pairing ON fixtures(competition,home,away,event_at);
CREATE TABLE IF NOT EXISTS identities(provider TEXT,pid TEXT,fixture TEXT REFERENCES fixtures,PRIMARY KEY(provider,pid));
CREATE TABLE IF NOT EXISTS revisions(id INTEGER PRIMARY KEY,fixture TEXT REFERENCES fixtures,capture TEXT REFERENCES captures,provider TEXT,pid TEXT,event_at TEXT,status TEXT,score TEXT,observed_at TEXT,available_at TEXT,normalized_at TEXT,UNIQUE(fixture,capture,provider,pid));
CREATE INDEX IF NOT EXISTS recent ON revisions(fixture,provider,observed_at DESC);
CREATE TABLE IF NOT EXISTS markets(id INTEGER PRIMARY KEY,fixture TEXT REFERENCES fixtures,book TEXT,provider TEXT,observed_at TEXT,capture TEXT REFERENCES captures,prices TEXT,UNIQUE(fixture,book,provider,capture));
CREATE INDEX IF NOT EXISTS quote ON markets(fixture,id DESC);
CREATE TABLE IF NOT EXISTS validations(id INTEGER PRIMARY KEY,capture TEXT,reason TEXT,source_id TEXT);
CREATE TABLE IF NOT EXISTS forecasts(fixture TEXT PRIMARY KEY,snapshot TEXT,payload TEXT);
CREATE TABLE IF NOT EXISTS tasks(id TEXT PRIMARY KEY,actor TEXT,fixture TEXT,created_at TEXT,started_at TEXT,finished_at TEXT,input_hash TEXT,output_hash TEXT,state TEXT,reason TEXT,payload TEXT);
CREATE TABLE IF NOT EXISTS analyses(id TEXT PRIMARY KEY,fixture TEXT,created_at TEXT,actor TEXT,context TEXT,output TEXT);
CREATE TABLE IF NOT EXISTS settings(k TEXT PRIMARY KEY,v TEXT);

CREATE TABLE IF NOT EXISTS leases(name TEXT PRIMARY KEY,owner TEXT,expires REAL);
CREATE TABLE IF NOT EXISTS cooldowns(provider TEXT PRIMARY KEY,until_utc REAL);
CREATE TABLE IF NOT EXISTS task_events(seq INTEGER PRIMARY KEY,task TEXT,state TEXT,at TEXT);
CREATE TRIGGER IF NOT EXISTS task_create AFTER INSERT ON tasks BEGIN INSERT INTO task_events(task,state,at) VALUES(NEW.id,NEW.state,strftime('%Y-%m-%dT%H:%M:%fZ','now')); END;
CREATE TRIGGER IF NOT EXISTS task_transition AFTER UPDATE OF state ON tasks WHEN OLD.state!=NEW.state BEGIN INSERT INTO task_events(task,state,at) VALUES(NEW.id,NEW.state,strftime('%Y-%m-%dT%H:%M:%fZ','now')); END;

CREATE TABLE IF NOT EXISTS observation_changes(
    seq INTEGER PRIMARY KEY, kind TEXT NOT NULL, fixture TEXT NOT NULL,
    provider TEXT NOT NULL, book TEXT NOT NULL DEFAULT '', capture TEXT NOT NULL,
    source_at TEXT NOT NULL, detected_at TEXT NOT NULL,
    UNIQUE(kind,fixture,provider,book,capture)
);
CREATE INDEX IF NOT EXISTS fixture_provider_latest ON revisions(fixture,provider,observed_at DESC,id DESC);
CREATE INDEX IF NOT EXISTS market_provider_latest ON markets(fixture,provider,book,observed_at DESC,id DESC);
CREATE TABLE IF NOT EXISTS schema_upgrades(name TEXT PRIMARY KEY);
CREATE TABLE IF NOT EXISTS portable_projection(id INTEGER PRIMARY KEY CHECK(id=1),payload TEXT NOT NULL);

CREATE TABLE IF NOT EXISTS portable_clocks(id INTEGER PRIMARY KEY CHECK(id=1),payload TEXT NOT NULL);
