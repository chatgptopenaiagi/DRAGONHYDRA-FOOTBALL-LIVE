"""Bounded JSON client for the optional Windows Go runtime."""
import json
import os
from pathlib import Path
import subprocess
import sys
from urllib.error import HTTPError
from urllib.request import Request, build_opener
from .providers import NoRedirect
from .common import home

VERBS = {"sample", "diagnose", "verify", "repair", "start"}


class LivingRuntime:
    def __init__(self):
        root = Path(sys.executable).resolve().parent
        selected = os.environ.get("DHFL_RUNTIME_EXE")
        self.exe = Path(selected).resolve() if selected else root / "dhfl-runtime.exe"
        if selected and not getattr(sys,"frozen",False):root=self.exe.parent
        self.env = dict(os.environ, DHFL_APP_ROOT=os.environ.get("DHFL_APP_ROOT", str(root)),
                        DHFL_HOME=str(home()))
        self.watch = None
        self.port = 80

    def request(self, verb="sample", since=-1, offline=False, paths=False):
        if verb not in VERBS:
            raise ValueError("Unknown runtime operation")
        if os.name != "nt" or not self.exe.is_file():
            return {"schema_version":1,"kind":"snapshot","platform":sys.platform,"installation":"python",
                    "mode":"LOCAL_CACHE","health":"UNKNOWN","fallback":True,"revision":0,
                    "components":{},"reason_code":"NATIVE_RUNTIME_UNAVAILABLE"}
        cmd = [str(self.exe),verb,"--json","--since",str(int(since))]
        if offline: cmd.append("--offline")
        if paths: cmd.append("--paths")
        try:
            result = subprocess.run(cmd, capture_output=True, env=self.env, timeout=32,
                                    creationflags=subprocess.CREATE_NO_WINDOW)
        except subprocess.TimeoutExpired as exc:
            raise RuntimeError("Runtime check timed out") from exc
        if result.returncode:
            raise RuntimeError("Runtime check unavailable")
        payload=json.loads(result.stdout)
        if paths and "snapshot" in payload:
            self.port=int(payload["http_port"])
            return payload["snapshot"]
        return payload

    def start(self):
        snapshot=self.request("start",paths=True)
        if self.exe.is_file() and os.name=="nt":
            self.watch=subprocess.Popen([str(self.exe),"watch"], stdin=subprocess.PIPE,
                stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,env=self.env,
                creationflags=subprocess.CREATE_NO_WINDOW)
        return snapshot

    def close(self):
        if self.watch:
            self.watch.stdin.close()
            try: self.watch.wait(12)
            except subprocess.TimeoutExpired:
                self.watch.terminate()
                self.watch.wait(5)
            self.watch=None

    def bridge(self, operation=None):
        url=f"http://127.0.0.1:{self.port}/dragonhydra-football-live/bridge.php"
        request=Request(url,data=json.dumps(operation).encode() if operation else None,
                        headers={"Content-Type":"application/json","X-DHFL-Action":"1"} if operation else {})
        with build_opener(NoRedirect()).open(request,timeout=270 if operation else 9) as response:
            raw=response.read(32*1024*1024+1)
            if len(raw)>32*1024*1024: raise ValueError("Snapshot exceeds limit")
            payload=json.loads(raw)
        if not isinstance(payload,dict) or payload.get("error"): raise ValueError("Backend unavailable")
        if operation is None and (payload.get("schema_version")!="1" or not isinstance(payload.get("fixtures"),list)):
            raise ValueError("Invalid football snapshot")
        return payload

    def shared(self, offline=False):
        if offline:return False
        snapshot=self.request()
        observed=snapshot.get("components",{}).get("apache",{}).get("details","")
        if observed.isdecimal() and 1<=int(observed)<=65535:self.port=int(observed)
        return snapshot.get("mode") in ("EXISTING_XAMPP","PORTABLE_BACKEND")
