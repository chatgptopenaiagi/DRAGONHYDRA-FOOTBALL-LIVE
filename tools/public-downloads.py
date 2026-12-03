"""Generate the release's platform download matrix from its actual asset names."""
import argparse
import json
from pathlib import Path
from urllib.parse import quote
REPO="https://github.com/chatgptopenaiagi/DRAGONHYDRA-FOOTBALL-LIVE"
def matrix(tag,assets):
    groups={}
    def add(group,label,url):
        groups.setdefault(group,[]).append({"label":label,"url":url})
    for section,label,suffix in [
        ("Windows","Setup EXE","-windows-x64-setup.exe"),("Windows","Portable ZIP","-windows-x64-portable.zip"),
        ("Android","Development-signed APK","-android-complete.apk"),("Python","Python wheel",".whl"),
        ("Python","Offline installer","-python-offline.zip"),("Python","Source distribution",".tar.gz"),
        ("Offline","Complete offline pack","-complete-offline-pack.zip"),("Hosting","Public web bundle","-public-web.zip"),
        ("Verification","SHA-256","SHA256SUMS.txt"),("Verification","Package manifest","PACKAGE-MANIFEST.json"),
        ("Verification","Test report","TEST-REPORT.json"),("Verification","Build report","BUILD-REPORT.json"),("Verification","Release manifest","RELEASE-MANIFEST.json")]:
        matches=[a for a in assets if a.endswith(suffix)]
        if len(matches)>1:raise ValueError("Ambiguous download "+suffix)
        if matches:add(section,label,f"{REPO}/releases/download/{tag}/{quote(matches[0])}")
    add("Source","Repository",REPO);add("Source","Source archive",f"{REPO}/archive/refs/tags/{tag}.zip")
    return {"version":tag,"downloads":groups}
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("tag");p.add_argument("names",type=Path);p.add_argument("destination",type=Path);args=p.parse_args()
    args.destination.write_text(json.dumps(matrix(args.tag,json.loads(args.names.read_bytes())),indent=2)+"\n",encoding="utf-8")

