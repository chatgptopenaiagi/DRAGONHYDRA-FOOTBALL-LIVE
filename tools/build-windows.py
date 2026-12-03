from pathlib import Path
import hashlib,json,os,shutil,subprocess,sys,zipfile
ROOT=Path(__file__).resolve().parents[1];OUT=Path(os.environ.get("DHFL_DIST",ROOT/"dist"));WORK=ROOT/".work/windows";NAME="DragonHydraFootballLive";prefix="DRAGONHYDRA-Football-Live-0.1.0-beta.1-repaired.1-windows-x64-"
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
    OUT.mkdir(exist_ok=True);WORK.mkdir(parents=True,exist_ok=True)
    exe=freeze(NAME,ROOT/"windows/launcher.py",["--collect-submodules","dragonhydra_football_live","--collect-data","dragonhydra_football_live","--collect-data","tzdata"])
    assets=WORK/"installer_payload";assets.mkdir(exist_ok=True)
    runtime=WORK/"dhfl-runtime.exe"
    subprocess.run(["go","build","-buildvcs=false","-trimpath","-ldflags=-s -w","-o",str(runtime),"./cmd/dhfl-runtime"],cwd=ROOT,check=True)
    archive=OUT/(prefix+"portable.zip")
    with zipfile.ZipFile(archive,"w",zipfile.ZIP_DEFLATED) as z:
        inputs=[exe,runtime,ROOT/"RUNTIME-MANIFEST.json",ROOT/"windows/Start-DHFL-Portable.cmd"]
        for f in inputs:z.write(f,NAME+"/"+f.name)
        identity=json.loads((ROOT/"src/dragonhydra_football_live/data/build.json").read_text())
        if not isinstance(identity,dict) or not identity.get("provenance_source_commit"):raise ValueError("Prepare the stamped repair source before packaging")
        z.writestr(NAME+"/FILES-SHA256.json",json.dumps(dict(identity,files={f.name:sha(f) for f in inputs}),indent=2))
    shutil.copyfile(archive,assets/"portable.zip");(assets/"portable.sha256").write_text(sha(archive))
    setup=freeze("DHFLSetup",ROOT/"windows/installer.py",["--add-data",str(assets)+";installer_payload"])
    shutil.copyfile(setup,OUT/(prefix+"setup.exe"))
if __name__=="__main__":main()

