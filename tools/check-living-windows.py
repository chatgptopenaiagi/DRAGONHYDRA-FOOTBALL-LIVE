"""Verify the real relocated runtime without taking down the workstation's shared services."""
import argparse
from contextlib import closing
import json
import os
from pathlib import Path
import shutil
import socket
import sqlite3
import subprocess
import tempfile


def main():
    p=argparse.ArgumentParser();p.add_argument("runtime",type=Path);p.add_argument("--evidence",type=Path,required=True)
    args=p.parse_args()
    with tempfile.TemporaryDirectory(prefix="DHFL moved ") as td:
        root=Path(td);exe=root/"dhfl-runtime.exe";shutil.copy2(args.runtime,exe)
        data=root/"evidence";data.mkdir()
        with closing(sqlite3.connect(args.evidence.resolve().as_uri()+"?mode=ro",uri=True)) as src, closing(sqlite3.connect(data/"football.sqlite3")) as dst:src.backup(dst)
        base=dict(os.environ,DHFL_HOME=str(data),DHFL_APP_ROOT=str(root))
        def probe(verb="diagnose",options=(),**settings):
            return json.loads(subprocess.check_output([exe,verb,*options],cwd=root,env=dict(base,**settings),timeout=32))
        shared=probe("verify",("--paths",))
        assert Path(shared["application_root"])==root and shared["snapshot"]["mode"]=="EXISTING_XAMPP"
        assert shared["snapshot"]["components"]["sqlite"]["status"]=="READY"
        with socket.socket() as conflict:
            conflict.bind(("127.0.0.1",0));conflict.listen();port=str(conflict.getsockname()[1])
            wrong=probe(DHFL_APACHE_PORT=port)
            assert wrong["mode"]=="LOCAL_CACHE" and wrong["components"]["apache"]["reason_code"]=="OTHER_PROCESS"
            maria=probe(DHFL_DB_PORT=port)
            assert maria["fallback"] and maria["components"]["database"]["status"]!="READY"
        absent=dict(DHFL_XAMPP_ROOT=str(root/"missing"))
        cache=probe(**absent);assert cache["components"]["php"]["status"]=="OFFLINE" and cache["fallback"]
        no_db=probe(DHFL_HOME=str(root/"empty"));assert no_db["components"]["sqlite"]["reason_code"]=="DATABASE_MISSING"
        both=probe(DHFL_HOME=str(root/"empty"),**absent); assert both["health"]=="FAILED"
        forced=probe(options=("--offline",));assert forced["mode"]=="LOCAL_OFFLINE"
        ready=probe("start");assert ready["components"]["bridge"]["status"]=="READY"
        repair=probe("repair");assert (data/"living.json").is_file() and repair["mode"]=="EXISTING_XAMPP"
        stable=probe("sample",("--since",str(repair["revision"])));assert stable["kind"]=="delta" and not stable["components"]
        print(json.dumps({"relocation":True,"healthy":shared["snapshot"]["health"],"port_conflict":wrong["components"]["apache"]["reason_code"],"sql_conflict":maria["components"]["mariadb"]["reason_code"],"missing_php":cache["components"]["php"]["reason_code"],"missing_sqlite":no_db["components"]["sqlite"]["reason_code"],"both_unavailable":both["health"],"offline":forced["health"],"stable_delta":stable["components"],"repair":"idempotent config","qwen_4b":ready["components"]["qwen_4b"]["status"]}))


if __name__=="__main__":main()
