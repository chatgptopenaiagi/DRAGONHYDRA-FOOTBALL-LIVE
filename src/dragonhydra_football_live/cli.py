import argparse,json,sys
from . import *
from .common import database,now
from .service import snapshot,action,validate_settings
from .server import make_server,desktop

def main(argv=None):
    p=argparse.ArgumentParser(prog="dhfl");subs=p.add_subparsers(dest="cmd",required=True)
    for c in ("live","today","tomorrow","week","month","sources","snapshot","desktop","bridge"):subs.add_parser(c)
    for c in ("fixture","odds","ai"):
        q=subs.add_parser(c);q.add_argument("id")
        if c=="ai":q.add_argument("--role",choices=["quick","deep","codex"],default="quick")
    q=subs.add_parser("runtime");q.add_argument("operation",choices=["diagnose","verify","sample","start","repair"],default="diagnose",nargs="?")
    q=subs.add_parser("refresh");q.add_argument("--provider");q.add_argument("--fixture")
    q=subs.add_parser("serve");q.add_argument("--port",type=int,default=18461)
    q=subs.add_parser("companion");q.add_argument("--bind",required=True);q.add_argument("--port",type=int,default=18462);q.add_argument("--cert",required=True);q.add_argument("--key",required=True)
    q=subs.add_parser("cancel");q.add_argument("id")
    q=subs.add_parser("import-review");q.add_argument("file")
    a=p.parse_args(argv);c=a.cmd
    if c=="runtime":
        from .living import LivingRuntime
        print(json.dumps(LivingRuntime().request(a.operation)));return
    if c=="cancel":
        with database() as db:
            changed=db.execute("UPDATE tasks SET state=?,finished_at=?,reason=? WHERE id=? AND state IN (?,?,?)",("CANCELLED",now(),"OWNER_CANCELLED",a.id,"CREATED","READY","BLOCKED")).rowcount
        print(json.dumps({"cancelled":bool(changed)}));return
    if c=="import-review":
        from .reviews import import_review
        print(json.dumps(import_review(a.file)));return
    if c=="companion":
        from .companion import serve
        return serve(a.bind,a.port,a.cert,a.key)
    if c=="desktop":return desktop()
    if c=="serve":
        with make_server(a.port) as srv:srv.serve_forever()
        return
    try:
        if c in ("live","today","tomorrow","week","month"):
            with database() as db:result=read_fixtures(db,c)
        elif c=="bridge":
            req=json.load(sys.stdin)
            if req.get("op")=="validate_settings":
                result=validate_settings(req["values"])
            else:
                result=action(req) if req else snapshot()
        elif c=="refresh":result=refresh_fixture(a.fixture) if a.fixture else refresh(a.provider)
        elif c=="snapshot":result=snapshot()
        elif c=="ai":result=analyze_fixture(a.id,a.role)
        elif c=="odds":
            f=get_fixture(a.id);result={"market":f["market"],"forecast":f["model"]}
        elif c=="fixture":result=get_fixture(a.id)
        else:result=get_sources()
        print(json.dumps(result,ensure_ascii=True,allow_nan=False))
    except (KeyError,ValueError,RuntimeError) as exc:
        print(json.dumps({"error":str(exc)}));return 2
if __name__=="__main__":sys.exit(main())

