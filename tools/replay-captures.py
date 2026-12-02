"""Replay public cached responses into a fresh product database after a parser update."""
import argparse,gzip,hashlib,json,os,shutil,sqlite3
from pathlib import Path
from dragonhydra_football_live.common import *
from dragonhydra_football_live.providers import parse
from dragonhydra_football_live.store import record
def run(source,dest):
    if (dest/"football.sqlite3").exists():raise ValueError("Choose an unused database destination")
    os.environ["DHFL_HOME"]=str(dest);old=sqlite3.connect((source/"football.sqlite3").resolve().as_uri()+"?mode=ro",uri=True);old.row_factory=sqlite3.Row
    with database() as db:
        for r in old.execute("select * from captures order by retrieved_at"):
            path=source/"captures"/(r["hash"]+".gz")
            if not path.exists():continue
            raw=gzip.decompress(path.read_bytes())
            assert hashlib.sha256(raw).hexdigest()==r["hash"]
            db.execute("insert into captures values(?,?,?,?,?,?,?)",(*tuple(r)[:-1],"dhfl/2"))
            for x in parse(r["provider"],raw):
                db.execute("SAVEPOINT candidate")
                try:record(db,r["provider"],x,r["id"],r["observed_at"],r["retrieved_at"])
                except (ValueError,TypeError,KeyError) as e:
                    db.execute("rollback to candidate");db.execute("insert into validations(capture,reason,source_id) values(?,?,?)",(r["id"],str(e),x["pid"]))
                finally:db.execute("release candidate")
        for table in ["cache","sources"]:
            for r in old.execute("select * from "+table):db.execute("insert into "+table+" values("+",".join("?"*len(r))+")",tuple(r))
    old.close();shutil.copytree(source/"captures",dest/"captures",dirs_exist_ok=True)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("source",type=Path);p.add_argument("dest",type=Path);a=p.parse_args();run(a.source,a.dest)

