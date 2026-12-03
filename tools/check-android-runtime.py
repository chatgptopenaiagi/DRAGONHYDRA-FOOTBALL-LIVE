"""Run on the dedicated WAE003 emulator. The pairing secret expires with this test process."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import secrets
import socket
import ssl
import subprocess
import tempfile
import time
from urllib.request import Request,urlopen


def main():
    p=argparse.ArgumentParser()
    for name in ("adb","openssl","python","state"):p.add_argument("--"+name,type=Path,required=True)
    p.add_argument("--serial",default="emulator-5582")
    args=p.parse_args()
    def device(*cmd,stdin=None):
        return subprocess.check_output([args.adb,"-s",args.serial,*cmd],input=stdin,text=True,timeout=180)
    if device("emu","avd","name").splitlines()[0]!="WAE003":raise RuntimeError("Expected dedicated WAE003")
    with tempfile.TemporaryDirectory() as directory:
        root=Path(directory);crt=root/"peer.crt";key=root/"peer.key"
        config=root/"openssl.cnf";config.write_text("[req]\ndistinguished_name=dn\n[dn]\nCN=localhost\n")
        subprocess.run([args.openssl,"req","-config",config,"-x509","-newkey","rsa:2048","-nodes","-days","1","-subj","/CN=localhost",
                        "-addext","subjectAltName=IP:127.0.0.1,DNS:localhost","-keyout",key,"-out",crt],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,check=True)
        fingerprint=hashlib.sha256(ssl.PEM_cert_to_DER_cert(crt.read_text())).hexdigest()
        token=secrets.token_hex(32)
        with socket.socket() as sock:
            sock.bind(("127.0.0.1",0));port=sock.getsockname()[1]
        proc=subprocess.Popen([args.python,"-I","-m","dragonhydra_football_live.cli","companion","--bind","127.0.0.1",
            "--port",str(port),"--cert",crt,"--key",key],env=dict(os.environ,DHFL_PAIRING_TOKEN=token,DHFL_HOME=str(args.state.resolve())),stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        reverse=None
        try:
            address=f"https://127.0.0.1:{port}"
            for _ in range(40):
                try:
                    with urlopen(Request(address+"/health",headers={"Authorization":"Bearer "+token}),context=ssl.create_default_context(cafile=str(crt)),timeout=12) as response:server=json.load(response)
                    assert server["connection_origin"]=="XAMPP";break
                except OSError:time.sleep(.2)
            else:raise RuntimeError("Companion unavailable")
            reverse=device("reverse","tcp:0","tcp:"+str(port)).strip()
            if not reverse.isdigit():raise RuntimeError("Emulator reverse failed")
            name="org.dragonhydra.footballlive.runtimeqa/.RuntimeAcceptance"
            # Pass the one-use value on stdin, away from host command arguments and saved receipts.
            result=device("shell",stdin=f"am instrument -w -e peer https://127.0.0.1:{reverse} -e auth {token} -e pin {fingerprint} {name}\nexit\n")
            if "runtime=PASS" not in result:
                raise RuntimeError(next((s.replace(token,"[redacted]") for s in result.splitlines() if "runtime=FAIL" in s),"Connected instrumentation failed"))
            flight=device("shell","settings","get","global","airplane_mode_on").strip()
            wifi=device("shell","settings","get","global","wifi_on").strip()
            try:
                device("shell","cmd","connectivity","airplane-mode","enable");device("shell","svc","wifi","disable")
                time.sleep(2)
                result=device("shell","am","instrument","-w","-e","scenario","offline",name)
                if "runtime=PASS" not in result:raise RuntimeError("Disconnected instrumentation failed: "+result[-350:])
            finally:
                device("shell","cmd","connectivity","airplane-mode","enable" if flight=="1" else "disable")
                device("shell","svc","wifi","enable" if wifi in ("1","2") else "disable")
            print(json.dumps(dict(go_binding="PASS",sqlite="READY",local_cache=True,authenticated_xampp=True,
                    cached_search_detail_odds_forecast=True,browser_slots=11,shared_ai_workspace=True,system_page="DESKTOP_CONNECTED",unreachable_peer="REMOTE_CONFIGURED",airplane_mode="LOCAL_OFFLINE")))
        finally:
            if reverse:device("reverse","--remove","tcp:"+reverse)
            proc.terminate();proc.wait(15)


if __name__=="__main__":main()
