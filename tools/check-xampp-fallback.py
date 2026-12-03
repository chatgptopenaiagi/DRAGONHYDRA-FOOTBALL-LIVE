"""Probe the real bridge with isolated configurations while shared services stay up."""
import argparse
import json
from pathlib import Path
import shutil
import socket
import subprocess
import tempfile
import time
from urllib.error import URLError
from urllib.request import urlopen

ROOT=Path(__file__).resolve().parents[1]


def php_path(path):
    return "'"+str(path.resolve()).replace("\\","/").replace("'","\\'")+"'"


def probe(php,python,sqlite,connection,outage):
    with tempfile.TemporaryDirectory() as directory:
        folder=Path(directory)
        for name in ("bridge.php","operational.php","backend.php"):
            shutil.copyfile(ROOT/"xampp"/name,folder/name)
        state=folder/"missing-state" if outage in ("sqlite","both") else sqlite
        db=folder/"missing-config.json" if outage in ("mariadb","both") else connection
        (folder/"local-config.php").write_text("<?php $python="+php_path(python)+"; $state="+php_path(state)+"; $operationalConfig="+php_path(db)+";",encoding="utf8")
        with socket.socket() as sock:
            sock.bind(("127.0.0.1",0));port=sock.getsockname()[1]
        process=subprocess.Popen([php,"-S",f"127.0.0.1:{port}","-t",folder],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        try:
            for _ in range(30):
                try:
                    with urlopen(f"http://127.0.0.1:{port}/bridge.php",timeout=30) as response:
                        data=json.load(response)
                    break
                except ConnectionError: time.sleep(.1)
                except URLError as exc:
                    if not isinstance(exc.reason,ConnectionError): raise
                    time.sleep(.1)
            else: raise RuntimeError("PHP did not become ready")
            assert data["status"]=="DEGRADED" and data["football"]["live"]==0
            assert data["settings"]["refresh_interval"]>=180
            for service in ("mariadb","sqlite"):
                assert data["backend"][service]==("UNAVAILABLE" if outage in (service,"both") else "READY")
            assert bool(data["fixtures"])==(outage!="both")
            assert all(f["cached"] and f["freshness"]=="STALE" for f in data["fixtures"])
            return len(data["fixtures"])
        finally:
            process.terminate();process.wait(10)


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    for name in ("php","python","state","connection"):
        parser.add_argument("--"+name,type=Path,required=True)
    args=parser.parse_args()
    print(json.dumps({case:probe(args.php,args.python,args.state,args.connection,case) for case in ("mariadb","sqlite","both")}))
