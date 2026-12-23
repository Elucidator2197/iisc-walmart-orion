"""Step 0 / A2: group the walked files into logical sources.

Read-only. Input: _work/files_walk.csv (from a1). Output: _work/registry.json = list of sources.
A source = a set of files that hold the same kind of table (e.g. all weekly files of one folder).
Grouping is by normalised folder + normalised file stem; week/date/hash tokens are replaced.
Code/doc/log/image files are not sources (they are only counted in _work/non_data_counts.csv).
"""
import csv
import json
import os
import re
from collections import defaultdict

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../../.."))
WORK = os.path.join(ROOT, "docs/eda/step0/_work")

DATA_EXT = {".parquet": "parquet", ".csv": "csv", ".tsv": "csv", ".csv.gz": "csv", ".jsonl.gz": "jsonl",
            ".jsonl": "jsonl", ".json": "json", ".npy": "npy", ".npz": "npy", ".xlsx": "xlsx",
            ".sqlite": "sqlite", ".db": "sqlite", ".pkl": "model", ".pickle": "model", ".joblib": "model",
            ".gz": "gz_other", ".duckdb": "sqlite", ".feather": "other", ".arrow": "other", ".orc": "other"}

TOKENS = [
    (re.compile(r"20\d\d-W\d\d"), "<W>"),
    (re.compile(r"20\d\d-\d\d-\d\d(_\d+)?"), "<D>"),
    (re.compile(r"\d{8}_\d{6}(_[0-9a-f]{6})?"), "<TS>"),
    (re.compile(r"(?<![0-9a-f])[0-9a-f]{8,}(?![0-9a-f])"), "<H>"),
]


def norm(s):
    for rx, rep in TOKENS:
        s = rx.sub(rep, s)
    return s


def slug(s):
    s = norm(s)
    s = s.replace("<W>", "W").replace("<D>", "D").replace("<TS>", "TS").replace("<H>", "H")
    s = re.sub(r"[^A-Za-z0-9._-]+", "_", s.replace("/", "__"))
    return s.strip("_")


PRIMARY = ("raw_orion", "raw_snow", "raw_phase1", "raw_other", "store_tickets", "store_fleet", "incoming",
           "features", "cases", "build", "data_other")


def signature(rel, fmt):
    """Column-name signature of one file (header/metadata only). None when it cannot be read."""
    import gzip
    ap = os.path.join(ROOT, rel)
    try:
        if fmt == "parquet":
            import pyarrow.parquet as pq
            return "|".join(pq.ParquetFile(ap).schema_arrow.names)
        if fmt == "csv":
            op = gzip.open if rel.endswith(".gz") else open
            with op(ap, "rt", errors="replace") as f:
                return f.readline().strip()
        if fmt == "jsonl":
            op = gzip.open if rel.endswith(".gz") else open
            with op(ap, "rt", errors="replace") as f:
                line = f.readline()
            return "|".join(sorted(json.loads(line).keys())) if line.strip() else "<empty>"
        if fmt == "xlsx":
            return "xlsx"
    except Exception as e:  # noqa: BLE001
        return "<unreadable:" + type(e).__name__ + ">"
    return fmt


DATA_ZONES = {"raw_orion", "raw_snow", "raw_phase1", "store_tickets", "store_fleet", "incoming"}
ARCHIVE_DATA_PREFIX = ("_archive/data_old/daily/", "_archive/data_old/fleet/", "_archive/data_old/tickets/",
                       "_archive/demo/data/")
ARCHIVE_DATA_FILES = {"telemetry.parquet", "telemetry_extra.parquet", "devices.parquet", "device_versions.parquet",
                      "incidents.parquet", "ticket_meta.parquet", "profile_history.parquet", "log_events.parquet"}


def role_of_source(zone, files):
    """'data' = a source of company data (Orion pulls, tickets, registries, incoming pulls, archived copies of those).
    'derived' = anything produced by analysis or the pipeline (features, frames, results, reports, logs, models)."""
    f0 = files[0]
    if zone in DATA_ZONES:
        return "data"
    if zone == "archive":
        if f0.startswith(ARCHIVE_DATA_PREFIX):
            return "data"
        if f0.startswith("_archive/artifacts/") and os.path.basename(f0) in ARCHIVE_DATA_FILES and f0.count("/") == 2:
            return "data"
    return "derived"


def zone_of(p):
    top = p.split("/")[0]
    if p.startswith("data/raw/orion"):
        return "raw_orion"
    if p.startswith("data/raw/snow"):
        return "raw_snow"
    if p.startswith("data/raw/phase1"):
        return "raw_phase1"
    if p.startswith("data/raw"):
        return "raw_other"
    if p.startswith("data/store/tickets"):
        return "store_tickets"
    if p.startswith("data/store/fleet"):
        return "store_fleet"
    if p.startswith("data/incoming"):
        return "incoming"
    if p.startswith("data/features"):
        return "features"
    if p.startswith("data/cases"):
        return "cases"
    if p.startswith("data/_build"):
        return "build"
    if top == "data":
        return "data_other"
    if top == "_archive":
        return "archive"
    if top == "_snapshots":
        return "snapshots"
    return top  # results, docs, reports, tests, ...


def is_archive(p):
    return p.startswith("_archive/") or p.startswith("_snapshots/") or bool(
        re.search(r"(^|/)(old|[a-z0-9_.]*_old|pre_[A-Za-z0-9_]+|[a-z_]*before[a-z_0-9]*|superseded|test_debris|debris)(/|$)", p))


def group_key(p, ext):
    d, fn = os.path.split(p)
    # raw/orion/<table>/<week>/<pull>.jsonl.gz and the odd <table>/<week>_W37 folders: one source per table
    m = re.match(r"(data/raw/orion/[^/]+)/(20\d\d-W\d\d[^/]*)/", p)
    if m and ext == ".jsonl.gz":
        return (m.group(1), "*")
    m = re.match(r"(data/raw/snow/incidents)/", p)
    if m:
        return (m.group(1), "*")
    m = re.match(r"(data/store/fleet/extra/[^/]+)/", p)
    if m:
        return (m.group(1), "*")
    m = re.match(r"(data/incoming/retired_pcs/readings)/", p)
    if m:
        return (m.group(1), "*")
    stem = fn[: -len(ext)] if fn.endswith(ext) else fn
    # small json outside the primary data zones is config/run output: one source per folder
    if ext == ".json" and not re.match(r"data/(raw/phase1|incoming|raw/orion/_pulls)", p):
        return (norm(d), "*")
    return (norm(d), norm(stem))


def main():
    rows = list(csv.DictReader(open(os.path.join(WORK, "files_walk.csv"))))
    non_data = defaultdict(lambda: [0, 0])
    groups = defaultdict(list)
    for r in rows:
        p, ext = r["path"], r["ext"]
        size = int(r["size_bytes"] or 0)
        if ext not in DATA_EXT:
            non_data[ext][0] += 1
            non_data[ext][1] += size
            continue
        # tiny json under tests/_snapshots/.. are kept; they are cheap to describe
        groups[(group_key(p, ext), ext)].append(r)

    # collapse folders with a lot of distinct stems (hash-named result files) into one source per folder+ext
    by_dir = defaultdict(set)
    for ((d, s), ext), fl in groups.items():
        by_dir[(d, ext)].add(s)
    merged = defaultdict(list)
    for ((d, s), ext), fl in groups.items():
        if len(by_dir[(d, ext)]) > 25:
            merged[((d, "*"), ext)].extend(fl)
        else:
            merged[((d, s), ext)].extend(fl)

    # non-primary zones: split a folder+format group by column signature so each source has one schema
    split = defaultdict(list)
    for key, fl in merged.items():
        (d, st), ext = key
        z = zone_of(fl[0]["path"])
        fmt = DATA_EXT[ext]
        if z in PRIMARY or fmt not in ("parquet", "csv", "jsonl"):
            split[(key, "")].extend(fl)
            continue
        by_sig = defaultdict(list)
        for x in fl:
            by_sig[signature(x["path"], fmt)].append(x)
        # same folder, different stems that share a signature are one table
        for sig, xs in by_sig.items():
            split[(key, sig if len(by_sig) > 1 else "")].extend(xs)
    # merge across stems inside non-primary folders when the signature is identical
    final = defaultdict(list)
    sigid = {}
    for (key, sig), fl in split.items():
        (d, st), ext = key
        z = zone_of(fl[0]["path"])
        if z in PRIMARY or DATA_EXT[ext] not in ("parquet", "csv", "jsonl"):
            final[(key, "")].extend(fl)
        else:
            if sig == "":
                sig = signature(fl[0]["path"], DATA_EXT[ext])
            final[((d, "*"), ext), sig].extend(fl)
    merged = final
    reg = []
    used = set()
    sig_counter = defaultdict(int)
    for (((d, s), ext), sig), fl in sorted(merged.items(), key=lambda kv: (kv[0][0][0], kv[0][0][1], kv[0][1])):
        files = sorted(x["path"] for x in fl)
        sid = slug(d + ("" if s == "*" else "/" + s)) + "." + ext.strip(".").replace(".", "_")
        if sig:
            sig_counter[sid] += 1
            if sig_counter[sid] > 1:
                sid = f"{sid}_v{sig_counter[sid]}"
        base = sid
        k = 2
        while sid in used:
            sid = f"{base}_{k}"
            k += 1
        used.add(sid)
        z = zone_of(files[0])
        reg.append({
            "id": sid, "zone": z, "role": role_of_source(z, files), "archive": any(is_archive(f) for f in files[:1]),
            "fmt": DATA_EXT[ext], "ext": ext, "group_dir": d, "stem": s,
            "n_files": len(files), "bytes": sum(int(x["size_bytes"]) for x in fl),
            "mtime_min": min(int(x["mtime_epoch"]) for x in fl), "mtime_max": max(int(x["mtime_epoch"]) for x in fl),
            "files": files,
        })
    json.dump(reg, open(os.path.join(WORK, "registry.json"), "w"), indent=0)
    with open(os.path.join(WORK, "non_data_counts.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["ext", "n_files", "bytes"])
        for e, (n, b) in sorted(non_data.items(), key=lambda kv: -kv[1][0]):
            w.writerow([e, n, b])
    print("sources:", len(reg))
    from collections import Counter
    print(Counter((x["zone"], x["fmt"]) for x in reg).most_common(60))


if __name__ == "__main__":
    main()
