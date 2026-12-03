from pathlib import Path
import hashlib,json,os,shutil,subprocess,sys,zipfile
ROOT=Path(__file__).resolve().parents[1];OUT=Path(os.environ.get("DHFL_DIST",ROOT/"dist"));WORK=ROOT/".work/b4/windows";NAME="DragonHydraFootballLive";prefix="DRAGONHYDRA-Football-Live-0.1.0-beta.5-windows-x64-"
def sha(p):
    with p.open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
def freeze(name,entry,extra):
    subprocess.run([sys.executable,"-m","PyInstaller","--clean","--noconfirm","--onefile","--windowed","--icon",str(ROOT/"windows/football.ico"),"--name",name,"--distpath",str(WORK/name/"dist"),"--workpath",str(WORK/name/"build"),"--specpath",str(WORK/name),"--paths",str(ROOT/"src"),*extra,str(entry)],check=True)
    return WORK/name/"dist"/(name+".exe")
def main():
    from dragonhydra_football_live.donor.tk_runtime import configure
    configure()
    from tkinter import Tcl
    Tcl().eval("info patchlevel")
    OUT.mkdir(parents=True,exist_ok=True);WORK.mkdir(parents=True,exist_ok=True)
    exe=freeze(NAME,ROOT/"windows/launcher.py",["--collect-submodules","dragonhydra_football_live","--collect-data","dragonhydra_football_live","--collect-data","tzdata"])
    assets=WORK/"installer_payload";assets.mkdir(exist_ok=True)
    runtime=WORK/"dhfl-runtime.exe"
    subprocess.run(["go","build","-buildvcs=false","-trimpath","-ldflags=-s -w","-o",str(runtime),"./cmd/dhfl-runtime"],cwd=ROOT,check=True)
    archive=OUT/(prefix+"portable.zip")
    with zipfile.ZipFile(archive,"w",zipfile.ZIP_DEFLATED) as z:
        inputs=[exe,runtime,ROOT/"RUNTIME-MANIFEST.json"]
        entries={f.name:f for f in inputs}
        electron=ROOT/"desktop/node_modules/electron/dist"
        if not (electron/"electron.exe").is_file():raise RuntimeError("Install the locked Electron distribution first")
        for f in electron.rglob("*"):
            if f.is_file():entries["browser/"+f.relative_to(electron).as_posix()]=f
        for f in [ROOT/"desktop/package.json",*sorted((ROOT/"desktop").glob("*.cjs"))]:
            entries["browser/resources/app/"+f.name]=f
        for name,f in entries.items():z.write(f,NAME+"/"+name)
        z.writestr(NAME+"/FILES-SHA256.json",json.dumps({name:sha(f) for name,f in entries.items()}))
    shutil.copyfile(archive,assets/"portable.zip");(assets/"portable.sha256").write_text(sha(archive))
    setup=freeze("DHFLSetup",ROOT/"windows/installer.py",["--add-data",str(assets)+";installer_payload"])
    shutil.copyfile(setup,OUT/(prefix+"setup.exe"))
if __name__=="__main__":main()

