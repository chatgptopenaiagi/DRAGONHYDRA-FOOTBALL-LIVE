import argparse,json,os,sys
from pathlib import Path
from playwright.sync_api import sync_playwright
def main():
    p=argparse.ArgumentParser();p.add_argument("url");p.add_argument("--out",type=Path,required=True);p.add_argument("--browser");a=p.parse_args()
    a.out.mkdir(parents=True,exist_ok=True);errors=[];checks=[]
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=a.browser,headless=True);page=browser.new_page(viewport={"width":1470,"height":940},device_scale_factor=1)
        page.on("pageerror",lambda e:errors.append(str(e)))
        page.goto(a.url);page.locator(".match").first.wait_for(timeout=60000)
        raw=page.locator(".match").count();assert raw>0;checks.append("current fixtures render")
        page.locator("#search").fill("Chelsea");row=page.locator(".match").filter(has_text="Chelsea").first
        if row.count():row.click();checks.append("worldwide search and detail")
        else:page.locator("#search").fill("");page.locator(".match").first.click()
        page.locator("#search").fill("")
        assert page.locator("#detail").get_by_text("Observed market odds",exact=True).count()
        assert page.locator("#detail").get_by_text("DragonHydra forecast",exact=True).count()
        page.screenshot(path=a.out/"match-centre.png")
        page.get_by_text("Source evidence",exact=False).first.click();assert page.get_by_text("Source observation ↗").first.is_visible();checks.append("provenance expansion")
        for v in ("tomorrow","week","month","live","sources","system","teams","competitions","odds","ai","today"):
            page.locator("#nav [data-view="+v+"]").click();assert page.locator("#title").inner_text();checks.append(v)
        page.set_viewport_size({"width":390,"height":844});page.locator(".match").first.click()
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth+2")
        page.screenshot(path=a.out/"mobile-web.png")
        assert not errors,errors;browser.close()
    print(json.dumps({"checks":checks,"visible_today":raw,"browser_errors":errors}))
if __name__=="__main__":main()

