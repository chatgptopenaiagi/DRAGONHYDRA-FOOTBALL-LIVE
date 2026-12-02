import json,os,threading
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from urllib.parse import urlsplit
from .common import BASE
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
        if path=="/api":
            try:return self.reply(snapshot())
            except Exception:return self.reply({"error":"Fixture service unavailable"},status=503)
        files={"/":("index.html","text/html; charset=utf-8"),"/index.html":("index.html","text/html; charset=utf-8"),"/app.js":("app.js","application/javascript"),"/style.css":("style.css","text/css")}
        if path not in files:return self.reply({"error":"Unknown resource"},status=404)
        name,mime=files[path];return self.reply((BASE/"web"/name).read_bytes(),mime)
    def do_POST(self):
        origin=self.headers.get("Origin")
        if not self.allowed() or self.path!="/api" or self.headers.get("X-DHFL-Action")!="1" or (origin and origin!="http://"+self.headers["Host"]):return self.reply({"error":"Local action required"},status=403)
        try:
            size=int(self.headers.get("Content-Length",0))
            if not 0<size<8192:raise ValueError()
            return self.reply(action(json.loads(self.rfile.read(size))))
        except Exception:return self.reply({"error":"Invalid or unavailable football operation"},status=400)

def make_server(port=0):return LocalServer(("127.0.0.1",port),Handler)
def desktop():
    from .donor.tk_runtime import configure
    configure()
    import tkinter as tk
    from tkinter import ttk
    import webbrowser
    from .acquire import refresh
    from .common import home
    from .donor.contracts import atomic_json
    server=make_server();t=threading.Thread(target=server.serve_forever,daemon=True);t.start()
    url=f"http://127.0.0.1:{server.server_port}/"
    receipt=home()/"desktop.json";atomic_json(receipt,{"pid":os.getpid(),"url":url})
    app=tk.Tk();app.title("DragonHydra Football Live");app.geometry("425x185")
    panel=ttk.Frame(app,padding=20);panel.pack(fill="both",expand=True)
    ttk.Label(panel,text="DragonHydra Football Live",font=("Segoe UI",19,"bold")).pack(anchor="w")
    ttk.Label(panel,text="Your local match centre is running.").pack(anchor="w",pady=6)
    ttk.Button(panel,text="Open fixtures",command=lambda:webbrowser.open(url)).pack(anchor="w")
    def stop():
        from .agents import stop_owned
        server.shutdown();server.server_close();stop_owned();receipt.unlink(missing_ok=True);app.destroy()
    ttk.Button(panel,text="Close match centre",command=stop).pack(anchor="w",pady=4)
    app.protocol("WM_DELETE_WINDOW",stop)
    if not os.getenv("DHFL_SUPPRESS_BROWSER"):app.after(150,lambda:webbrowser.open(url))
    threading.Thread(target=refresh,daemon=True).start();app.mainloop()

