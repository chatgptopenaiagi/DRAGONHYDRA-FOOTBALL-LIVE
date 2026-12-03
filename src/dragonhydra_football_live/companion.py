"""Explicit TLS companion service. Snapshot reads and per-fixture local AI only."""
import hmac,json,os,ssl,time,threading
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from .service import snapshot
from . import analyze_fixture
def serve(bind,port,cert,key):
    secret=os.getenv("DHFL_PAIRING_TOKEN","")
    if len(secret)<32:raise ValueError("Set a private pairing token of at least 32 characters")
    guard=threading.Lock();previous=[0.]
    class Handler(BaseHTTPRequestHandler):
        def log_message(self,*args):pass
        def process(self,post):
            if self.path not in (("/api",) if post else ("/api","/health","/sources")) or not hmac.compare_digest(self.headers.get("Authorization",""),"Bearer "+secret):
                self.send_error(403);return
            try:
                if self.path=="/sources":
                    from .browser_sources import workspace
                    result=workspace({})
                elif post:
                    size=int(self.headers.get("Content-Length","0"))
                    if not 0<size<=2048:raise ValueError()
                    data=json.loads(self.rfile.read(size))
                    if data.get("op")!="ai" or data.get("role") not in ("quick","deep"):raise ValueError()
                    with guard:
                        if time.monotonic()-previous[0]<30:self.send_error(429);return
                        previous[0]=time.monotonic()
                    result=analyze_fixture(data["fixture"],data["role"])
                else:
                    from .server import xampp_backend
                    from .living import LivingRuntime
                    from urllib.parse import urlsplit
                    url,_=xampp_backend()
                    if url:
                        client=LivingRuntime();client.port=urlsplit(url).port or 80
                        result=client.bridge()
                        result["connection_origin"]="XAMPP"
                    else:
                        result=snapshot();result["connection_origin"]="PORTABLE"
                if self.path=="/health":
                    backend=result.get("backend",{})
                    result={"schema_version":result.get("schema_version"),"connection_origin":result.get("connection_origin"),
                            "backend":{k:backend.get(k,"UNKNOWN") for k in ("apache","php","mariadb","sqlite")},
                            "ai":{k:result.get("ai",{}).get(k) for k in ("models","on_demand","codex")}}
                raw=json.dumps(result).encode();self.send_response(200);self.send_header("Content-Type","application/json");self.send_header("Cache-Control","no-store");self.send_header("Content-Length",str(len(raw)));self.end_headers();self.wfile.write(raw)
            except (KeyError,ValueError):self.send_error(400)
            except (OSError,RuntimeError):self.send_error(503)
        def do_POST(self):self.process(True)
        def do_GET(self):self.process(False)
    tls=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER);tls.minimum_version=ssl.TLSVersion.TLSv1_2;tls.load_cert_chain(cert,key)
    with ThreadingHTTPServer((bind,port),Handler) as server:
        server.socket=tls.wrap_socket(server.socket,server_side=True);server.serve_forever()

