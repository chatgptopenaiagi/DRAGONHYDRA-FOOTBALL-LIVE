import json,os,sqlite3,threading
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from urllib.parse import parse_qs,urlsplit
from .living import LivingRuntime
from .common import BASE,database
from .service import action,snapshot

class LocalServer(ThreadingHTTPServer):
    daemon_threads=True
    allow_reuse_address=False

class Handler(BaseHTTPRequestHandler):
    def log_message(self,*args):pass
    def reply(self,data,mime="application/json",status=200):
        raw=data if isinstance(data,bytes) else json.dumps(data,ensure_ascii=False,allow_nan=False).encode()
        self.send_response(status);self.send_header("Content-Type",mime);self.send_header("Content-Length",str(len(raw)));self.send_header("Cache-Control","no-store");self.send_header("X-Content-Type-Options","nosniff");self.send_header("Referrer-Policy","no-referrer");self.end_headers();self.wfile.write(raw)
    def allowed(self):
        host=self.headers.get("Host","")
        return host in ("127.0.0.1:"+str(self.server.server_port),"localhost:"+str(self.server.server_port))
    def do_GET(self):
        if not self.allowed():return self.reply({"error":"Local host required"},status=403)
        path=urlsplit(self.path).path
        runtime=getattr(self.server,"runtime",None)
        query=parse_qs(urlsplit(self.path).query)
        offline=query.get("offline")==["1"]
        if path.startswith("/api/v1/"):
            from .api_v1 import handle
            return handle(self)
        if path=="/runtime":
            try:return self.reply((runtime or LivingRuntime()).request(since=int(query.get("since",["-1"])[0]),offline=offline))
            except (OSError,ValueError,RuntimeError):return self.reply({"error":"Runtime unavailable"},status=503)
        if path=="/api":
            try:
                fallback=offline
                if runtime and not offline:
                    try:
                        if runtime.shared():
                            shared=runtime.bridge()
                            if shared.get("status")=="READY" and shared["fixtures"]:
                                try:
                                    payload=json.dumps(shared["fixtures"],separators=(",",":"))
                                    with database() as db:
                                        db.execute("INSERT INTO portable_projection VALUES(1,?) ON CONFLICT(id) DO UPDATE SET payload=excluded.payload WHERE payload!=excluded.payload",(payload,))
                                        clocks={k:shared.get(k) for k in ("last_successful_acquisition","last_fixture_update","last_market_update")}
                                        db.execute("INSERT INTO portable_clocks VALUES(1,?) ON CONFLICT(id) DO UPDATE SET payload=excluded.payload WHERE payload!=excluded.payload",(json.dumps(clocks),))
                                except (OSError,sqlite3.Error):
                                    pass
                            self.server.cached_only=True
                            return self.reply(shared)
                    except (ValueError,OSError,RuntimeError):
                        self.server.cached_only=True
                    fallback=self.server.cached_only
                data=snapshot()
                if fallback or getattr(self.server,"cached_only",False):
                    data["status"]="DEGRADED"
                    data["backend"].update(apache="UNAVAILABLE",php="UNAVAILABLE",mariadb="UNKNOWN")
                    data["football"]["live"]=0
                    for fixture in data["fixtures"]:
                        fixture.update(cached=True,freshness="STALE")
                return self.reply(data)
            except Exception:return self.reply({"error":"Fixture service unavailable"},status=503)
        files={"/":("index.html","text/html; charset=utf-8"),"/index.html":("index.html","text/html; charset=utf-8"),"/app.js":("app.js","application/javascript"),"/workspace.js":("workspace.js","application/javascript"),"/runtime.js":("runtime.js","application/javascript"),"/favicon.ico":("favicon.ico","image/x-icon"),"/style.css":("style.css","text/css")}
        if path not in files:return self.reply({"error":"Unknown resource"},status=404)
        name,mime=files[path];return self.reply((BASE/"web"/name).read_bytes(),mime)
    def do_POST(self):
        origin=self.headers.get("Origin")
        if not self.allowed() or (self.path not in ("/api","/runtime") and not self.path.startswith("/api/v1/")) or self.headers.get("X-DHFL-Action")!="1" or (origin and origin!="http://"+self.headers["Host"]):return self.reply({"error":"Local action required"},status=403)
        try:
            size=int(self.headers.get("Content-Length",0))
            if not 0<size<8192:raise ValueError()
            request=json.loads(self.rfile.read(size))
            if self.path.startswith("/api/v1/"):
                from .api_v1 import handle
                return handle(self,request)
            runtime=getattr(self.server,"runtime",None)
            if self.path=="/runtime":
                verb=request.get("op")
                if verb not in ("diagnose","verify","start"):raise ValueError("Unknown runtime operation")
                return self.reply((runtime or LivingRuntime()).request(verb,offline=request.get("offline") is True))
            if runtime and runtime.shared():return self.reply(runtime.bridge(request))
            receipt=action(request)
            if request.get("op")=="refresh" and receipt.get("state")=="COMPLETE":
                result=receipt.get("result")
                runs=result if isinstance(result,list) else [result or {}]
                if any(run.get("successful_acquisitions",0)>0 for run in runs):
                    self.server.cached_only=False
            return self.reply(receipt)
        except Exception:return self.reply({"error":"Invalid or unavailable football operation"},status=400)

def make_server(port=0):return LocalServer(("127.0.0.1",port),Handler)
def xampp_backend():
    """Discover the loopback Match Centre without starting or stopping shared services."""
    from pathlib import Path
    from urllib.request import build_opener
    from .providers import NoRedirect
    root=Path(os.environ.get("DHFL_XAMPP_ROOT",r"C:\xampp"))
    port=os.environ.get("DHFL_APACHE_PORT","")
    if not port:
        import re
        try:
            config=(root/"apache/conf/httpd.conf").read_text(errors="replace")
            match=re.search(r"(?im)^Listen\s+(?:127\.0\.0\.1:)?(\d+)\s*$",config)
            port=match.group(1) if match else "80"
        except OSError:
            port="80"
    if not port.isdecimal() or not 1<=int(port)<=65535:
        return None,"Invalid local Apache port"
    url=f"http://localhost:{port}/dragonhydra-football-live/"
    try:
        with build_opener(NoRedirect()).open(url+"bridge.php?view=status",timeout=8) as response:
            status=json.loads(response.read(1024*512))
        if status.get("schema_version")=="1" and status["backend"]["php"]=="READY":
            return url,"XAMPP · "+status["status"]+" · MariaDB "+status["backend"]["mariadb"]
    except (OSError,ValueError,KeyError,TypeError):
        pass
    return None,"XAMPP unavailable · Portable SQLite cache"


def desktop():
    from .agents import stop_owned
    from .donor.tk_runtime import configure
    configure()
    import tkinter as tk
    from tkinter import ttk
    import webbrowser
    from .common import home
    from .donor.contracts import atomic_json
    from .common import database
    from pathlib import Path
    import sys
    root=Path(sys.executable).resolve().parent
    if getattr(sys,"frozen",False) and not (root/"INSTALLATION.json").exists():
        os.environ.setdefault("DHFL_HOME",str(root/"state"))
    runtime=LivingRuntime()
    import sqlite3
    try:
        with database():pass
    except (sqlite3.Error,OSError):
        pass
    try: state=runtime.start()
    except (RuntimeError,OSError,ValueError):
        state={"mode":"LOCAL_CACHE","health":"DEGRADED"}
    shared=state["mode"] in ("EXISTING_XAMPP","PORTABLE_BACKEND")
    diagnostic=("XAMPP · "+state["health"]) if shared else "Portable SQLite cache · "+state["health"]
    server=make_server();server.runtime=runtime;server.cached_only=True
    threading.Thread(target=server.serve_forever,daemon=True).start()
    url=f"http://127.0.0.1:{server.server_port}/"
    receipt=home()/"desktop.json";atomic_json(receipt,{"pid":os.getpid(),"url":url,"backend":diagnostic})
    shell=root/"browser"/"electron.exe"
    if shell.is_file():
        import subprocess
        env=dict(os.environ,DHFL_GATEWAY=url,DHFL_LANDING=f"http://localhost:{runtime.port}/dragonhydra-football-live/")
        for name in ("ELECTRON_RUN_AS_NODE","ELECTRON_NO_SANDBOX","NODE_OPTIONS","NODE_PATH","ELECTRON_DISABLE_SECURITY_WARNINGS"):env.pop(name,None)
        try:
            proc=subprocess.Popen([shell,"--user-data-dir="+str(home()/"chromium")],cwd=shell.parent,env=env)
            if proc.wait()==0:return
        except OSError:pass
        finally:
            runtime.close();server.shutdown();server.server_close();stop_owned();receipt.unlink(missing_ok=True)
        # A broken Chromium distribution can still use the portable Match Centre.
        server=make_server();server.runtime=runtime;server.cached_only=True
        threading.Thread(target=server.serve_forever,daemon=True).start()
        url=f"http://127.0.0.1:{server.server_port}/"
        atomic_json(receipt,{"pid":os.getpid(),"url":url,"backend":diagnostic+" · Chromium startup failed"})
    diagnostic+=" · Embedded browser unavailable"
    app=tk.Tk();app.title("DragonHydra Football Live");app.geometry("425x185")
    panel=ttk.Frame(app,padding=20);panel.pack(fill="both",expand=True)
    ttk.Label(panel,text="DragonHydra Football Live",font=("Segoe UI",19,"bold")).pack(anchor="w")
    ttk.Label(panel,text=diagnostic).pack(anchor="w",pady=6)
    ttk.Button(panel,text="Open fixtures",command=lambda:webbrowser.open(url)).pack(anchor="w")
    def stop():
        from .agents import stop_owned
        if server:
            server.shutdown(); server.server_close()
        runtime.close();stop_owned();receipt.unlink(missing_ok=True);app.destroy()
    ttk.Button(panel,text="Close match centre",command=stop).pack(anchor="w",pady=4)
    app.protocol("WM_DELETE_WINDOW",stop)
    if not os.getenv("DHFL_SUPPRESS_BROWSER"):app.after(150,lambda:webbrowser.open(url))
    app.mainloop()

