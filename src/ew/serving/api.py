"""Read-only HTTP API over the results (tornado; binds to 127.0.0.1 unless --host is given).

  GET /health                       status, the served variant, the contests that have results
  GET /contests                     every contest of run_order: scale of its winner, rows, failed, skipped
  GET /alerts?fold=W&tier=High      the weekly list of the served variant (predictions saved by its contest), tiers High / Elevated
  GET /device/{pc_key}              scores of one PC (salted key) in every fold of the served variant's contest, with its tier; reasons need a frozen model
  GET /ticket/{number}/similar?k=5  the most similar past tickets by the saved embeddings (cosine; only tickets with a saved embedding)
  GET /groups/open                  duplicate groups of the duplicates contest (ticket keys)

Devices are identified only by their salted key; no host name, serial number or user name is read or returned. Read-only: no endpoint writes anything. An answer whose
data does not exist yet is HTTP 503 with {"error": "not computed yet: ..."}. `python -m ew.serving.api --check` serves every endpoint once on a free port against
the saved results and writes results/_api_check.json (exit code 1 if an endpoint answers anything but 200 or a documented 503). Settings: project.yaml (run_order).
"""

from __future__ import annotations

import argparse
import json
import re
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

import numpy as np
import pandas as pd
import tornado.ioloop
import tornado.web

from ew.core import paths
from ew.serving import pipeline as PL
from ew.serving import predict as PR
from ew.serving import version

KEY = re.compile(r"^pc_[0-9a-f]{12}$")
NUMBER = re.compile(r"^INC\d{4,12}$")
FOLD = re.compile(r"^\d{4}-W\d{2}$")
TIERS = {"High", "Elevated", "Other"}


def clean(v: Any) -> Any:
    if isinstance(v, (np.floating, float)):
        return None if not np.isfinite(v) else round(float(v), 5)
    if isinstance(v, np.integer):
        return int(v)
    if isinstance(v, (np.bool_,)):
        return bool(v)
    if isinstance(v, pd.Timestamp):
        return v.isoformat()
    return v


def records(df: pd.DataFrame, cols: List[str]) -> List[Dict[str, Any]]:
    cols = [c for c in cols if c in df.columns]
    return [{c: clean(v) for c, v in zip(cols, r)} for r in df[cols].itertuples(index=False)]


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

    def not_computed(self, what: str):
        self.fail(503, f"{PL.NOT_COMPUTED}: {what}")

    def write_error(self, status_code, **kwargs):              # never leak tracebacks
        self.finish(json.dumps({"error": self._reason}))


class Health(Base):
    def get(self):
        have = [o["contest"] for o in PL.contest_overview() if o["winner_scale"]]
        self.ok({"status": "ok", "served_variant": version.served_variant(), "contests_with_a_winner": have})


class Contests(Base):
    def get(self):
        self.ok({"contests": PL.contest_overview()})


class Alerts(Base):
    def get(self):
        fold = self.get_query_argument("fold", None)
        tier = self.get_query_argument("tier", None)
        if fold and not FOLD.match(fold):
            return self.fail(400, "fold must look like 2026-W37")
        if tier is not None and tier not in TIERS:
            return self.fail(400, f"tier must be one of {sorted(TIERS)}")
        a = PL.weekly_alerts(fold=fold)
        if a.empty:
            return self.not_computed(f"no predictions of the served variant ({version.served_variant()})")
        if tier:
            a = a[a["tier"] == tier]
        self.ok({"variant": version.served_variant(), "scale": a["scale"].iloc[0] if len(a) else None, "count": len(a),
                 "alerts": records(a, ["rank", "pc_key", "ref_day", "score", "tier", "fold"])})


class Device(Base):
    def get(self, key):
        if not KEY.match(key):
            return self.fail(400, "device id must look like pc_ + 12 hex characters")
        p = PL.predictions(version.contest_of())
        if p.empty:
            return self.not_computed("no predictions of the served variant")
        d = p[p["pc_key"] == key]
        if d.empty:
            return self.fail(404, "unknown device")
        tiers = []
        for fold, g in p.groupby("fold"):
            r = g.sort_values("score", ascending=False).reset_index(drop=True)
            hit = r.index[r["pc_key"] == key]
            if len(hit):
                tiers.append({"fold": fold, "rank": int(hit[0]) + 1, "score": clean(r.loc[hit[0], "score"]), "ref_day": clean(r.loc[hit[0], "ref_day"])})
        reasons = {"status": f"{PL.NOT_COMPUTED}: needs the frozen model (models/{version.served_variant()})"} if PR.load_model(version.served_variant()) is None else {"status": "model frozen; ask /score"}
        self.ok({"device": key, "variant": version.served_variant(), "folds": tiers, "reasons": reasons})


class Similar(Base):
    def get(self, number):
        if not NUMBER.match(number):
            return self.fail(400, "ticket number must look like INC0001234")
        try:
            k = min(max(int(self.get_query_argument("k", "5")), 1), 20)
        except ValueError:
            return self.fail(400, "k must be an integer 1-20")
        from ew.explain.embed import EmbeddingStore
        store = EmbeddingStore()
        idx = store._saved_index()
        if number not in idx or store._saved is None:
            return self.not_computed("this ticket has no saved embedding")
        emb = store._saved
        q = np.asarray(emb[idx[number]], dtype="float32")
        sims = np.empty(len(emb), dtype="float32")
        for a in range(0, len(emb), 100_000):
            sims[a:a + 100_000] = np.asarray(emb[a:a + 100_000], dtype="float32") @ q
        sims[idx[number]] = -1
        top = np.argsort(-sims)[:k]
        inv = {i: n for n, i in idx.items()}
        self.ok({"ticket": number, "similar": [{"number": inv[int(i)], "score": clean(sims[int(i)])} for i in top]})


class Groups(Base):
    def get(self):
        p = PL.predictions("duplicates")
        if p.empty or "group" not in p.columns:
            return self.not_computed("no duplicate-group predictions")
        sizes = p.groupby(["fold", "group"]).size().rename("tickets").reset_index()
        g = sizes[sizes["tickets"] > 1].sort_values("tickets", ascending=False).head(100)
        out = []
        for r in g.itertuples():
            members = p[(p["fold"] == r.fold) & (p["group"] == r.group)]["pc_key"].tolist()[:20]
            out.append({"fold": r.fold, "group": r.group, "tickets": int(r.tickets), "members": members})
        self.ok({"groups": out, "tickets_in_groups": int(sizes[sizes["tickets"] > 1]["tickets"].sum())})


def app():
    return tornado.web.Application([(r"/health", Health), (r"/contests", Contests), (r"/alerts", Alerts), (r"/device/([^/]+)", Device),
                                    (r"/ticket/([^/]+)/similar", Similar), (r"/groups/open", Groups)])


def check(out: Optional[Path] = None) -> bool:
    """Every endpoint once, in process, on a free 127.0.0.1 port, against the saved results; writes results/_api_check.json (or `out`)."""
    from tornado.httpclient import AsyncHTTPClient
    from tornado.httpserver import HTTPServer
    from tornado.netutil import bind_sockets

    sockets = bind_sockets(0, "127.0.0.1")
    port = sockets[0].getsockname()[1]
    server = HTTPServer(app())
    server.add_sockets(sockets)
    calls = [("/health", "/health"), ("/contests", "/contests"), ("/alerts", "/alerts"), ("/alerts?tier=High", "/alerts?tier=High"), ("/groups/open", "/groups/open")]
    a = PL.weekly_alerts()
    if len(a):
        calls.append(("/device/{pc_key}", f"/device/{a['pc_key'].iloc[0]}"))
    else:
        calls.append(("/device/{pc_key}", "/device/pc_000000000000"))
    from ew.explain.embed import EmbeddingStore
    idx = EmbeddingStore()._saved_index()
    calls.append(("/ticket/{number}/similar?k=3", f"/ticket/{next(iter(idx), 'INC0000001')}/similar?k=3"))
    rows = []

    async def run():
        client = AsyncHTTPClient()
        for shown, url in calls:
            r = await client.fetch(f"http://127.0.0.1:{port}{url}", raise_error=False, request_timeout=900)
            try:
                body = json.loads(r.body) if r.body else {}
            except ValueError:
                body = {}
            rows.append({"endpoint": shown, "status": r.code, "bytes": len(r.body or b""), "keys": sorted(body)[:10] if isinstance(body, dict) else [],
                         "note": body.get("error") if isinstance(body, dict) else None})

    tornado.ioloop.IOLoop.current().run_sync(run)
    server.stop()
    ok = all(r["status"] == 200 or (r["status"] == 503 and str(r["note"]).startswith(PL.NOT_COMPUTED)) for r in rows)
    p = out or (paths.get_results_dir() / "_api_check.json")
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps({"generated_at": time.strftime("%Y-%m-%dT%H:%M:%S"), "all_ok": ok, "endpoints": rows}, indent=1), encoding="utf-8")
    return ok


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8765)
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--check", action="store_true", help="serve every endpoint once, write results/_api_check.json, exit")
    args = ap.parse_args()
    if args.check:
        raise SystemExit(0 if check() else 1)
    app().listen(args.port, address=args.host)
    print(f"Orion API (read-only) on http://{args.host}:{args.port}")
    tornado.ioloop.IOLoop.current().start()


if __name__ == "__main__":
    main()
