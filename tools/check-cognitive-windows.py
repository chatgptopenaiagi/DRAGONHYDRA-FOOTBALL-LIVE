"""Exercise the distributed launcher and its packaged Chromium with isolated UI automation."""
import argparse
import ctypes
import json
import os
from pathlib import Path
import runpy
import shutil
import subprocess
import tempfile
import time
from urllib.request import urlopen
import zipfile

from playwright.sync_api import sync_playwright,expect

ROOT=Path(__file__).resolve().parents[1]
close_window=runpy.run_path(str(ROOT/"tools/check-windows.py"))["close_window"]


def wait_for(read,timeout=60):
    end=time.monotonic()+timeout
    while time.monotonic()<end:
        try:
            result=read()
            if result:return result
        except (OSError,ValueError,IndexError,KeyError):pass
        time.sleep(.25)
    raise TimeoutError("Timed out waiting for the packaged application")


def processes(exe):
    cmd="$p=@(Get-CimInstance Win32_Process -Filter \"Name='electron.exe'\"|Select-Object ProcessId,ParentProcessId,ExecutablePath);ConvertTo-Json -Compress -InputObject $p"
    return [p for p in json.loads(subprocess.check_output(["pwsh","-NoProfile","-Command",cmd],text=True))
            if p["ExecutablePath"] and Path(p["ExecutablePath"]).is_file() and Path(p["ExecutablePath"]).samefile(exe)]


def exercise(app,output,kind,offline=False,missing=False):
    output.mkdir(parents=True,exist_ok=True)
    state=app.parent/("qa-"+kind);state.mkdir()
    env=dict(os.environ,DHFL_HOME=str(state),DHFL_SUPPRESS_BROWSER="1")
    if offline:env["DHFL_XAMPP_ROOT"]=str(state/"missing-xampp")
    exe=app/"DragonHydraFootballLive.exe";chromium=app/"browser/electron.exe"
    proc=subprocess.Popen([exe],cwd=state,env=env)
    actual=None;probe=None
    try:
        receipt=wait_for(lambda:json.loads((state/"desktop.json").read_bytes()))
        base=receipt["url"]
        if missing:
            assert "unavailable" in receipt["backend"].lower() or not chromium.exists()
            with urlopen(base+"api") as r:assert json.load(r)["fixtures"]
            return {"fallback":"Standalone Match Centre"}
        actual=wait_for(lambda:next((p for p in processes(chromium) if p["ParentProcessId"]==json.loads((state/"desktop.json").read_bytes())["pid"]),None))
        # Launch the identical installed Electron host separately with a test-only CDP endpoint.
        # The ordinary desktop launcher above retains the default debugging policy.
        profile=state/"qa-chromium"
        landing=f"http://localhost:{env.get('DHFL_APACHE_PORT','80')}/dragonhydra-football-live/" if not offline else "http://127.0.0.1:1/dragonhydra-football-live/"
        test_env=dict(env,DHFL_GATEWAY=base,DHFL_LANDING=landing)
        probe=subprocess.Popen([chromium,"--remote-debugging-address=127.0.0.1","--remote-debugging-port=0","--user-data-dir="+str(profile)],
                               env=test_env,cwd=chromium.parent,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        port=wait_for(lambda:(profile/"DevToolsActivePort").read_text().splitlines()[0])
        def landing_target():
            with urlopen("http://127.0.0.1:"+port+"/json/list",timeout=3) as reply:
                return next((t for t in json.load(reply) if t["type"]=="page" and t["url"] in (base,landing)),None)
        wait_for(landing_target,60)
        with sync_playwright() as pw:
            browser=pw.chromium.connect_over_cdp("http://127.0.0.1:"+port)
            page=next(p for c in browser.contexts for p in c.pages if p.url in (base,landing));context=page.context
            errors=[];page.on("pageerror",lambda err:errors.append(str(err)))
            page.wait_for_selector(".match",timeout=90000)
            assert page.url==(base if offline else landing),(page.url,base,landing)
            today=page.locator(".match").count()
            assert page.evaluate("typeof window.require")== "undefined"
            assert page.evaluate("typeof window.DHDesktop.openSource")=="function"
            if not offline:
                with page.expect_response(lambda r:r.request.method=="POST" and r.request.post_data_json.get("op")=="refresh",timeout=290000) as rr:
                    page.locator("#refresh").click(timeout=290000)
                assert rr.value.json()["state"]=="COMPLETE"
                expect(page.locator("#message")).to_contain_text("Refresh complete",timeout=90000)
            else:assert page.evaluate("S.status")== "DEGRADED"
            page.locator(".match").first.click()
            expect(page.locator("#detail h2")).to_be_visible()
            page.locator('[data-view="browser"]').first.click()
            expect(page.get_by_role("heading",name="Football source workspaces")).to_be_visible(timeout=30000)
            assert page.locator("#page button[aria-pressed]").count()==11
            if kind=="portable":
                page.screenshot(path=output/"workspaces.png")
                page.get_by_role("button",name="Open isolated browser").click()
                # A site can block automation. Verify the separate sandbox window via its CDP target.
                wait_for(lambda:page.evaluate("async()=>(await DHDesktop.status()).source_tabs") == 1,45)
                root_cdp=browser.new_browser_cdp_session()
                tab_session=context.new_cdp_session(page)
                main_id=tab_session.send("Target.getTargetInfo")["targetInfo"]["browserContextId"]
                targets=root_cdp.send("Target.getTargets")["targetInfos"]
                target=next(t for t in targets if t["type"]=="page" and t.get("browserContextId")!=main_id)
                subprocess.run(["node",Path(__file__).with_name("check-external.cjs"),port,target["targetId"]],check=True,timeout=25)
                root_cdp.send("Target.closeTarget",{"targetId":target["targetId"]})
            page.get_by_role("button",name="Custom source / API").click()
            expect(page.get_by_text("Configure source")).to_be_visible()
            if offline:
                page.get_by_text("Configure source",exact=True).click()
                page.get_by_label("Source name").fill("OpenLigaDB acceptance")
                page.get_by_label("Public HTTPS URL").fill("https://api.openligadb.de/getmatchdata/bl1")
                page.get_by_label("Enabled",exact=True).check()
                page.locator("form label").filter(has_text="Mode").locator("select").select_option("API")
                page.get_by_label("JSON field paths",exact=False).fill('{"home":"0.team1.teamName","away":"0.team2.teamName"}')
                page.get_by_role("button",name="Save source").click()
                page.get_by_role("button",name="Fetch mapped fields").click()
                expect(page.locator("#page")).to_contain_text("CUSTOM11 · API · READY",timeout=40000)
            page.locator('[data-view="workspace"]').first.click()
            expect(page.get_by_role("heading",name="Codex review")).to_be_visible(timeout=30000)
            page.get_by_role("button",name="Explain",exact=True).click()
            expect(page.locator("#page")).to_contain_text("DETERMINISTIC",timeout=30000)
            if kind=="portable":
                review_fixture=os.getenv("DHFL_QA_ANALYZED_FIXTURE")
                if review_fixture:
                    page.get_by_label("Review fixture").select_option(review_fixture)
                    page.get_by_role("button",name="Compare",exact=True).click()
                    expect(page.locator("#page")).to_contain_text("qwen-30b",timeout=35000)
                page.get_by_role("button",name="Connect Codex").click()
                wait_for(lambda:page.evaluate("async()=>(await DHDesktop.status()).review.connection") in ("READY","AUTH_REQUIRED","UNAVAILABLE","DISCONNECTED"),50)
                panel=page.evaluate("async()=>(await DHDesktop.status()).review")
                expect(page.locator("#codex-review")).to_contain_text(panel["connection"],timeout=20000)
                page.locator("#codex-review").scroll_into_view_if_needed()
                page.screenshot(path=output/"ai-workspace.png")
            else:panel={"connection":"NOT_QUERIED"}
            status=page.evaluate("async()=>await DHDesktop.status()")
            assert status["browser_engine"]=="Chromium" and status["renderer_health"]=="READY"
            page.locator('[data-view="system"]').first.click()
            expect(page.locator("#browser-system")).to_contain_text("11 slots",timeout=30000)
            assert not errors,errors
            page.close()
        probe.wait(timeout=30)
        if kind=="portable":
            import playwright
            driver=Path(playwright.__file__).parent/"driver/package"
            resilience=subprocess.run(["node",Path(__file__).with_name("check-shell-recovery.cjs"),chromium,state/"resilience-profile",driver],
                                      env=test_env,timeout=180,capture_output=True,text=True)
            if resilience.returncode:raise RuntimeError(resilience.stderr[-2000:])
            (output/"resilience.json").write_text(resilience.stdout,encoding="utf-8")
        return dict(mode="LOCAL_CACHE" if offline else "EXISTING_XAMPP",today=today,chromium=status["browser_version"],electron=status["electron_version"],codex=panel["connection"],page_errors=errors,refresh=not offline,custom_api=offline,result="PASS")
    finally:
        if probe and probe.poll() is None:probe.terminate();probe.wait(20)
        if actual:close_window(actual["ProcessId"])
        elif (state/"desktop.json").exists():close_window(json.loads((state/"desktop.json").read_bytes())["pid"])
        try:proc.wait(40)
        except subprocess.TimeoutExpired:proc.terminate();proc.wait();raise
        assert proc.returncode==0 and not (state/"desktop.json").exists()


def main():
    p=argparse.ArgumentParser();p.add_argument("packages",type=Path);p.add_argument("--out",type=Path,required=True);p.add_argument("--only",choices=["portable","installer","offline","missing"]);a=p.parse_args()
    files=a.packages.resolve();output=a.out.resolve()
    for kind in ([a.only] if a.only else ["portable","installer","offline","missing"]):
        with tempfile.TemporaryDirectory(prefix="DHFL candidate ",dir=files.anchor) as td:
            root=Path(td).resolve();app=root/"DragonHydraFootballLive";setup=next(files.glob("*setup.exe"))
            if kind=="installer":
                subprocess.run([setup,"--silent","--isolated-registration","--target",app,"--receipt",root/"setup.json"],check=True,timeout=240)
                assert json.loads((root/"setup.json").read_bytes())["status"]=="PASS"
            else:
                with zipfile.ZipFile(next(files.glob("*portable.zip"))) as z:z.extractall(root)
            if kind=="offline":
                relocated=root/"relocated distribution"/app.name
                relocated.parent.mkdir()
                app.rename(relocated)
                app=relocated
            if kind=="missing":(app/"browser/electron.exe").rename(app/"browser/unavailable.exe")
            try:
                result=exercise(app,output,kind,kind=="offline",kind=="missing")
                (output/(kind+".json")).write_text(json.dumps(result));print(kind,result,flush=True)
            finally:
                if kind=="installer":subprocess.run([setup,"--silent","--isolated-registration","--uninstall","--target",app],check=True,timeout=120)

if __name__=="__main__":main()
