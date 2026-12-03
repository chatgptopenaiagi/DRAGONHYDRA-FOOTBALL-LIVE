from pathlib import Path
import hashlib,json,os,subprocess,sys,zipfile
root=Path(__file__).resolve().parents[1]
out=Path(os.environ.get("DHFL_DIST",root/"dist"))
work=Path(os.environ.get("DHFL_WHEELHOUSE",root/".work"/"offline-wheels"))
work.mkdir(parents=True,exist_ok=True)
if not os.getenv("DHFL_WHEELHOUSE"):subprocess.run([sys.executable,"-m","pip","download","--only-binary=:all:","--no-deps","--dest",str(work),"tzdata","tzlocal"],check=True)
wheel=next(out.glob("dragonhydra_football_live-0.1.0b5-*.whl"))
prefix="DRAGONHYDRA-Football-Live-0.1.0-beta.5"
with zipfile.ZipFile(out/(prefix+"-python-offline.zip"),"w",zipfile.ZIP_DEFLATED) as z:
    for p in [wheel,*sorted(work.glob("*.whl"))]:z.write(p,"wheels/"+p.name)
    z.write(root/"docs/PYTHON.md","INSTALL.md")
with zipfile.ZipFile(out/(prefix+"-complete-offline-pack.zip"),"w",zipfile.ZIP_STORED) as z:
    for suffix in ("-windows-x64-portable.zip","-android-complete.apk","-python-offline.zip"):
        p=out/(prefix+suffix);z.write(p,p.name)
    for p in [root/"README.md",root/"RUNTIME-MANIFEST.json",root/"PROVIDER-MANIFEST.json",root/"MODEL-MANIFEST.json",*sorted((root/"docs").rglob("*"))]:
        if p.is_file():z.write(p,str(p.relative_to(root)))
    for p in [*sorted((root/"src/dragonhydra_football_live/web").glob("*")),*sorted((root/"xampp").rglob("*")),root/"tools/deploy-xampp.ps1",root/"tools/configure-xampp-db.php"]:
        if p.is_file():z.write(p,str(p.relative_to(root)))
    for p in (root/"src/dragonhydra_football_live/data").glob("*.json"):z.write(p,"data/"+p.name,compress_type=zipfile.ZIP_DEFLATED)

