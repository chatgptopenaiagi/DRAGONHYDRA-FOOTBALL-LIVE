"""Loopback gateway equivalent of the PHP REST and finite SSE endpoints."""
import json
from urllib.parse import urlsplit,parse_qs
from .cognitive import browser_health,resource,research
from .browser_sources import workspace
from .service import snapshot


def handle(handler,body=None):
    url=urlsplit(handler.path);key=url.path.removeprefix("/api/v1/").strip("/")
    runtime=getattr(handler.server,"runtime",None)
    try:
        if body is not None:
            if key=="workspace":result=workspace(body)
            elif key=="research":result=research(body)
            elif key=="browser-health":result=browser_health(body.get("value"))
            else:return handler.reply({"error":"Unsupported operation"},status=405)
        elif key=="sources":result=workspace({})
        elif key=="browser-health":result=browser_health()
        elif key in ("runtime","events"):
            if not runtime:return handler.reply({"error":"Runtime unavailable"},status=503)
            result=runtime.request()
            if key=="events":
                revision=str(result["revision"]);raw="retry: 15000\n"
                if revision!=handler.headers.get("Last-Event-ID"):
                    raw+="id: "+revision+"\nevent: RUNTIME_CHANGED\ndata: "+json.dumps({"revision":result["revision"],"health":result["health"]})+"\n"
                return handler.reply((raw+"\n").encode(),"text/event-stream")
        else:
            state=runtime.bridge() if runtime and runtime.shared() else snapshot()
            result=resource(key,state,parse_qs(url.query).get("id",[None])[0])
        return handler.reply(result)
    except KeyError:return handler.reply({"error":"Resource unavailable"},status=404)
    except (TypeError,ValueError):return handler.reply({"error":"Invalid workspace request"},status=422)
    except (RuntimeError,OSError):return handler.reply({"error":"Service unavailable"},status=503)
