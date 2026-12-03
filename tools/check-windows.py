"""Launch the staged installer and portable distributions in isolated directories."""
import argparse
import ctypes
from ctypes import wintypes
import hashlib
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
import time
from urllib.request import Request,urlopen
import zipfile

ROOT=Path(__file__).resolve().parents[1]


def close_window(pid):
    user=ctypes.windll.user32
    @ctypes.WINFUNCTYPE(wintypes.BOOL,wintypes.HWND,wintypes.LPARAM)
    def visit(hwnd,_):
        owner=wintypes.DWORD()
        user.GetWindowThreadProcessId(hwnd,ctypes.byref(owner))
        if owner.value==pid and user.IsWindowVisible(hwnd):
            user.PostMessageW(hwnd,0x10,0,0)
        return True
    user.EnumWindows(visit,0)


def launch(exe,state,browser,output,offline=False):
    state.mkdir(); env=dict(os.environ,DHFL_HOME=str(state),DHFL_SUPPRESS_BROWSER="1")
    with socket.socket() as reserved:
        if offline:
            reserved.bind(("127.0.0.1",0))
            env["DHFL_APACHE_PORT"]=str(reserved.getsockname()[1])
        process=subprocess.Popen([exe],env=env)
        receipt=state/"desktop.json"; owner=None
        try:
            deadline=time.monotonic()+60
            while not receipt.exists() and time.monotonic()<deadline and process.poll() is None:
                time.sleep(.2)
            record=json.loads(receipt.read_text()); owner=record["pid"]
            url=record["url"]
            with urlopen(url+"runtime",timeout=30) as resp:native=json.load(resp)
            assert native["platform"]=="windows" and native["kind"]=="snapshot"
            if offline:
                assert native["mode"] in ("LOCAL_CACHE","LOCAL_OFFLINE")
                with urlopen(url+"api",timeout=30) as resp: data=json.load(resp)
                assert data["status"]=="DEGRADED" and data["football"]["live"]==0
                assert data["fixtures"] and all(f["cached"] for f in data["fixtures"])
                result={"cached_rows":len(data["fixtures"]),"diagnostic":record["backend"]}
            else:
                assert native["mode"]=="EXISTING_XAMPP" and native["components"]["database"]["status"]=="READY"
                assert record["backend"].startswith("XAMPP · READY")
                output.mkdir(parents=True,exist_ok=True)
                cmd=[sys.executable,str(ROOT/"tools/browser-check.py"),url,"--browser",browser,"--out",str(output)]
                result=json.loads(subprocess.check_output(cmd,text=True,timeout=420))
                config=state/"living.json"
                original=config.read_bytes() if config.exists() else None
                def check_mode(expected):
                    request=Request(url+"runtime",data=b'{"op":"diagnose"}',headers={"X-DHFL-Action":"1","Content-Type":"application/json"})
                    with urlopen(request,timeout=35) as response: assert json.load(response)["mode"]==expected
                try:
                    with socket.socket() as other:
                        other.bind(("127.0.0.1",0));other.listen()
                        config.write_text(json.dumps({"http_port":other.getsockname()[1]}))
                        check_mode("LOCAL_CACHE")
                        with urlopen(url+"api",timeout=30) as response: cached=json.load(response)
                        assert cached["status"]=="DEGRADED" and all(f["cached"] for f in cached["fixtures"])
                finally:
                    if original is None:config.unlink(missing_ok=True)
                    else:config.write_bytes(original)
                check_mode("EXISTING_XAMPP")
                with urlopen(url+"api",timeout=30) as response:assert json.load(response)["status"]=="READY"
                result["gateway_failover_and_recovery"]=True
        finally:
            if owner is not None: close_window(owner)
            try: process.wait(timeout=30)
            except subprocess.TimeoutExpired:
                process.terminate();process.wait();raise
        assert process.returncode==0 and not receipt.exists()
        return result


def sha(p):
    with p.open("rb") as file: return hashlib.file_digest(file,"sha256").hexdigest()


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("packages",type=Path);parser.add_argument("--browser",required=True)
    parser.add_argument("--out",required=True,type=Path);args=parser.parse_args()
    packages=args.packages.resolve(); setup=next(packages.glob("*beta.1-repaired.1*setup.exe"))
    with tempfile.TemporaryDirectory() as directory:
        root=Path(directory);target=root/"installed"; receipt=root/"setup.json"
        archive=next(packages.glob("*beta.1-repaired.1*portable.zip"))
        with zipfile.ZipFile(archive) as files: files.extractall(root/"portable")
        exe=next((root/"portable").rglob("DragonHydraFootballLive.exe"))
        portable=launch(exe,root/"portable-state",args.browser,args.out/"portable")
        fallback=launch(exe,root/"offline-state",args.browser,args.out,True)
        subprocess.run([setup,"--silent","--isolated-registration","--target",target,"--receipt",receipt],check=True,timeout=180)
        try:
            assert json.loads(receipt.read_text())["status"]=="PASS" and sha(target/exe.name)==sha(exe)
            installed=launch(target/exe.name,root/"installed-state",args.browser,args.out/"installed")
        finally:
            subprocess.run([setup,"--silent","--isolated-registration","--uninstall","--target",target],check=True,timeout=180)
        print(json.dumps(dict(portable=portable,installer=installed,offline=fallback,clean_close=True,exe_bytes=exe.stat().st_size)))


if __name__=="__main__": main()
