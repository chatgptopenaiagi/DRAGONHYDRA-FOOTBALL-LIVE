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
from urllib.request import urlopen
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
            if offline:
                with urlopen(url+"api",timeout=30) as resp: data=json.load(resp)
                assert data["status"]=="DEGRADED" and data["football"]["live"]==0
                assert data["fixtures"] and all(f["cached"] for f in data["fixtures"])
                result={"cached_rows":len(data["fixtures"]),"diagnostic":record["backend"]}
            else:
                assert record["backend"].startswith("XAMPP · READY")
                output.mkdir(parents=True,exist_ok=True)
                cmd=[sys.executable,str(ROOT/"tools/browser-check.py"),url,"--browser",browser,"--out",str(output)]
                result=json.loads(subprocess.check_output(cmd,text=True,timeout=420))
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
    packages=args.packages.resolve(); setup=next(packages.glob("*beta.2*setup.exe"))
    with tempfile.TemporaryDirectory() as directory:
        root=Path(directory);target=root/"installed"; receipt=root/"setup.json"
        archive=next(packages.glob("*beta.2*portable.zip"))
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
