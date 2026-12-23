"""25-C checks (b) and (c) (the 25-B script with the test-week steps changed: rows of weeks 16-18 are now partly clickable; a row click and Back for each of weeks 16-18 are added): the site driven in headless Chrome through the DevTools pipe (no Playwright here): every tab, every week of the selector, Previous / Next at the first and the last page, the jump box,
a click on a row and the browser's Back button, a reload on each page; one screenshot per step in reports/p_25c/shots/. Page 2 of every week. All requests are recorded; everything outside the site folder (file) or
the local server (127.0.0.1) is failed by the browser, and DNS for any other host is refused, so the run also shows that nothing breaks with the network blocked.
    .venv/bin/python docs/build_log/P_25C_scripts/c2_interact.py [--serve]
Writes reports/p_25c/interaction_<file|served>.csv, requests_<...>.json, every_week_page2.csv and the shots.
"""
import argparse, base64, csv, json, os, select, subprocess, sys, tempfile, time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
SITE = ROOT / "dashboard_site"
REP = ROOT / "reports" / "p_25c"
SHOTS = REP / "shots"
SHOTS.mkdir(parents=True, exist_ok=True)
CH = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
PORT = 8768


class Chrome:
    def __init__(self, width=960, height=1000):
        self.rc, self.wc = os.pipe()
        self.re, self.we = os.pipe()
        self.profile = tempfile.mkdtemp(prefix="orion_chrome_")

        def pre():
            os.dup2(self.rc, 3)
            os.dup2(self.we, 4)
            os.set_inheritable(3, True)
            os.set_inheritable(4, True)
        args = [CH, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--no-first-run", "--no-default-browser-check", f"--user-data-dir={self.profile}", "--remote-debugging-pipe",
                "--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1", f"--window-size={width},{height}"]
        self.p = subprocess.Popen(args, preexec_fn=pre, close_fds=False, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        os.close(self.rc)
        os.close(self.we)
        self.buf, self.n, self.events, self.sid = b"", 0, [], None
        tid = self.send("Target.createTarget", {"url": "about:blank"}, session=False)["targetId"]
        self.sid = self.send("Target.attachToTarget", {"targetId": tid, "flatten": True}, session=False)["sessionId"]
        for m in ("Page.enable", "Runtime.enable", "Network.enable"):
            self.send(m)
        self.send("Fetch.enable", {"patterns": [{"urlPattern": "*"}]})
        self.requests, self.blocked = [], []

    def _read(self, timeout):
        while b"\0" not in self.buf:
            r, _, _ = select.select([self.re], [], [], timeout)
            if not r:
                raise TimeoutError("no message from Chrome")
            d = os.read(self.re, 1 << 20)
            if not d:
                raise EOFError("Chrome closed the pipe")
            self.buf += d
        m, self.buf = self.buf.split(b"\0", 1)
        return json.loads(m)

    def _handle(self, m):
        if m.get("method") == "Fetch.requestPaused":
            p = m["params"]
            url = p["request"]["url"]
            ok = url.startswith(f"file://{SITE}/") or url == f"file://{SITE}" or url.startswith(f"http://127.0.0.1:{PORT}/") or url.startswith("data:") or url.startswith("about:")
            (self.requests if ok else self.blocked).append(url)
            self.send("Fetch.continueRequest" if ok else "Fetch.failRequest", {"requestId": p["requestId"], **({} if ok else {"errorReason": "BlockedByClient"})}, wait=False)
        elif m.get("method") in ("Network.requestWillBeSent",):
            self.events.append(m)

    def send(self, method, params=None, session=True, timeout=60, wait=True):
        self.n += 1
        mid = self.n
        msg = {"id": mid, "method": method, "params": params or {}}
        if session and self.sid:
            msg["sessionId"] = self.sid
        os.write(self.wc, json.dumps(msg).encode() + b"\0")
        if not wait:
            return None
        while True:
            m = self._read(timeout)
            if m.get("id") == mid:
                if "error" in m:
                    raise RuntimeError(f"{method}: {m['error']}")
                return m.get("result")
            self._handle(m)

    def pump(self, secs=0.2):
        end = time.time() + secs
        while time.time() < end:
            try:
                self._handle(self._read(max(0.01, end - time.time())))
            except TimeoutError:
                break

    def ev(self, js):
        r = self.send("Runtime.evaluate", {"expression": js, "returnByValue": True, "awaitPromise": True})
        if "exceptionDetails" in r:
            raise RuntimeError(str(r["exceptionDetails"])[:300])
        return r["result"].get("value")

    def wait_ready(self, timeout=30):
        end = time.time() + timeout
        while time.time() < end:
            self.pump(0.1)
            try:
                v = self.ev("document.body&&document.body.getAttribute('data-ready')")
            except RuntimeError:
                v = None
            if v:
                self.pump(0.15)
                return True
        raise TimeoutError("page did not become ready")

    def viewport(self, w, h=1000, dpr=1):
        self.send("Emulation.setDeviceMetricsOverride", {"width": w, "height": h, "deviceScaleFactor": dpr, "mobile": False})

    def shot(self, name, full=False):
        r = self.send("Page.captureScreenshot", {"format": "png", "captureBeyondViewport": bool(full)})
        (SHOTS / name).write_bytes(base64.b64decode(r["data"]))

    def act(self, js, ready=True):
        """Run js that changes the page; wait until the app has rendered again."""
        self.ev("document.body.removeAttribute('data-ready')")
        self.ev(js)
        if ready:
            self.wait_ready()

    def goto(self, url):
        self.send("Page.navigate", {"url": url})
        self.wait_ready()

    def close(self):
        try:
            self.send("Browser.close", session=False, timeout=5)
        except Exception:
            pass
        self.p.terminate()


def state(c):
    return c.ev("""JSON.stringify({hash:location.hash,week:document.getElementById('wk').value,tab:(document.querySelector('#tabs a.on')||{}).textContent||null,
      rng:(document.getElementById('rng')||{}).textContent||null,h1:(document.querySelector('h1')||{}).textContent||null,
      prev_disabled:document.getElementById('prev')?document.getElementById('prev').disabled:null,next_disabled:document.getElementById('next')?document.getElementById('next').disabled:null,
      sub:(document.querySelector('.card .sub')||{}).textContent||null, firstrow:(document.querySelector('#rows tr b')||{}).textContent||null,
      clickable_rows:document.querySelectorAll('#rows tr[data-pc]').length,rows:document.querySelectorAll('#rows tr').length,errs:(window.__errs||[]).length})""")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--serve", action="store_true")
    a = ap.parse_args()
    tag = "served" if a.serve else "file"
    base = f"http://127.0.0.1:{PORT}/index.html" if a.serve else f"file://{SITE}/index.html"
    server = None
    if a.serve:
        server = subprocess.Popen([sys.executable, str(SITE / "serve.py"), str(PORT)], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
        print("serve.py prints:", server.stdout.readline().strip())
    c = Chrome()
    rows = []
    n = [0]

    def step(name, ok, detail, shot=True, full=False):
        n[0] += 1
        fn = f"{tag}_{n[0]:02d}_{name}.png"
        if shot:
            c.shot(fn, full)
        rows.append({"opened_from": tag, "step": n[0], "check": name, "passed": bool(ok), "detail": detail, "screenshot": f"reports/p_25c/shots/{fn}" if shot else ""})
        print(("ok   " if ok else "FAIL ") + name + " | " + str(detail)[:200], flush=True)
    try:
        c.viewport(960)
        c.ev("window.__errs=[]")
        c.goto(base)
        c.ev("window.__errs=[];window.addEventListener('error',function(e){window.__errs.push(String(e.message))})")
        s = json.loads(state(c))
        step("opens_on_week_15_alerts", s["week"] == "15" and s["tab"] == "This week's alerts" and s["rng"] == "Rows 1–10 of 2,890", s)
        # every tab
        for tab, route, w, rid in (("This week's alerts", "alerts", 960, "r-4-7a"), ("One PC", "pc", 960, "r-4-8a"), ("Fleet health", "fleet", 1300, "r-4-9"), ("How well it works", "results", 1300, "r-4-10")):
            c.viewport(w)
            c.act(f"Array.prototype.find.call(document.querySelectorAll('#tabs a'),function(a){{return a.textContent==={json.dumps(tab)}}}).click()")
            s = json.loads(state(c))
            ok = s["tab"] == tab and s["hash"].startswith(f"#/{route}?week=15") and bool(c.ev(f"!!document.getElementById('{rid}')"))
            step(f"tab_{route}", ok, s)
        # every week of the selector (page 1)
        c.viewport(960)
        c.act("location.hash='#/alerts?week=15'")
        opts = c.ev("Array.prototype.map.call(document.getElementById('wk').options,function(o){return o.value+'|'+o.textContent})")
        step("selector_lists_weeks_11_to_18", opts == [f"{w}|{'Validation' if w < 16 else 'Test'} week {w}" for w in range(11, 19)], opts, shot=False)
        for w in range(11, 19):
            c.act(f"var s=document.getElementById('wk');s.value='{w}';s.dispatchEvent(new Event('change'))")
            s = json.loads(state(c))
            kind = "validation" if w < 16 else "test"
            step(f"week_{w}_alerts", s["week"] == str(w) and f"{kind} week {w} (" in (s["sub"] or "") and s["rows"] == 10 and s["errs"] == 0, s)
        # Next / Previous at the first and the last page (week 15)
        c.act("location.hash='#/alerts?week=15'")
        s = json.loads(state(c))
        step("first_page_previous_is_disabled", s["prev_disabled"] is True and s["next_disabled"] is False and s["rng"] == "Rows 1–10 of 2,890", s)
        c.act("document.getElementById('next').click()")
        s = json.loads(state(c))
        step("next_from_first_page", s["rng"] == "Rows 11–20 of 2,890" and "rows=11" in s["hash"], s)
        c.act("document.getElementById('prev').click()")
        s = json.loads(state(c))
        step("previous_back_to_first_page", s["rng"] == "Rows 1–10 of 2,890" and s["prev_disabled"] is True, s)
        c.act("location.hash='#/alerts?week=15&rows=2881'")
        s = json.loads(state(c))
        step("last_page_next_is_disabled", s["next_disabled"] is True and s["prev_disabled"] is False and s["rng"] == "Rows 2,881–2,890 of 2,890", s)
        c.act("document.getElementById('prev').click()")
        s = json.loads(state(c))
        step("previous_from_last_page", s["rng"] == "Rows 2,871–2,880 of 2,890", s)
        # jump to row 1,971
        c.act("var j=document.getElementById('jump');j.value='1971';document.getElementById('go').click()")
        s = json.loads(state(c))
        step("jump_to_row_1971", s["rng"] == "Rows 1,971–1,980 of 2,890" and s["firstrow"] == "PC 1,971" and "rows=1971" in s["hash"], s)
        # click a row, then Back
        before = json.loads(state(c))
        c.act("document.querySelector('#rows tr[data-pc=\"1971\"]').click()")
        s = json.loads(state(c))
        step("click_row_1971_opens_pc_page", s["tab"] == "One PC" and (s["h1"] or "") == "PC 1,971" and "pc=1971" in s["hash"], s)
        c.act("history.back()")
        s = json.loads(state(c))
        step("back_button_returns_to_rows_1971", s["tab"] == "This week's alerts" and s["rng"] == "Rows 1,971–1,980 of 2,890" and "rows=1971" in s["hash"], s)
        c.act("history.forward()")
        s = json.loads(state(c))
        step("forward_button_returns_to_pc_1971", (s["h1"] or "") == "PC 1,971", s, shot=False)
        # reload on each page
        for route, hsh, w in (("alerts", "#/alerts?week=15&rows=1971", 960), ("pc", "#/pc?week=15&pc=1971", 960), ("fleet", "#/fleet?week=15", 1300), ("results", "#/results?week=15", 1300)):
            c.viewport(w)
            c.act(f"location.hash={json.dumps(hsh)}")
            c.ev("document.body.removeAttribute('data-ready')")
            c.send("Page.reload")
            c.wait_ready()
            c.ev("window.__errs=[]")
            s = json.loads(state(c))
            ok = s["hash"] == hsh and s["week"] == "15" and (route != "alerts" or s["rng"] == "Rows 1,971–1,980 of 2,890") and (route != "pc" or s["h1"] == "PC 1,971")
            step(f"reload_{route}", ok, s)
        def nav(h):
            """Go to a hash; when the address is already that hash nothing re-renders, so nothing is waited for."""
            if c.ev("location.hash") != h:
                c.act(f"location.hash={json.dumps(h)}")
                # a row without a daily reading among its reasons (week 16): no pointer cursor, a click does nothing
        c.viewport(960)
        inert = None
        for start in (1, 11, 21, 31, 41):
            nav(f'#/alerts?week=16&rows={start}')
            inert = c.ev("(function(){var r=document.querySelector('#rows tr:not([data-pc])');return r?r.children[1].textContent:null})()")
            if inert:
                break
        cur = c.ev("getComputedStyle(document.querySelector('#rows tr:not([data-pc])')).cursor") if inert else None
        before = json.loads(state(c))
        c.act("document.querySelector('#rows tr:not([data-pc])').click()", ready=False)
        c.pump(0.5)
        s2 = json.loads(state(c))
        step("unclickable_row_week_16_does_nothing", bool(inert) and cur != "pointer" and s2["tab"] == "This week's alerts" and s2["hash"] == before["hash"], {"cursor": cur, "tab_after_click": s2["tab"], "hash_unchanged": s2["hash"] == before["hash"]})
        # test weeks 16-18: the list shows reasons, a clickable row opens its PC page, Back returns to the list
        for w in (16, 17, 18):
            c.viewport(960)
            pcn, start = None, None
            for st_ in (1, 11, 21, 31, 41):
                nav(f'#/alerts?week={w}&rows={st_}')
                pcn = c.ev("(function(){var r=document.querySelector('#rows tr[data-pc]');return r?r.getAttribute('data-pc'):null})()")
                if pcn:
                    start = st_
                    break
            reasons = json.loads(c.ev("JSON.stringify(Array.prototype.map.call(document.querySelectorAll('#rows tr'),function(r){return r.children[4].textContent.trim()===\'\u2013\'}))"))
            c.act(f"document.querySelector('#rows tr[data-pc=\"{pcn}\"]').click()")
            s = json.loads(state(c))
            has_chart = bool(c.ev("!!document.querySelector('#r-4-8a svg')"))
            step(f"week_{w}_click_row_opens_pc_page", bool(pcn) and not any(reasons) and s["tab"] == "One PC" and (s["h1"] or "") == f"PC {int(pcn):,}" and f"week={w}" in s["hash"] and has_chart,
                 {"row": pcn, "page1_rows_with_a_dash_instead_of_a_reason": int(sum(reasons)), "h1": s["h1"], "chart": has_chart, "hash": s["hash"]})
            c.act("history.back()")
            s = json.loads(state(c))
            step(f"week_{w}_back_returns_to_the_list", s["tab"] == "This week's alerts" and f"week={w}" in s["hash"] and f"rows={start}" in s["hash"] and s["week"] == str(w), s)
        # page 2 of every week (5c)
        p2 = []
        for w in range(11, 19):
            c.viewport(960)
            c.act(f"location.hash='#/pc?week={w}'")
            c.shot(f"{tag}_pc_week_{w}.png")
            r = json.loads(c.ev("JSON.stringify({h1:(document.querySelector('h1')||{}).textContent||null,sub:(document.querySelector('.card .sub')||{}).textContent||null,chart:!!document.querySelector('#r-4-8a svg'),fixes:document.querySelectorAll('#r-4-8b .step.f').length,msg:!document.getElementById('r-4-8b')})"))
            p2.append({"opened_from": tag, "week": w, **r})
        with open(REP / f"every_week_page2_{tag}.csv", "w", newline="", encoding="utf-8") as f:
            wr = csv.DictWriter(f, list(p2[0].keys()))
            wr.writeheader()
            wr.writerows(p2)
        print("page 2 per week:", json.dumps(p2)[:900])
        errs = c.ev("(window.__errs||[]).length")
        step("no_script_errors_in_the_session", errs == 0, {"errors": errs}, shot=False)
        c.pump(0.5)
        # requests: everything the browser asked for
        urls = sorted(set(c.requests))
        rel = sorted({u.replace(f"file://{SITE}/", "").replace(f"http://127.0.0.1:{PORT}/", "").split("#")[0] for u in urls})
        net_events = sorted({e["params"]["request"]["url"] for e in c.events})
        outside = sorted(set(c.blocked))
        step("no_request_leaves_the_folder", not outside, {"requests_inside": len(urls), "files_requested": rel, "requests_outside_blocked": outside}, shot=False)
        (REP / f"requests_{tag}.json").write_text(json.dumps({"opened_from": tag, "files_requested_inside": rel, "requests_outside_the_folder": outside, "network_events_urls_not_in_folder": [u for u in net_events if not (u.startswith(f"file://{SITE}") or u.startswith(f"http://127.0.0.1:{PORT}/") or u.startswith("data:"))]}, indent=1))
    finally:
        c.close()
        if server:
            server.terminate()
    with open(REP / f"interaction_{tag}.csv", "w", newline="", encoding="utf-8") as f:
        wr = csv.DictWriter(f, list(rows[0].keys()))
        wr.writeheader()
        wr.writerows(rows)
    bad = [r for r in rows if not r["passed"]]
    print(f"{len(rows) - len(bad)} of {len(rows)} steps passed; failed: {[r['check'] for r in bad]}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
