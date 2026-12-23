"""Read-only profile of the raw jsonl tables (<= W39 week folders only; rows after the cut-off day are skipped and counted). Output: scan_<table>.json (aggregates + candidate examples, in memory only)."""
import gzip, json, os, re, sys, hashlib, collections, multiprocessing as mp
sys.path.insert(0, "<project>/src")
from ew.core import privacy
ROOT = "<project>/data/raw/orion"
CUTOFF = "2026-09-27"
LIMIT = int(os.environ.get("LIMIT", "0"))
IDCOLS = {"computer_name", "host", "computer_id", "serial", "serial_number"}
SALT = privacy.get_salt()
TABLES = {  # table -> (folder, day column)
    "device_performance_daily_summary": ("device_performance_daily_summary", "load_date"),
    "device_daily_detail": ("device_daily_detail", "load_date"),
    "event_details_daily_log": ("event_details_daily_log", "load_date"),
    "application_crash_daily_log": ("application_crash_daily_log", "load_date"),
    "system_events_daily_log": ("system_events_daily_log", "load_date"),
    "d3_system_events": ("system_events_daily", "day"),
    "d3_events": ("events_daily", "day"),
}
TEXTCOLS = {"message", "event_evidence", "process_name"}
SENT = {"null", "none", "nan", "n/a", "na", "undefined", "nat"}
CATCOLS = {"level", "log_name", "source", "event_id", "event_category"}
WORD = re.compile(r"[a-z]{3,}")

def sk(v):
    return "pc_" + hashlib.sha256((SALT + str(v).strip().lower()).encode()).hexdigest()[:12]

def files_of(table):
    folder, _ = TABLES[table]
    out = []
    base = os.path.join(ROOT, folder)
    for w in sorted(os.listdir(base)):
        p = os.path.join(base, w)
        if not os.path.isdir(p) or w >= "2026-W40":
            continue
        for f in sorted(os.listdir(p)):
            if f.endswith(".jsonl.gz"):
                out.append((table, os.path.join(p, f), f[:-9], w))
    return out

def scan_file(args):
    table, path, pull, week = args
    day_col = TABLES[table][1]
    pcname = "computer_name"
    st = dict(table=table, pull=pull, week=week, rows=0, skipped_after_cutoff=0, pcs=set(), pairs=set(), first=None, last=None,
              cols={}, cat={}, pair_cat=collections.Counter(), sums=collections.Counter(), nonzero=collections.Counter(), textlen=0, textn=0,
              vocab={}, samples=[])
    cols = st["cols"]
    cache = {}
    with gzip.open(path, "rt", encoding="utf-8", errors="replace") as fh:
        for i, line in enumerate(fh):
            if LIMIT and i >= LIMIT:
                break
            r = json.loads(line)
            day = str(r.get(day_col) or r.get("load_date") or r.get("day") or "")[:10]
            if day > CUTOFF:
                st["skipped_after_cutoff"] += 1
                continue
            st["rows"] += 1
            name = r.get(pcname) if r.get(pcname) is not None else r.get("host")
            key = cache.get(name)
            if key is None:
                key = cache[name] = sk(name)
            st["pcs"].add(key)
            st["pairs"].add(hash((key, day)))
            if day:
                if st["first"] is None or day < st["first"]: st["first"] = day
                if st["last"] is None or day > st["last"]: st["last"] = day
            if i < 5 and len(st["samples"]) < 5:
                st["samples"].append(r)
            for c, v in r.items():
                d = cols.get(c)
                if d is None:
                    d = cols[c] = dict(n=0, missing=0, sentinel=0, types=collections.Counter(), numeric=0, ex=[], exset=set(), minlen=10**9, maxlen=0)
                d["n"] += 1
                d["types"][type(v).__name__] += 1
                if v is None or (isinstance(v, str) and v.strip() == ""):
                    d["missing"] += 1
                    continue
                if isinstance(v, str):
                    if v.strip().lower() in SENT:
                        d["sentinel"] += 1
                    try:
                        float(v); d["numeric"] += 1
                    except ValueError:
                        pass
                    L = len(v); d["minlen"] = min(d["minlen"], L); d["maxlen"] = max(d["maxlen"], L)
                elif isinstance(v, (int, float)):
                    d["numeric"] += 1
                    if c not in IDCOLS and c != day_col:
                        st["sums"][c] += v
                        if v: st["nonzero"][c] += 1
                if len(d["ex"]) < 8 and c not in TEXTCOLS:
                    s = key if c == pcname else (sk(v) if c in IDCOLS else v)
                    if str(s) not in d["exset"]:
                        d["exset"].add(str(s)); d["ex"].append(s)
                if c in CATCOLS:
                    st["cat"].setdefault(c, collections.Counter())[str(v)] += 1
            if table == "system_events_daily_log" and "message" in r:
                st["pair_cat"][(str(r.get("event_id")), str(r.get("level")))] += 1
                st["pair_cat"][("src", str(r.get("source")))] += 1
                st["pair_cat"][("idsrc:" + str(r.get("event_id")), str(r.get("source")))] += 1
                st["pair_cat"][("idlog:" + str(r.get("event_id")), str(r.get("log_name")))] += 1
            m = r.get("message") if table == "system_events_daily_log" else r.get("event_evidence")
            if isinstance(m, str):
                st["textlen"] += len(m); st["textn"] += 1
                if st["textn"] <= 60000:
                    for w in set(WORD.findall(m.lower())):
                        s = st["vocab"].get(w)
                        if s is None: s = st["vocab"][w] = set()
                        if len(s) < 40: s.add(key)
                    if len(cols.get("_textex", {}).get("ex", [])) < 12 and st["textn"] % 5000 == 1:
                        d = cols.setdefault("_textex", dict(ex=[]))
                        d["ex"].append(m[:300])
    # make picklable
    st["pcs"] = list(st["pcs"]); st["pairs"] = len(st["pairs"])
    st["pair_cat"] = {"|".join(k): v for k, v in st["pair_cat"].items()}
    st["vocab"] = {k: list(v) for k, v in st["vocab"].items()}
    for d in cols.values():
        d.pop("exset", None)
    return st

if __name__ == "__main__":
    table = sys.argv[1]; limit = int(sys.argv[2]) if len(sys.argv) > 2 else 0
    fl = files_of(table)
    fl.sort(key=lambda a: -os.path.getsize(a[1]))
    if limit: fl = fl[:limit]
    print(table, len(fl), "files", flush=True)
    res = []
    with mp.Pool(int(os.environ.get("W", "4"))) as pool:
        for st in pool.imap_unordered(scan_file, fl):
            res.append(st); print(" done", st["pull"], st["week"], st["rows"], flush=True)
    json.dump(res, open(f"scan_{table}{'_sample' if LIMIT else ('_test' if limit else '')}.json", "w"), default=lambda o: list(o) if isinstance(o, set) else dict(o) if isinstance(o, collections.Counter) else str(o))
    print("written", flush=True)
