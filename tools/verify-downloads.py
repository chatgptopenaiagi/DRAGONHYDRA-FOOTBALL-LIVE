"""Download every public beta asset without credentials and compare the actual bytes."""
import argparse,datetime,hashlib,json,time
from pathlib import Path
from urllib.request import Request,build_opener
from urllib.error import HTTPError,URLError

REPO="chatgptopenaiagi/DRAGONHYDRA-FOOTBALL-LIVE"
def public(url,accept):
    return build_opener().open(Request(url,headers={"User-Agent":"DHFL-public-delivery-verification","Accept":accept}),timeout=60)
def sha(file):
    with file.open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
def main():
    p=argparse.ArgumentParser();p.add_argument("dest",type=Path);p.add_argument("--receipt",type=Path,required=True);p.add_argument("--manifest",type=Path);p.add_argument("--packages",type=Path);a=p.parse_args()
    root=Path(__file__).resolve().parents[1];manifest=a.manifest or root/"RELEASE-MANIFEST.json";m=json.loads(manifest.read_text());tag=m["tag"]
    with public(f"https://api.github.com/repos/{REPO}/releases/tags/{tag}","application/vnd.github+json") as r:release=json.load(r)
    assert release["prerelease"] and not release["draft"]
    assert {v["name"] for v in release["assets"]}==set(m["release_assets"])
    a.dest.mkdir(parents=True,exist_ok=True);checks=[]
    for v in release["assets"]:
        name=v["name"];assert Path(name).name==name
        local=(a.packages or root/"dist")/name
        if not local.is_file():local=manifest.parent/name
        out=a.dest/name
        for attempt in range(3):
            try:
                with public(v["browser_download_url"],"application/octet-stream") as response,out.open("wb") as dest:
                    status=response.status
                    while buf:=response.read(1024*1024):dest.write(buf)
                break
            except (URLError,TimeoutError) as e:
                if attempt==2 or isinstance(e,HTTPError) and e.code in (401,403):raise
                time.sleep(2**attempt)
        actual=sha(out);expected=sha(local)
        if actual!=expected or out.stat().st_size!=local.stat().st_size or v["size"]!=out.stat().st_size:raise ValueError("Delivery mismatch: "+name)
        checks.append({"name":name,"bytes":out.stat().st_size,"sha256":actual,"http_status":status,"matches_local":True})
        print("Verified",name,flush=True)
    stamp=datetime.datetime.now(datetime.UTC).isoformat()
    receipt={"repository":REPO,"tag":tag,"prerelease":True,"url":release["html_url"],"release_id":release["id"],"verified_at":stamp,"method":"Unauthenticated HTTPS GET of every uploaded release asset; streamed byte length and SHA-256 compared with local accepted files.","assets":checks,"total_bytes":sum(c["bytes"] for c in checks),"result":"PASS"}
    a.receipt.write_text(json.dumps(receipt,indent=2)+"\n",encoding="utf8")
if __name__=="__main__":main()
