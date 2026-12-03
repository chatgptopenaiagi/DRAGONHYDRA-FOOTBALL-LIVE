"""Exercise missing/partial responses through the actual Match Centre script."""
import argparse
import contextlib
import functools
import http.server
from pathlib import Path
import shutil
import tempfile
import threading
from playwright.sync_api import sync_playwright, expect


def run(browser, url):
    errors = []
    page = browser.new_page()
    page.on("pageerror", lambda error: errors.append(str(error)))
    pending = []
    page.route("**/bridge.php?view=runtime*", lambda route: route.fulfill(json={
        "schema_version": 1, "kind": "snapshot", "revision": 1, "health": "DEGRADED",
        "mode": "LOCAL_CACHE", "platform": "windows", "components": {}
    }))
    page.route("**/bridge.php", lambda route: pending.append(route))
    page.goto(url, wait_until="domcontentloaded")
    page.locator('#nav [data-view=system]').click()
    expect(page.locator("#s_refresh_interval")).to_have_value("300")
    page.locator("#search").dispatch_event("input")
    assert pending
    partial = {"fixtures": [], "last_refresh": "2099-01-01T00:00:00Z"}
    pending.pop().fulfill(json=partial)
    page.wait_for_function("received")
    page.unroute("**/bridge.php")
    reply={}
    page.route("**/bridge.php",lambda route:route.fulfill(json=reply))
    for payload, expected in [
        ({"timezone":"UTC","theme":"dark","refresh_interval":180},180),
        (None,300), ({},300), ({"theme":"light"},300),
        ({"refresh_interval":None},300), ({"refresh_interval":0},300),
        ({"refresh_interval":-1},300), ({"refresh_interval":"600"},600),
        ({"refresh_interval":"bad"},300), ({"refresh_interval":700},700),
        ({"refresh_interval":86401},300), ({"refresh_interval":True},300),
    ]:
        reply=dict(partial)
        if payload is not None:
            reply["settings"] = payload
        page.evaluate("() => load()")
        page.wait_for_function("n => S.settings.refresh_interval === n", arg=expected)
        expect(page.locator("#s_refresh_interval")).to_have_value(str(expected))
    page.unroute("**/bridge.php")
    page.route("**/bridge.php",lambda route:route.abort("connectionrefused"))
    page.evaluate("() => load()")
    expect(page.locator("#message")).to_contain_text("cached")
    page.unroute("**/bridge.php")
    page.route("**/bridge.php",lambda route:route.fulfill(json=reply))
    reply={}
    page.evaluate("() => load()")
    expect(page.locator("#message")).to_contain_text("cached")
    page.unroute("**/bridge.php")
    page.route("**/bridge.php",lambda route:route.fulfill(body="broken JSON", content_type="application/json"))
    page.locator("#refresh").click()
    expect(page.locator("#message")).to_have_text("Invalid football service response.")
    page.unroute("**/bridge.php")
    page.evaluate("""() => { const native=window.fetch; window.fetch=(url,options) => options?.method==="POST"
       ? new Promise((_,reject)=>options.signal.addEventListener("abort",()=>reject(new DOMException("timeout","AbortError"))))
       : native(url,options);
       const timer=window.setTimeout;window.setTimeout=(f,ms,...args)=>timer(f,ms===270000?10:ms,...args); }""")
    page.locator("#refresh").click()
    expect(page.locator("#message")).to_have_text("Football service request timed out.")
    expect(page.locator("#refresh")).to_be_enabled()
    assert not errors, errors
    page.close()
    print("Initial render, 12 settings contracts, wrong envelope, malformed JSON, backend unavailable and refresh timeout passed with zero uncaught JavaScript errors.")


@contextlib.contextmanager
def asset_server():
    with tempfile.TemporaryDirectory() as folder:
        root=Path(__file__).resolve().parents[1]
        shutil.copytree(root/"src/dragonhydra_football_live/web",Path(folder)/"dragonhydra-football-live")
        handler=functools.partial(http.server.SimpleHTTPRequestHandler,directory=folder)
        with http.server.ThreadingHTTPServer(("127.0.0.1",0),handler) as server:
            worker=threading.Thread(target=server.serve_forever,daemon=True)
            worker.start()
            try: yield f"http://127.0.0.1:{server.server_port}/dragonhydra-football-live/"
            finally: server.shutdown(); worker.join()


if __name__ == "__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("url",nargs="?")
    parser.add_argument("--browser")
    args=parser.parse_args()
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=args.browser)
        with (contextlib.nullcontext(args.url) if args.url else asset_server()) as url:
            run(browser,url)
        browser.close()
