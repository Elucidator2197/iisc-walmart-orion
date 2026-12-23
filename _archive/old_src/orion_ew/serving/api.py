"""B7 - Read-only HTTP API over the pipeline's outputs (tornado; no extra packages).

  GET /health                          -> status, data date
  GET /alerts?date=YYYY-MM-DD&tier=High -> the day's alert list (High / Elevated / Known problem), ranked
  GET /device/{device_key}             -> one device: risk, tier, symptoms, drivers, likely issue / fix, tickets
  GET /ticket/{number}/similar?k=5     -> most similar past tickets fixed before this one opened (Qdrant)
  GET /groups/open                     -> groups of open near-duplicate tickets (B5)

Devices are identified only by their salted hash (`dev_...`, orion_ew.anonymise); hostnames and serial numbers
never leave the API. Read-only: no endpoint writes anything. Binds to 127.0.0.1 unless --host is given.
Run: python3 -m orion_ew.serving.api [--port 8765] [--host 127.0.0.1]     (ORION_HOME=demo for the demo data)
Check: python3 -m orion_ew.serving.api --check   serves every endpoint once on a free 127.0.0.1 port against the saved
outputs and writes outputs/thesis/results/api_check.md + .json (status code and response keys per endpoint; no device
keys or ticket numbers in the report). Exit code 1 if any endpoint does not answer 200. Part of the results freeze.
"""

import argparse
import json
import re
from functools import lru_cache

import numpy as np
import pandas as pd
import tornado.ioloop
import tornado.web

from orion_ew.common import anonymise as A
from orion_ew.common import config as C
from orion_ew.serving import version as _version  # noqa: E402
_SERVING = _version.apply()   # SERVING_VERSION: v5 (models/v5, reports/v5) or v4 (artifacts/)
from orion_ew.common.config import module_settings as _cfg

DATE = _cfg("serving", "api")["DATE"]
KEY = _cfg("serving", "api")["KEY"]
NUMBER = _cfg("serving", "api")["NUMBER"]
TIERS = _cfg("serving", "api")["TIERS"]
ALERT_COLS = _cfg("serving", "api")["ALERT_COLS"]


def _mtime(p):
    return p.stat().st_mtime if p.exists() else 0.0


@lru_cache(maxsize=4)
def _alerts(_m):
    a = pd.read_parquet(C.ALERTS)
    a["device_key"] = [A.key(h) for h in a["host"]]
    return a


def alerts():
    return _alerts(_mtime(C.ALERTS))


@lru_cache(maxsize=4)
def _triage(_m):
    return pd.read_parquet(C.TRIAGE)


def triage():
    return _triage(_mtime(C.TRIAGE))


def _clean(v):
    if isinstance(v, (np.floating, float)):
        return None if not np.isfinite(v) else round(float(v), 4)
    if isinstance(v, (np.integer,)):
        return int(v)
    if isinstance(v, (np.bool_,)):
        return bool(v)
    if isinstance(v, (pd.Timestamp,)):
        return v.isoformat()
    if isinstance(v, np.ndarray):
        return [_clean(x) for x in v.tolist()]
    if isinstance(v, str) and v[:1] in "[{":
        try:
            return json.loads(v)
        except ValueError:
            return v
    return v


def records(df, cols):
    cols = [c for c in cols if c in df.columns]
    return [{c: _clean(v) for c, v in zip(cols, row)} for row in df[cols].itertuples(index=False)]


class Base(tornado.web.RequestHandler):
    def set_default_headers(self):
        self.set_header("Content-Type", "application/json; charset=utf-8")
        self.set_header("X-Content-Type-Options", "nosniff")
        self.set_header("Cache-Control", "no-store")

    def ok(self, obj):
        self.finish(json.dumps(obj, default=str))

    def fail(self, code, msg):
        self.set_status(code)
        self.finish(json.dumps({"error": msg}))

    def write_error(self, status_code, **kwargs):   # never leak tracebacks
        self.finish(json.dumps({"error": self._reason}))


class Health(Base):
    def get(self):
        if not C.ALERTS.exists():
            return self.fail(503, "pipeline outputs not found; run run_pipeline.py first")
        a = alerts()
        self.ok({"status": "ok", "data_date": str(a["scored_at"].iloc[0].date()), "devices_scored": len(a)})


class Alerts(Base):
    def get(self):
        if not C.ALERTS.exists():
            return self.fail(503, "no alerts yet")
        a = alerts()
        day = str(a["scored_at"].iloc[0].date())
        date = self.get_query_argument("date", day)
        if not DATE.match(date):
            return self.fail(400, "date must be YYYY-MM-DD")
        if date != day:
            return self.fail(404, f"only the latest alert list is kept; available date: {day}")
        tier = self.get_query_argument("tier", None)
        if tier is not None and tier not in TIERS:
            return self.fail(400, f"tier must be one of {sorted(TIERS)}")
        sel = a[a["tier"].isin({tier} if tier else TIERS)].sort_values("rank")
        self.ok({"date": day, "count": len(sel), "alerts": records(sel, ALERT_COLS)})


class Device(Base):
    def get(self, key):
        if not KEY.match(key):
            return self.fail(400, "device id must look like dev_ + 12 hex characters")
        a = alerts()
        row = a[a["device_key"] == key]
        if row.empty:
            return self.fail(404, "unknown device")
        out = records(row, ALERT_COLS + ["drivers", "root_cause_top3", "horizon_days", "window_end"])[0]
        host = row["host"].iat[0]
        inc = pd.read_parquet(C.INCIDENTS, columns=["number", "host", "opened_at", "state", "short_description",
                                                     "issue_type", "resolution"])
        inc = inc[inc["host"] == host].sort_values("opened_at", ascending=False).head(20)
        out["tickets"] = records(inc, ["number", "opened_at", "state", "short_description", "issue_type",
                                       "resolution"])
        self.ok(out)


class Similar(Base):
    def get(self, number):
        if not NUMBER.match(number):
            return self.fail(400, "ticket number must look like INC0001234")
        try:
            k = min(max(int(self.get_query_argument("k", "5")), 1), 20)
        except ValueError:
            return self.fail(400, "k must be an integer 1-20")
        from orion_ew.ticketside import vectordb as VD
        if not (VD.EMB.exists() and VD.META.exists()):
            return self.fail(503, "vector index not built")
        emb, meta = VD.load_index(mmap=True)
        pos = np.flatnonzero(meta["number"].to_numpy() == number)
        if not len(pos):
            return self.fail(404, "ticket not in the vector index")
        vec = np.asarray(emb[pos[0]], dtype="float32")
        hits = VD.similar(vec, VD._ts(meta["opened_at"].iloc[[pos[0]]]).iat[0], k=k, known_cause=True)
        self.ok({"ticket": number, "similar": [
            {"number": p["number"], "score": round(float(s), 4), "category": p.get("category"),
             "assignment_group": p.get("assignment_group"), "root_cause": p.get("root_cause"),
             "device_key": A.key(p["host"]) if p.get("host") else None} for _, s, p in hits]})


class Groups(Base):
    def get(self):
        if not C.TRIAGE.exists():
            return self.fail(503, "no triage queue yet")
        q = triage()
        if "dup_group_size" not in q:
            return self.ok({"groups": [], "note": "triage file written before duplicate grouping (B5)"})
        g = q[q["dup_group_size"] > 1].sort_values("opened_at")
        out = []
        for gid, part in g.groupby("dup_group", sort=False):
            out.append({"group": gid, "tickets": len(part), "assignment_group": part["assignment_group"].iat[0],
                        "first_opened": part["opened_at"].min().isoformat(),
                        "max_fused_risk": _clean(part["fused_risk"].max()),
                        "members": records(part, ["number", "opened_at", "state", "short_description"])})
        out.sort(key=lambda r: -r["tickets"])
        self.ok({"open_tickets": len(q), "grouped_tickets": int(len(g)), "groups": out})


def app():
    return tornado.web.Application([
        (r"/health", Health), (r"/alerts", Alerts), (r"/device/([^/]+)", Device),
        (r"/ticket/([^/]+)/similar", Similar), (r"/groups/open", Groups)])


def check():
    """Smoke test: every endpoint once, in-process, against the saved outputs. Returns True if all answer 200."""
    from datetime import datetime

    from tornado.httpclient import AsyncHTTPClient
    from tornado.httpserver import HTTPServer
    from tornado.netutil import bind_sockets

    sockets = bind_sockets(0, "127.0.0.1")
    port = sockets[0].getsockname()[1]
    server = HTTPServer(app())
    server.add_sockets(sockets)
    calls = [("/health", "/health"), ("/alerts", "/alerts"), ("/alerts?tier=High", "/alerts?tier=High"),
             ("/groups/open", "/groups/open")]
    if C.ALERTS.exists() and len(alerts()):
        calls.append(("/device/{device_key}", f"/device/{alerts()['device_key'].iat[0]}"))
    if C.TRIAGE.exists():
        nums = [n for n in triage()["number"].astype(str) if NUMBER.match(n)]
        if nums:
            calls.append(("/ticket/{number}/similar?k=3", f"/ticket/{nums[0]}/similar?k=3"))
    rows = []

    async def run():
        client = AsyncHTTPClient()
        for shown, url in calls:
            r = await client.fetch(f"http://127.0.0.1:{port}{url}", raise_error=False, request_timeout=900)
            try:
                body = json.loads(r.body) if r.body else {}
            except ValueError:
                body = {}
            rows.append({"endpoint": shown, "status": r.code, "bytes": len(r.body or b""),
                         "keys": sorted(body)[:10] if isinstance(body, dict) else []})

    tornado.ioloop.IOLoop.current().run_sync(run)
    server.stop()
    ok = all(r["status"] == 200 for r in rows)
    res = C.THESIS_OUT / "results"
    res.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().isoformat(timespec="seconds")
    (res / "api_check.json").write_text(json.dumps({"generated_at": stamp, "data_home": str(C.HOME.name),
                                                    "all_ok": ok, "endpoints": rows}, indent=2))
    md = [f"# B7 API check", "", f"*Generated {stamp} by `src/orion_ew/serving/api.py --check`: every read-only "
          "endpoint served once on a free 127.0.0.1 port against the saved outputs. Device keys and ticket numbers "
          "used for the calls are not shown.*", "", "| endpoint | status | bytes | response keys |", "|---|---:|---:|---|"]
    md += [f"| `{r['endpoint']}` | {r['status']} | {r['bytes']:,} | {', '.join(r['keys'])} |" for r in rows]
    md += ["", f"**{'All endpoints answered 200.' if ok else 'At least one endpoint failed.'}**", ""]
    (res / "api_check.md").write_text("\n".join(md))
    print("\n".join(md))
    return ok


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8765)
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--check", action="store_true", help="serve every endpoint once, write api_check.md, exit")
    args = ap.parse_args()
    if args.check:
        raise SystemExit(0 if check() else 1)
    app().listen(args.port, address=args.host)
    print(f"Orion API (read-only) on http://{args.host}:{args.port}  data: {C.HOME}")
    tornado.ioloop.IOLoop.current().start()


if __name__ == "__main__":
    main()
