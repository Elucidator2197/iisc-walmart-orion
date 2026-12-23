#!/usr/bin/env python3
"""Prompt D3 runner (BigQuery side). Output only to data/incoming/<pull>/orion_week_<wk>/<table>.jsonl.gz + manifest; never data/raw.

  domains             run the small domain / format / check queries (phase A), save runs/2026-10-24_D3/domains/<name>_raw.json
  phaseA              run every main query whose dry run is <= 200 GB, smallest scan first, <= 1,000 GB in total
  run --only NAME     run one query (phase B after the user's approval: pass --approved; the approval is written to approvals_D3.json)

Per query: dry run -> maximum_bytes_billed = dry run + 10% (bq.start) -> result rows read from the job (free) -> estimate gzip size ->
budget check -> stream in ISO-week parts (newest first), gzip + sha256 verified per part -> after each part re-estimate from the measured
bytes per row; if the rest would break the budget the finished parts are kept, the query is marked partial and the run moves on.
Rows of PCs outside the PC registry / fleet / retired lists (VMs, servers) are dropped locally, as in the earlier pulls.
"""
import argparse
import json
import os
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from d3_env import B, K, SRC  # noqa: E402,F401
import d3_specs as S  # noqa: E402

import orjson  # noqa: E402
import pandas as pd  # noqa: E402
import pyarrow as pa  # noqa: E402
import pyarrow.compute as pc  # noqa: E402

DOM = K.RUN / "domains"
BUDGET = json.loads((K.RUN / "disk_budget.json").read_text())
STORE_FACTOR = BUDGET["store_factor_parquet_per_gz"]
KEEP_FREE = BUDGET["keep_free_after_d3_gb"]
GB = 1e9


def keep_hosts():
    hs = set(pd.read_parquet(K.ROOT / "data" / "fleet" / "pcs.parquet", columns=["host"])["host"].astype(str))
    fl = K.ROOT / "data" / "raw" / "orion" / "_pulls" / "2026-10-23" / "pc_lists" / "fleet_uniform" / "fleet_pcs.csv.gz"
    hs |= set(pd.read_csv(fl, dtype=str, usecols=["host"])["host"])
    ret = K.INCOMING / "retired_pcs" / "all_retired_hosts.csv.gz"
    if ret.exists():
        df = pd.read_csv(ret, dtype=str)
        col = "host" if "host" in df.columns else df.columns[0]
        hs |= set(df[col].astype(str).str.strip().str.lower())
    return {h.strip().lower() for h in hs if isinstance(h, str) and h.strip() and h.strip().lower() != "nan"}


def record_batches(job):
    """Arrow record batches of the query result (one stream through the Storage Read API, so the ORDER BY order is kept).
    The API cannot seek forward ('offset has not been allocated yet'), so a resumed query re-reads the result from row 0 and skips the
    batches whose weeks are already on disk without any other work."""
    result = job.result()
    it = None
    try:
        from google.cloud import bigquery_storage
        it = result.to_arrow_iterable(bqstorage_client=bigquery_storage.BigQueryReadClient())
    except Exception as e:  # noqa: BLE001
        K.log(f"    storage API unavailable ({type(e).__name__}); reading through REST")
    if it is not None:
        yield from it
    else:
        for page in job.result(page_size=50_000).pages:
            yield pa.RecordBatch.from_pylist([dict(r) for r in page])


class W(K.GzWriter):
    def write_batch(self, payload, n, pcs, d0, d1):
        self.f.write(payload)
        self.h.update(payload)
        self.rows += n
        self.pcs.update(pcs)
        for d in (d0, d1):
            if d:
                d = str(d)[:10]
                self.first = d if self.first is None or d < self.first else self.first
                self.last = d if self.last is None or d > self.last else self.last


LOCKS = K.RUN / "locks"


def _alive(pid):
    try:
        os.kill(int(pid), 0)
        return True
    except (OSError, ValueError, TypeError):
        return False


def _prio(name):
    """priority = dry-run scan GB from plan.csv (user rule: smallest first); smaller = more important."""
    try:
        df = pd.read_csv(K.RUN / "plan.csv", usecols=["query", "scan_gb"])
        return float(df.set_index("query")["scan_gb"].get(name, 1e9))
    except Exception:  # noqa: BLE001
        return 1e9


def others_reserved(name):
    """GB that the running D3 queries of HIGHER priority (smaller scan) still expect to write, so parallel runs do not over-commit;
    a query never waits for a lower-priority one - that one yields at its next part check."""
    me, tot = _prio(name), 0.0
    for p in LOCKS.glob("*.lock"):
        if p.stem == name:
            continue
        try:
            d = json.loads(p.read_text())
        except Exception:  # noqa: BLE001
            continue
        if _alive(d.get("pid")) and float(d.get("prio", 1e9)) < me:
            tot += float(d.get("gb", 0))
    return tot


def reserve(name, gb):
    LOCKS.mkdir(parents=True, exist_ok=True)
    (LOCKS / f"{name}.lock").write_text(json.dumps({"pid": os.getpid(), "gb": round(float(gb), 3), "prio": _prio(name), "at": K.now()}))


def take_lock(name):
    """one process per query: O_EXCL lock file with pid and the GB the query still expects to write."""
    LOCKS.mkdir(parents=True, exist_ok=True)
    p = LOCKS / f"{name}.lock"
    try:
        fd = os.open(p, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        os.close(fd)
    except FileExistsError:
        try:
            d = json.loads(p.read_text() or "{}")
        except Exception:  # noqa: BLE001
            d = {}
        if _alive(d.get("pid")) and d.get("pid") != os.getpid():
            return False
    reserve(name, 0.0)
    return True


def d3_gz_written():
    """gz GB of the D3 Orion files already on disk (data/incoming/d3_*)."""
    return sum(f.stat().st_size for f in K.INCOMING.glob("d3_*/*/*.jsonl.gz")) / GB


def avail_gz_gb(name=None):
    """Most gz GB this query may still write. Each gz GB written now costs 1 GB at once and STORE_FACTOR GB later (store build), and the gz
    already written still has its store build ahead:  free - R - STORE_FACTOR*(written + R) >= KEEP_FREE  ->
    R <= (free - KEEP_FREE - STORE_FACTOR*written) / (1 + STORE_FACTOR); minus what the running higher-priority queries still expect to write.
    (Before 24 Oct 22:00 the 'written' term was missing, which overstated the room by 0.39 x written.)"""
    return max(0.0, (K.free_gb() - KEEP_FREE - STORE_FACTOR * d3_gz_written()) / (1 + STORE_FACTOR) - others_reserved(name))


def run_domains():
    cl = B.client()
    DOM.mkdir(parents=True, exist_ok=True)
    for name in sorted((n for n, s in S.SPECS.items() if s["kind"] == "domain"), key=lambda n: n):
        s = S.SPECS[name]
        out = DOM / f"{name}_raw.json"
        if out.exists():
            continue
        nb = B.dry(cl, s["sql"], [], name, "domain")
        job = B.start(cl, s["sql"], [], name, nb)
        B.finish(job, name, nb)
        rows = [dict(r) for r in job.result()]
        out.write_text(json.dumps(rows, default=str))
        K.log(f"[domains] {name}: {len(rows)} result rows, billed {(job.total_bytes_billed or 0) / GB:.2f} GB")


def run_query(name, approved=False, allow_partial=True):
    """allow_partial=False (the CLI default for 'run'): start the paid query only when the room covers the model's estimate of the whole
    output (25 Oct decision PD3-20), so a query is never paid in full to download a part of it."""
    s = S.SPECS[name]
    cl = B.client()
    st = K.load_state().get("done", {}).get(name)
    if st and st.get("complete"):
        K.log(f"[run] {name}: already complete, skipped")
        return
    if approved:
        ap = json.loads(B.APPROVALS.read_text()) if B.APPROVALS.exists() else {}
        ap[name] = {"approved_by": "user (phase B answer)", "when": K.now()}
        B.APPROVALS.write_text(json.dumps(ap, indent=1))
    if not take_lock(name):
        K.log(f"[run] {name}: another process is running it - skipped")
        return
    try:
        _run_query(name, s, cl, allow_partial)
    finally:
        try:
            (LOCKS / f"{name}.lock").unlink()
        except FileNotFoundError:
            pass


def _run_query(name, s, cl, allow_partial=True):
    t0 = time.time()
    nb = B.dry(cl, s["sql"], [], name, "data")
    est_bpr = 7 + sum(c * (s.get("est") or {}).get(k, 0) for k, c in (("num", 1.2), ("cat", 1.5), ("cnt", 0.6), ("days", 1.0)))
    est_gz = s["est_rows"] * est_bpr / GB
    K.log(f"[run] {name}: scan {nb / GB:,.1f} GB (${nb / 1e12 * K.USD_PER_TB:.2f}); model estimate {est_gz:.2f} GB gz; "
          f"free {K.free_gb():.1f} GB; may still write {avail_gz_gb(name):.2f} GB (other queries reserve {others_reserved(name):.2f} GB)")
    reserve(name, est_gz * 1.3)
    need = 0.02 if allow_partial else est_gz
    room = avail_gz_gb(name)
    if room < need:
        K.log(f"[run] {name}: SKIPPED - no room in the budget: may write {room:.2f} GB, needs {need:.2f} GB "
              f"(free {K.free_gb():.1f} GB, keep {KEEP_FREE:.1f} GB); nothing was billed")
        K.update_state(f"done/{name}", {"complete": False, "skipped": "disk budget", "free_gb": round(K.free_gb(), 2),
                                        "room_gb": round(room, 2), "needed_gb": round(need, 2), "checked": K.now()})
        return
    job = B.start(cl, s["sql"], [], name, nb)
    B.finish(job, name, nb)
    billed = job.total_bytes_billed or 0
    result = job.result()
    nrows = int(result.total_rows or 0)
    K.log(f"[run] {name}: query done, result {nrows:,} rows, billed {billed / GB:,.1f} GB (${billed / 1e12 * K.USD_PER_TB:.2f}), "
          f"{(time.time() - t0) / 60:.1f} min; model estimate {nrows * est_bpr / GB:.2f} GB gz")
    K.update_state(f"done/{name}/result_rows", nrows)
    keep = pa.array(sorted(keep_hosts()), type=pa.string())
    pull, table = s["pull"], s["out_table"]
    st = {"cur": None, "w": None, "seen": 0, "kept": 0, "wk_rows": 0, "wk_done": [], "files": [], "gz": 0, "rows": 0, "stopped": None}

    def add_file(r, wk, wk_rows):
        f = f"{pull}/orion_week_{wk}/{table}.jsonl.gz"
        share = wk_rows / max(nrows, 1)
        K.manifest_add({"source": "orion", "table": s["table"], "pull": pull, "group": "all", "week": wk, "file": f, **r,
                        "bytes_scanned": int(billed * share), "cost_usd": round(billed * share / 1e12 * K.USD_PER_TB, 4),
                        "query_job": job.job_id[:12], "pulled_at": K.now(),
                        "notes": f"Prompt D3 {name}: {s.get('purpose', '')}; rows of PCs outside the registry/fleet/retired lists dropped locally"})
        st["files"].append({"week": wk, "rows": r["rows"], "pcs": r["pcs"], "bytes": r["size_bytes"], "first": r["first_day"], "last": r["last_day"]})
        st["gz"] += r["size_bytes"]
        st["rows"] += r["rows"]

    def close_week():
        if st["w"] is None:
            return
        wk = st["cur"]
        r = st["w"].close()
        (K.INCOMING / pull / f"orion_week_{wk}" / f"{table}.done").write_text(f"{r['rows']} rows\n")
        add_file(r, wk, st["wk_rows_seen"])
        K.log(f"[run] {name} {wk}: {r['rows']:,} rows, {r['pcs']:,} PCs, {r['size_bytes'] / 1e6:,.0f} MB gz "
              f"({r['size_bytes'] / max(r['rows'], 1):.1f} B/row); free {K.free_gb():.1f} GB")
        st["w"] = None

    def resume_stats(wk):
        """a part finished by an earlier (interrupted) run of this query: take its numbers from the manifest"""
        m = K.MANIFEST
        if m.exists():
            df = pd.read_csv(m, dtype=str, keep_default_na=False)
            row = df[(df.pull == pull) & (df.week == wk) & (df.file == f"{pull}/orion_week_{wk}/{table}.jsonl.gz")]
            if len(row):
                r = row.iloc[-1]
                st["files"].append({"week": wk, "rows": int(r.rows), "pcs": int(r.pcs), "bytes": int(r.size_bytes), "first": r.first_day, "last": r.last_day})
                st["gz"] += int(r.size_bytes)
                st["rows"] += int(r.rows)

    st["wk_rows_seen"] = 0
    existing = sorted((f.parent.name.replace("orion_week_", "") for f in (K.INCOMING / pull).glob(f"orion_week_*/{table}.done")), reverse=True)
    for wk in existing:                       # parts of an earlier run of this query (newest weeks first, no gaps): take their numbers, do not read them again
        resume_stats(wk)
    existing_set = set(existing)
    if existing:
        K.log(f"[run] {name}: {len(existing)} parts already on disk ({existing[-1]}..{existing[0]}, {st['rows']:,} rows, {st['gz'] / 1e6:,.0f} MB); "
              f"the result is read again from the start and those weeks are skipped")
    try:
        for rb in record_batches(job):
            st["seen"] += rb.num_rows
            names = rb.schema.names
            if existing_set and "wk" in names:
                wset = set(pc.unique(rb["wk"]).to_pylist())
                if wset <= existing_set:            # only weeks that are already on disk: nothing to filter or write
                    st["cur"] = min(wset)
                    continue
            if "host" in names:
                h = rb["host"]
                mask = pc.fill_null(pc.or_(pc.is_in(h, value_set=keep), pc.is_null(h)), False)
                rb = rb.filter(mask)
            if rb.num_rows == 0:
                continue
            cols = [pc.round(rb.column(i), ndigits=4) if pa.types.is_floating(f.type) else rb.column(i) for i, f in enumerate(rb.schema)]
            rb = pa.RecordBatch.from_arrays(cols, names=names)
            wks = sorted(pc.unique(rb["wk"]).to_pylist(), reverse=True)     # rows arrive sorted by week, newest first
            for wk in wks:
                part = rb.filter(pc.equal(rb["wk"], wk)) if len(wks) > 1 else rb
                if wk != st["cur"]:
                    if st["cur"] is not None:
                        close_week()
                        st["wk_done"].append(st["cur"])
                        st["wk_rows_seen"] = 0
                    if wk in st["wk_done"]:
                        raise RuntimeError(f"week {wk} arrived again: result not sorted by week")
                    part_done = (K.INCOMING / pull / f"orion_week_{wk}" / f"{table}.done").exists()
                    if st["cur"] is not None and not part_done and st["files"]:
                        # about to write a new part: re-estimate from the measured bytes per row. The reservation is what the rest of the query
                        # still needs (lower-priority queries wait for it); the query stops when the NEXT part would not fit any more, so the
                        # budget is used up to its last part (finished parts are kept, the query is marked partial).
                        bpr = st["gz"] / max(st["rows"], 1)
                        keep_ratio = st["rows"] / max(st["seen"] - rb.num_rows, 1)
                        need = max(nrows - st["seen"], 0) * keep_ratio * bpr * 1.1 / GB
                        reserve(name, need)
                        next_part = max(f["bytes"] for f in st["files"][-3:]) * 1.1 / GB
                        if next_part > avail_gz_gb(name):
                            st["stopped"] = (f"stopped before {wk}: the next part needs about {next_part:.3f} GB gz, room {avail_gz_gb(name):.3f} GB "
                                             f"(free {K.free_gb():.1f} GB, keep {KEEP_FREE:.1f} GB incl. the store build of the gz already written); "
                                             f"about {need:.2f} GB gz of the query is not written (at the measured {bpr:.1f} B/row)")
                            break
                    st["cur"] = wk
                    if part_done:
                        K.log(f"[run] {name} {wk}: part exists, skipped (resume)")
                        st["w"] = None
                    else:
                        st["w"] = W(K.INCOMING / pull / f"orion_week_{wk}" / f"{table}.jsonl.gz")
                if st["w"] is None:
                    continue
                dmin = dmax = None
                if "day" in part.schema.names:
                    mm = pc.min_max(part["day"]).as_py()
                    dmin, dmax = mm["min"], mm["max"]
                pcs = set(pc.unique(part["host"]).drop_null().to_pylist()) if "host" in part.schema.names else set()
                sub = part.select([n for n in part.schema.names if not (n == "wk" and "day" in part.schema.names)])
                payload = b"\n".join(orjson.dumps(r) for r in sub.to_pylist()) + b"\n"
                st["w"].write_batch(payload, part.num_rows, pcs, dmin, dmax)
                st["wk_rows_seen"] += part.num_rows
                st["kept"] += part.num_rows
            if st["stopped"]:
                break
            K.check_disk()
        if not st["stopped"]:
            close_week()
        elif st["w"] is not None:
            st["w"].abort()
    except BaseException:
        if st["w"] is not None:
            st["w"].abort()
        raise
    stats, seen, stopped = {"files": st["files"], "gz": st["gz"], "rows": st["rows"]}, st["seen"], st["stopped"]
    complete = not stopped
    K.update_state(f"done/{name}", {"complete": complete, "partial": not complete, "stopped": stopped, "result_rows": nrows,
                                    "rows_kept": stats["rows"], "rows_seen": seen, "weeks": [f["week"] for f in stats["files"]],
                                    "gz_bytes": stats["gz"], "billed_bytes": billed, "files": stats["files"], "finished": K.now(),
                                    "minutes": round((time.time() - t0) / 60, 1)})
    K.log(f"[run] {name} {'COMPLETE' if complete else 'PARTIAL'}: {stats['rows']:,} rows kept of {seen:,}, {len(stats['files'])} weeks, "
          f"{stats['gz'] / GB:.2f} GB gz, billed {billed / GB:,.1f} GB, {(time.time() - t0) / 60:.1f} min; free {K.free_gb():.1f} GB"
          + (f"; {stopped}" if stopped else ""))


def phase_a(only=None):
    cl = B.client()
    sized = []
    for name, s in S.SPECS.items():
        if s["kind"] == "domain" or (only and name not in only):
            continue
        nb = B.dry(cl, s["sql"], [], name, "data")
        if nb <= K.BUDGET_PER_QUERY_BYTES:
            sized.append((nb, name))
    sized.sort()
    K.log("[phaseA] order (smallest scan first): " + ", ".join(f"{n} {b / GB:.1f}GB" for b, n in sized))
    for nb, name in sized:
        try:
            run_query(name)
        except B.NeedApproval as e:
            K.log(f"[phaseA] {name}: {e}")
        except Exception as e:  # noqa: BLE001
            K.log(f"[phaseA] {name}: FAILED {type(e).__name__}: {str(e)[:300]} - moving on")
            K.update_state(f"done/{name}", {"complete": False, "failed": f"{type(e).__name__}: {str(e)[:300]}"})
    K.log(f"[phaseA] finished; billed so far {K.billed_total() / GB:,.1f} GB; free {K.free_gb():.1f} GB")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["domains", "phaseA", "run"])
    ap.add_argument("--only", default="")
    ap.add_argument("--approved", action="store_true")
    ap.add_argument("--allow-partial", action="store_true", help="start the query when there is room for the first part only (stops at the first part that does not fit)")
    a = ap.parse_args()
    K.log(f"[d3_run] {a.cmd} {a.only}; free {K.free_gb():.1f} GB; keep-free {KEEP_FREE:.1f} GB; billed so far {K.billed_total() / GB:,.1f} GB")
    if a.cmd == "domains":
        run_domains()
    elif a.cmd == "phaseA":
        phase_a([x for x in a.only.split(',') if x] or None)
    else:
        run_query(a.only, approved=a.approved, allow_partial=a.allow_partial)


if __name__ == "__main__":
    main()
