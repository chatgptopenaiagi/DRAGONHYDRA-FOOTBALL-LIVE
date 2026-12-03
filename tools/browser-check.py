import argparse
import json
import re
from pathlib import Path
from playwright.sync_api import expect, sync_playwright


def verify(browser, url, out):
    page = browser.new_page(viewport={"width":1470,"height":940},device_scale_factor=1)
    errors,console,checks = [],[],[]
    page.on("pageerror",lambda e:errors.append(str(e)))
    page.on("console",lambda msg:console.append(msg.text) if msg.type=="error" else None)
    page.goto(url)
    matches = page.locator(".match")
    matches.first.wait_for(timeout=60000)
    expect(page.locator("#message")).not_to_have_text("Loading fixtures…")
    today = matches.count()
    button = page.locator("#refresh")
    with page.expect_response(lambda res:res.request.method=="POST" and res.request.post_data_json.get("op")=="refresh",timeout=290000) as response:
        button.click(timeout=290000)
    receipt=response.value.json()
    assert response.value.ok and receipt.get("state")=="COMPLETE",receipt.get("state")
    inner=receipt.get("result") or receipt
    assert inner.get("state")=="COMPLETE"
    expect(button).to_be_enabled(timeout=90000)
    expect(page.locator("#message")).to_contain_text("Refresh complete")
    assert matches.count()>0
    counts = page.evaluate("S.football")
    last = page.evaluate("S.last_refresh")
    today = matches.count()
    assert today==min(counts["today"],100)
    checks.append("Refresh and Today")
    name=matches.first.locator(".side").first.inner_text()
    page.locator("#search").fill(name)
    assert 0<matches.count()<=today
    matches.first.click()
    expect(page.locator("#detail h2")).to_contain_text(name)
    page.locator("#search").fill("")
    page.get_by_text("Source evidence",exact=False).first.click()
    assert page.get_by_text("Source observation ↗").first.is_visible()
    checks.append("Search, detail and provenance")
    out.mkdir(parents=True,exist_ok=True)
    page.screenshot(path=out/"match-centre.png")
    for view in ("tomorrow","week","month","live","competitions","teams","sources","ai","system","odds"):
        page.locator("#nav [data-view="+view+"]").click()
        if view in ("tomorrow","week","month","live"):
            assert matches.count()==min(100,counts[view]),view
        if view=="sources": assert page.locator("#page [data-provider]").count()>0
        if view=="ai": expect(page.locator("#page")).to_contain_text("Local football analysis")
        if view=="system":
            expect(page.locator("#page")).to_contain_text("Backend health")
            interval=int(page.locator("#s_refresh_interval").input_value())
            assert 180<=interval<=86400
            if "dragonhydra-football-live/" in url:
                health=page.evaluate("S.backend")
                assert all(health[k]=="READY" for k in ("apache","php","mariadb","sqlite")),health
            expect(page.locator("#living-runtime")).to_contain_text("EXISTING_XAMPP",timeout=35000)
            expect(page.locator("#living-runtime")).to_contain_text("EXPECTED_OWNER")
            page.screenshot(path=out/"backend.png")
            page.get_by_role("button",name="Use offline mode").click()
            expect(page.locator("#living-runtime")).to_contain_text("LOCAL_OFFLINE",timeout=35000)
            page.wait_for_function("S.status==='DEGRADED'",timeout=35000)
            page.get_by_role("button",name="Retry connection").click()
            expect(page.locator("#living-runtime")).to_contain_text("EXISTING_XAMPP",timeout=35000)
            page.wait_for_function("S.status==='READY'",timeout=35000)
            checks.append("Runtime offline and recovery")
        checks.append(view)
    assert page.locator("#detail .odds").count()>=2
    expect(page.locator("#detail")).to_contain_text("Normalized")
    expect(page.locator("#detail")).to_contain_text("Fair odds")
    secret=re.compile(r"-----BEGIN (?:RSA |EC )?PRIVATE KEY|(?:sk-|github_pat_|ghp_)[A-Za-z0-9_-]{24,}|Bearer [A-Za-z0-9._-]{20,}")
    assert not secret.search(page.evaluate("JSON.stringify(S)"))
    page.locator("#nav [data-view=today]").click()
    page.set_viewport_size({"width":390,"height":844})
    matches.first.click()
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth+2")
    page.screenshot(path=out/"mobile-web.png")
    assert not errors and not console,(errors,console)
    page.close()
    return dict(checks=checks,visible_today=today,counts=counts,last_acquisition=last,interval=interval,
                duration_ms=receipt.get("duration_ms"),sources=inner.get("providers"),updated=inner.get("fixtures_updated"),
                markets=inner.get("market_snapshots_updated"),browser_errors=errors,console_errors=console)


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("url")
    parser.add_argument("--out",type=Path,required=True)
    parser.add_argument("--browser")
    args=parser.parse_args()
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=args.browser)
        print(json.dumps(verify(browser,args.url,args.out)))
        browser.close()


if __name__=="__main__":
    main()

