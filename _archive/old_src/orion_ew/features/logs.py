"""S1 - Log templates: turn raw Windows event-log rows into a small vocabulary of event templates.

Orion's system_events_daily_log is a curated feed of ~21 Windows event types (source + event ID: storage
diagnostics, plug-and-play, WHEA hardware errors, unexpected shutdowns, update failures, service crashes, ...). The
same event type carries many message variants (driver names, error codes, device paths), so Drain3 (He et al.,
2017) mines templates per event type after masking GUIDs, hex codes, device paths and numbers, over the unique
messages only. event_details_daily_log (app crashes incl. Macs, network latency, outages) adds one token per category.

Input:  the S0 pull (data/raw/orion/<table>/<week>/option_a.jsonl.gz, via data/store.py) when complete (every
        device), else the September ticket-device pulls (sep_incident_pull files; deduplicated across overlapping
        windows). Files are parsed in parallel into integer-coded arrays (~200M rows fit in memory).
Output: artifacts/log_events.parquet     host, ts, day, level, source, event_id, template_id, n - one row per run
                                         of the same template on the same device and day (n = events in the run;
                                         storage-diagnostic floods repeat thousands of times)
        artifacts/log_templates.parquet  template_id, source, event_id, template, events, devices, level mix
        outputs/thesis/results/s1_log_templates.md
Run: python3 -m orion_ew.features.logs
"""

import glob
from pathlib import Path
import gzip
import os
import re
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import orjson
import pandas as pd

from orion_ew.common import config as C
from orion_ew.evaluation import evaluation as EV
from orion_ew.data.ingest import short_host
from orion_ew.common.config import module_paths as _paths, module_settings as _cfg

EVENTS, TEMPLATES = _paths("features.logs")["EVENTS"], _paths("features.logs")["TEMPLATES"]
RESULTS = _paths("features.logs")["RESULTS"]
LEVELS = _cfg("features", "logs")["LEVELS"]
SYS, DET = _cfg("features", "logs")["SYS"], _cfg("features", "logs")["DET"]
MASKS = [(re.compile(r"\{?[0-9A-Fa-f]{8}-[0-9A-Fa-f]{4}-[0-9A-Fa-f]{4}-[0-9A-Fa-f]{4}-[0-9A-Fa-f]{12}\}?"), "<GUID>"),
         (re.compile(r"\b(?:[A-Z]+\\)+\S+"), "<DEVPATH>"),
         (re.compile(r"0x[0-9A-Fa-f]+"), "<HEX>"),
         (re.compile(r"\b\d+(?:[.:]\d+)*\b"), "<NUM>")]


def option_a_complete():
    from orion_ew.data import store as ST
    return all(ST.pull_complete("option_a", t) for t in (SYS, DET))


def log_hosts():
    """Devices whose log and version tables were pulled (S0); the later top-up has core telemetry only."""
    from orion_ew.features import features as F
    from orion_ew.data import store as ST
    path = ST.pull_file("option_a", "hosts.json")
    hosts = set(orjson.loads(path.read_bytes())) if path.exists() else \
        set(pd.read_parquet(C.DEVICES, columns=["host"])["host"].dropna())
    return hosts - F.virtual_hosts() if C.EXCLUDE_VIRTUAL else hosts


def sources(kind):
    """Raw files for kind in {SYS, DET}: the S0 weekly pull if complete, else the older ticket-device pulls."""
    from orion_ew.data import store as ST
    if option_a_complete():
        return [str(p) for p in ST.orion_files(kind, "option_a")]
    return [str(p) for p in ST.orion_files(kind, "sep_incident_pull")]


def mask(msg):
    for rx, tok in MASKS:
        msg = rx.sub(tok, msg)
    return " ".join(msg.split())


class Codes:
    def __init__(self):
        self.ids, self.names = {}, []

    def __call__(self, s):
        i = self.ids.get(s)
        if i is None:
            i = self.ids[s] = len(self.names)
            self.names.append(s)
        return i


def _read(args):
    """Worker: one raw file -> integer-coded columns + the local code books."""
    path, kind = args
    host, typ, msg, lvl = Codes(), Codes(), Codes(), Codes()
    cols = {k: [] for k in ("host", "ts", "day", "lvl", "typ", "msg")}
    opener = gzip.open if path.endswith(".gz") else open
    with opener(path, "rb") as f:
        for line in f:
            try:
                r = orjson.loads(line)
            except orjson.JSONDecodeError:
                continue
            if kind == SYS:
                level, src = r.get("level") or "", r.get("source") or ""
                if level not in LEVELS or not src:
                    continue
                ts = r.get("time_created") or ""
                ts = ts[:19].replace(" ", "T") if ts[:1].isdigit() else "NaT"
                t, m = f"{src}|{r.get('event_id') or ''}", r.get("message") or ""
            else:
                cat, ts = r.get("event_category") or "", r.get("start_time_utc") or ""
                if not cat or not ts[:1].isdigit():   # corrupt rows spill multi-line evidence into the category
                    continue
                ts, level, t, m = f"{ts[6:10]}-{ts[0:2]}-{ts[3:5]}T{ts[11:19]}", "Event", f"EventDetails|{cat}", ""
            cols["host"].append(host(short_host(r.get("computer_name"))))
            cols["ts"].append(ts)
            cols["day"].append(str(r.get("load_date") or "NaT")[:10])
            cols["lvl"].append(lvl(level))
            cols["typ"].append(typ(t))
            cols["msg"].append(msg(m))
    out = {k: np.asarray(v, dtype=np.int32) for k, v in cols.items() if k not in ("ts", "day")}
    out["ts"] = np.array(cols["ts"], dtype="datetime64[s]").astype(np.int64)
    day = np.array(cols["day"], dtype="datetime64[D]")
    ok = ~np.isnat(day)
    out = {k: v[ok] for k, v in out.items()}
    out["day"] = day[ok].astype(np.int64).astype(np.int32)
    return path, out, {"host": host.names, "typ": typ.names, "msg": msg.names, "lvl": lvl.names}


def read_all(log=print):
    """Parse every system-event and event-detail file in parallel; remap local codes to global ones."""
    jobs = [(p, SYS) for p in sources(SYS)] + [(p, DET) for p in sources(DET)]
    jobs.sort(key=lambda j: -os.path.getsize(j[0]))
    books = {k: Codes() for k in ("host", "typ", "msg", "lvl")}
    parts = []
    with ProcessPoolExecutor(max_workers=min(6, os.cpu_count() or 4)) as ex:
        for path, out, names in ex.map(_read, jobs):
            for k, book in books.items():
                remap = np.array([book(s) for s in names[k]], dtype=np.int32)
                if len(out[k]):
                    out[k] = remap[out[k]]
            parts.append(out)
            log(f"  {Path(path).relative_to(C.DATA)}: {len(out['host']):,} events")
    ev = {k: np.concatenate([p[k] for p in parts]) for k in parts[0]}
    if not option_a_complete():   # older pulls overlap in time: drop exact repeats
        key = pd.DataFrame(ev).duplicated(["host", "ts", "typ", "msg"]).to_numpy()
        ev = {k: v[~key] for k, v in ev.items()}
    return ev, {k: b.names for k, b in books.items()}


def mine(ev, names, log=print):
    """Drain3 per event type over unique (type, masked message); returns a template code per row + the table."""
    from drain3 import TemplateMiner
    from drain3.template_miner_config import TemplateMinerConfig
    cfg = TemplateMinerConfig()
    cfg.drain_sim_th, cfg.drain_depth, cfg.profiling_enabled = 0.5, 4, False
    pairs, inv = np.unique(ev["typ"].astype(np.int64) * len(names["msg"]) + ev["msg"], return_inverse=True)
    p_typ, p_msg = pairs // len(names["msg"]), pairs % len(names["msg"])
    masked = {}
    tmpl_of_pair, text = np.empty(len(pairs), dtype=object), {}
    for t in np.unique(p_typ):
        tname = names["typ"][t]
        src, eid = tname.split("|", 1)
        idx = np.flatnonzero(p_typ == t)
        if src == "EventDetails":
            tmpl_of_pair[idx] = text_id = f"ED:{eid}"
            text[text_id] = eid
            continue
        msgs = [masked.setdefault(m, mask(names["msg"][m])) for m in p_msg[idx]]
        miner = TemplateMiner(config=cfg)
        for m in dict.fromkeys(msgs):
            miner.add_log_message(m)
        for i, m in zip(idx, msgs):
            c = miner.match(m)
            tid = f"{src}:{eid}:{c.cluster_id if c else 0}"
            tmpl_of_pair[i] = tid
            text[tid] = c.get_template() if c else m
    tcodes = Codes()
    pair_code = np.array([tcodes(t) for t in tmpl_of_pair], dtype=np.int32)
    n_raw = sum(1 for t in np.unique(p_typ) if not names["typ"][t].startswith("EventDetails|"))
    sys_msgs = {names["msg"][m] for m, t in zip(p_msg, p_typ) if not names["typ"][t].startswith("EventDetails|")}
    stats = {"raw_messages": len(sys_msgs), "masked": len({mask(m) for m in sys_msgs}), "event_types": n_raw}
    log(f"  Drain3: {stats['raw_messages']:,} raw messages -> {stats['masked']:,} after masking -> "
        f"{sum(1 for t in tcodes.names if not t.startswith('ED:')):,} templates over {n_raw} event types")
    return pair_code[inv], tcodes.names, text, stats


def collapse_runs(ev, tmpl):
    """Sort by device and time; one row per run of the same template on the same device and day, n = run length."""
    order = np.lexsort((ev["ts"], ev["host"]))
    h, d, t = ev["host"][order], ev["day"][order], tmpl[order]
    start = np.r_[True, (h[1:] != h[:-1]) | (d[1:] != d[:-1]) | (t[1:] != t[:-1])]
    idx = np.flatnonzero(start)
    n = np.diff(np.r_[idx, len(order)]).astype(np.int32)
    keep = order[idx]
    return {k: v[keep] for k, v in ev.items()}, tmpl[keep], n


def run(log=print):
    log("[logs] S1: Drain3 log templates" + (" (S0 pull, every device)" if option_a_complete() else ""))
    ev, names = read_all(log)
    tmpl, tnames, text, stats = mine(ev, names, log)
    nt, nl = len(tnames), len(names["lvl"])
    lv = np.bincount(tmpl.astype(np.int64) * nl + ev["lvl"], minlength=nt * nl).reshape(nt, nl)
    pairs = np.unique(tmpl.astype(np.int64) * len(names["host"]) + ev["host"])
    tab = pd.DataFrame({"template_id": tnames, "events": lv.sum(1),
                        "devices": np.bincount(pairs // len(names["host"]), minlength=nt)})
    for lname in ("Critical", "Error", "Warning"):
        tab[lname.lower()] = lv[:, names["lvl"].index(lname)] if lname in names["lvl"] else 0
    tab["source"] = np.where(tab["template_id"].str.startswith("ED:"), "EventDetails",
                             tab["template_id"].str.rsplit(":", n=2).str[0])
    tab["event_id"] = np.where(tab["source"] == "EventDetails", tab["template_id"].str[3:],
                               tab["template_id"].str.split(":").str[-2])
    tab["template"] = tab["template_id"].map(text)
    tab = tab.sort_values("events", ascending=False).reset_index(drop=True)
    total = len(ev["host"])
    ev, tmpl, n = collapse_runs(ev, tmpl)
    src = [s.split("|", 1) for s in names["typ"]]
    src_names, eid_names = sorted({a for a, _ in src}), sorted({b for _, b in src})
    src_code = np.array([src_names.index(a) for a, _ in src], dtype=np.int32)
    eid_code = np.array([eid_names.index(b) for _, b in src], dtype=np.int32)
    out = pd.DataFrame({
        "host": pd.Categorical.from_codes(ev["host"], names["host"]),
        "ts": pd.to_datetime(np.where(ev["ts"] == np.iinfo(np.int64).min, np.nan, ev["ts"]), unit="s"),
        "day": pd.to_datetime(ev["day"].astype("int64"), unit="D"),
        "level": pd.Categorical.from_codes(ev["lvl"], names["lvl"]),
        "source": pd.Categorical.from_codes(src_code[ev["typ"]], src_names),
        "event_id": pd.Categorical.from_codes(eid_code[ev["typ"]], eid_names),
        "template_id": pd.Categorical.from_codes(tmpl, tnames), "n": n})
    out.to_parquet(EVENTS, index=False)
    tab.to_parquet(TEMPLATES, index=False)
    write_md(out, tab, stats, total)
    log(f"  {total:,} events -> {len(out):,} runs on {out['host'].nunique():,} devices -> {EVENTS.name}, "
        f"{TEMPLATES.name}")
    return out, tab


def write_md(ev, tab, stats, total):
    RESULTS.mkdir(parents=True, exist_ok=True)
    sys_t = tab[tab["source"] != "EventDetails"]
    per_type = sys_t.groupby(["source", "event_id"]).agg(events=("events", "sum"), templates=("template_id", "size"),
                                                          max_devices=("devices", "max")) \
        .reset_index().sort_values("events", ascending=False)
    top = sys_t.head(25)[["template_id", "events", "devices", "critical", "error", "warning", "template"]]
    top = top.assign(template=top["template"].str[:110])
    dev = pd.read_parquet(C.DEVICES, columns=["host", "pool"])
    inc_hosts = set(pd.read_parquet(C.INCIDENTS, columns=["host"])["host"].dropna())
    hosts = set(ev["host"].astype(str))
    ctrl = set(dev.loc[dev["pool"] == "control_pull", "host"]) - inc_hosts
    n_sys = int(sys_t["events"].sum())
    lines = ["# S1 - Log templates (Drain3)", "",
             f"*{n_sys:,} Critical / Error / Warning Windows events and {total - n_sys:,} event-detail events on "
             f"{len(hosts):,} devices, {ev['day'].min():%d %b} - {ev['day'].max():%d %b %Y}. Masks: GUIDs, device "
             "paths, hex codes, numbers. Drain3 similarity 0.5, depth 4, one miner per event type, over unique "
             f"messages. Stored as {len(ev):,} runs (same template, device and day). Mining uses every date but no "
             "labels; every downstream model (S2, B3, S3/F5) fits its template vocabulary on its own learning days "
             "only and maps later templates to one 'unseen' bucket (V4).*", "",
             f"- Raw messages: **{stats['raw_messages']:,}** distinct -> **{stats['masked']:,}** after masking -> "
             f"**{len(sys_t):,} templates** over {stats['event_types']} event types (source + event ID), plus "
             f"{(tab['source'] == 'EventDetails').sum()} event-detail categories.",
             f"- Coverage: {len(hosts & inc_hosts):,} devices with a ticket and {len(hosts & ctrl):,} clean controls "
             f"(of {len(ctrl):,}) have at least one event."
             + ("" if len(hosts & ctrl) else " **No clean control has logs: pulled for ticket devices only.**"),
             "- Orion's event feed is curated (about 21 event types), not the full Windows event log, so the log "
             "vocabulary is small by design.", "",
             "## Event types", "", EV._md(per_type, index=False), "",
             "## Top 25 templates", "", EV._md(top, index=False), "",
             "## Event-detail categories", "",
             EV._md(tab[tab["source"] == "EventDetails"][["template_id", "events", "devices"]], index=False), ""]
    (RESULTS / "s1_log_templates.md").write_text("\n".join(lines), encoding="utf-8")


if __name__ == "__main__":
    run()
