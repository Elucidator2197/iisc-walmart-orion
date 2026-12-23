#!/usr/bin/env python3
"""Move the raw pulls into the data store (data/raw/<source>/<table>/<week>/), checksum-verified. Contents never change.

Every file: sha256 before, rename on the same drive (no copy, no extra space), sha256 after; the run stops at the first
mismatch. Each move is logged to data/raw/_move_log.csv (old path, new path, bytes, sha256 before / after), which is
also what --undo uses to put files back in the old data/monthly_pull layout (set DATA_LAYOUT: legacy afterwards).

  python3 scripts/move_raw_to_store.py --plan        # print the moves only
  python3 scripts/move_raw_to_store.py               # move data/monthly_pull, data/bq and the first-phase files
  python3 scripts/move_raw_to_store.py --incoming    # file new pulls from data/incoming/ (old layout) into data/raw/
  python3 scripts/move_raw_to_store.py --incoming --pull-day 2026-10-23   # the fleet download (manifest, PC lists)
  python3 scripts/move_raw_to_store.py --undo        # print the folders it would touch; refuses on the real data/raw/
  python3 scripts/move_raw_to_store.py --undo --confirm   # move everything in the log back (compressed files keep .gz)
"""

import argparse
import csv
import hashlib
import os
import re
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from orion_ew.common import config as C  # noqa: E402
from orion_ew.data.store import SEP_CONTROLS_WEEK  # noqa: E402

LOG = C.RAW / "_move_log.csv"
FIELDS = ["old_path", "new_path", "bytes", "sha256_before", "sha256_after"]
WEEK = r"orion_week_(\d{4}-W\d{2})"
PULL_DIRS = {"option_a": "option_a", "option_a_topup": "option_a_topup", "fresh_controls": "fresh_controls",
             # 22 Oct pulls (scripts/pull/orion_pull.py, backfill_extra.py): same weekly layout
             "oct_extend": "oct_extend", "new_pcs": "new_pcs", "text_pcs": "text_pcs", "backfill_extra": "backfill_extra",
             # 23 Oct uniform fleet download (Prompt 10a / 11a): same weekly layout
             "fleet_uniform": "fleet_uniform", "fleet_agg": "fleet_agg",
             # 24 Oct history download (Prompt 11b): same weekly layout
             "fleet_history": "fleet_history", "fleet_users": "fleet_users",
             # 24 Oct longer look-back (Prompt 11d item 0e): 1 Feb - 30 Apr
             "fleet_history_2": "fleet_history_2",
             # Prompt D (24 Oct): flat layout (table_YYYY-Www.jsonl.gz, no orion_week_ subdirectory)
             "retired_mac_other": "retired_mac_other", "older_readings": "older_readings",
             "newest_readings": "newest_readings", "newest_users": "newest_users",
             # Prompt D3 (24 Oct): same weekly layout (orion_week_<wk>/<out_table>.jsonl.gz); phase B pulls listed too
             "d3_predictions": "d3_predictions", "d3_remediation": "d3_remediation", "d3_targets": "d3_targets",
             "d3_gpu_disk": "d3_gpu_disk", "d3_intune_profile": "d3_intune_profile", "d3_users_all": "d3_users_all",
             "d3_netadapter": "d3_netadapter", "d3_perf_extra": "d3_perf_extra", "d3_device_extra": "d3_device_extra",
             "d3_app_perf": "d3_app_perf", "d3_perf_category": "d3_perf_category", "d3_app_perf_by_app": "d3_app_perf_by_app",
             "d3_events": "d3_events", "d3_drivers": "d3_drivers", "d3_system_events": "d3_system_events",
             "d3_installed_vendor": "d3_installed_vendor"}
# Prompt D flat-layout pulls: pull_name -> target table directory under raw/orion/
FLAT_TABLE = {"retired_mac_other": "core_readings_daily",
              "older_readings": "core_readings_daily",
              "newest_readings": "core_readings_daily",
              "newest_users": "device_user_weekly"}
SNOW_DIRS = {"snow_gap_days": "snow_gap_days",
             "snow_history": "snow_history",                   # + snow_refresh_<date>: refreshed weeks
             "snow_history_2": "snow_history_2",               # Prompt D3: 1 Feb - 31 May, weekly files
             "snow_repull_D3": "snow_repull_D3",               # Prompt D3: whole-day re-pull of 23 Oct
             "D4_tickets": "D4_tickets"}                       # Prompt D4 (25 Oct 03:30): tickets of 24 Oct (pull day, partial)
PULL_DAY = "2026-10-22"                                         # date of the 22 Oct pulls (pull-level files)


def sha256(p, chunk=1 << 22):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(chunk), b""):
            h.update(b)
    return h.hexdigest()


def target(rel):
    """data-relative old path (posix) of a pull file -> data-relative new path; None if it is not a known raw file."""
    parts = rel.split("/")
    if parts[0] in ("monthly_pull", "incoming"):
        parts = parts[1:]
        if len(parts) == 1:
            name = parts[0]
            m = re.fullmatch(r"snow_incidents_week_(\d{4}-W\d{2})(\.jsonl(?:\.gz)?)", name)
            if m:
                return f"raw/snow/incidents/{m.group(1)}/snow_week_pull{m.group(2)}"
            if re.fullmatch(r"snow_pull_state.*\.json", name):
                return f"raw/snow/_pulls/{name}"
            if name == "PULL_MANIFEST.csv":
                return f"raw/orion/_pulls/{PULL_DAY}/PULL_MANIFEST.csv"
            return None
        top, rest = parts[0], parts[1:]
        if top == "pc_lists":                                   # PC lists the 22 Oct pulls used
            return f"raw/orion/_pulls/{PULL_DAY}/pc_lists/" + "/".join(rest)
        if top in SNOW_DIRS and len(rest) == 1:                 # gap days or history: one file per gap/week
            m = re.fullmatch(r"snow_incidents_(\d{4}-\d{2}-\d{2})(?:_to_\d{4}-\d{2}-\d{2})?(\.jsonl(?:\.gz)?)", rest[0])
            if m:
                import datetime as _dt
                y, w, _ = _dt.date.fromisoformat(m.group(1)).isocalendar()
                return f"raw/snow/incidents/{y}-W{w:02d}/{'snow_gap_days' if top == 'snow_gap_days' else top}_{m.group(1)}{m.group(2)}"
            # snow_history: weekly files (snow_incidents_week_<YYYY-Www>.jsonl.gz)
            m = re.fullmatch(r"snow_incidents_week_(\d{4}-W\d{2})(\.jsonl(?:\.gz)?)", rest[0])
            if m:
                return f"raw/snow/incidents/{m.group(1)}/{top}{m.group(2)}"
            return None
        if top.startswith("snow_refresh_") and len(rest) == 1:  # refreshed weeks: fresh copy of the week's tickets
            m = re.fullmatch(r"snow_incidents_week_(\d{4}-W\d{2})(\.jsonl(?:\.gz)?)", rest[0])
            return f"raw/snow/incidents/{m.group(1)}/{top}{m.group(2)}" if m else None
        if top in PULL_DIRS:
            if len(rest) == 1:
                # Prompt D flat layout: table_prefix_YYYY-Www.jsonl.gz (no orion_week_ subdirectory)
                if top in FLAT_TABLE:
                    fm = re.fullmatch(r"(.+?)_(\d{4}-W\d{2})(\.jsonl(?:\.gz)?|\.done)", rest[0])
                    if fm:
                        return f"raw/orion/{FLAT_TABLE[top]}/{fm.group(2)}/{top}{fm.group(3)}"
                    return None
                return f"raw/orion/_pulls/{top}/{rest[0]}"       # pull-level files
            m = re.fullmatch(WEEK, rest[0])
            t = re.fullmatch(r"(\w+?)(\.jsonl(?:\.gz)?|\.done)", rest[1])
            if m and t and len(rest) == 2:
                return f"raw/orion/{t.group(1)}/{m.group(1)}/{top}{t.group(2)}"
            return None
        if top == "controls" and len(rest) == 1:
            t = re.fullmatch(r"(\w+?)(\.jsonl(?:\.gz)?|\.done)", rest[0])
            return f"raw/orion/{t.group(1)}/{SEP_CONTROLS_WEEK}/sep_controls{t.group(2)}" if t else None
        m = re.fullmatch(WEEK, top)
        if m and len(rest) == 1:
            t = re.fullmatch(r"(\w+?)(\.jsonl(?:\.gz)?|\.done)", rest[0])
            return f"raw/orion/{t.group(1)}/{m.group(1)}/sep_incident_pull{t.group(2)}" if t else None
        return None
    if parts == ["bq", "control_hosts.json"]:
        return "raw/orion/_pulls/sep_controls/control_hosts.json"
    if len(parts) == 1 and parts[0] not in ("MANIFEST.csv",):   # first-phase files at the data root
        return f"raw/phase1/{parts[0]}"
    return None


def plan(source_dirs):
    moves, unknown = [], []
    for d in source_dirs:
        base = C.DATA / d if d else C.DATA
        if not base.exists():
            continue
        it = base.rglob("*") if d else (p for p in base.iterdir() if p.is_file())
        for p in sorted(it):
            if not p.is_file() or p.name == ".DS_Store":
                continue
            rel = p.relative_to(C.DATA).as_posix()
            new = target(rel)
            (moves if new else unknown).append((rel, new))
    return moves, unknown


def run(moves, log=print):
    C.RAW.mkdir(parents=True, exist_ok=True)
    new_log = not LOG.exists()
    for _, new in moves:
        if (C.DATA / new).exists():
            sys.exit(f"target exists, nothing moved: {new}")
    log(f"hashing {len(moves)} files before the move ...")
    with ThreadPoolExecutor(max_workers=8) as ex:
        before = list(ex.map(lambda m: sha256(C.DATA / m[0]), moves))
    with open(LOG, "a", newline="") as f:
        w = csv.DictWriter(f, FIELDS)
        if new_log:
            w.writeheader()
        for (old, new), h in zip(moves, before):
            src, dst = C.DATA / old, C.DATA / new
            dst.parent.mkdir(parents=True, exist_ok=True)
            size = src.stat().st_size
            os.rename(src, dst)                       # same drive: a rename, contents untouched
            w.writerow({"old_path": f"data/{old}", "new_path": f"data/{new}", "bytes": size, "sha256_before": h,
                        "sha256_after": ""})
    log("hashing after the move ...")
    with ThreadPoolExecutor(max_workers=8) as ex:
        after = list(ex.map(lambda m: sha256(C.DATA / m[1]), moves))
    rows = list(csv.DictReader(open(LOG)))
    idx = {r["new_path"]: r for r in rows}
    bad = 0
    for (old, new), h0, h1 in zip(moves, before, after):
        idx[f"data/{new}"]["sha256_after"] = h1
        bad += h0 != h1
    with open(LOG, "w", newline="") as f:
        w = csv.DictWriter(f, FIELDS)
        w.writeheader()
        w.writerows(rows)
    log(f"moved {len(moves)} files; sha256 mismatches after the move: {bad}")
    if bad:
        sys.exit("CHECKSUM MISMATCH - see data/raw/_move_log.csv")


def undo(confirm=False, log=print):
    """Move every logged file back. Prints the folders it will touch first; refuses on the real data/raw/ (the one
    under this project) unless confirm=True (--confirm). A test copy ($ORION_HOME elsewhere) needs no --confirm."""
    base = C.DATA.parent                         # the data home ($ORION_HOME or the project root): log paths start with data/
    rows = list(csv.DictReader(open(LOG)))
    log(f"--undo will move files out of: {C.RAW.resolve()}")
    log(f"                 back into: {base.resolve()} / " + ", ".join(sorted({"/".join(Path(r['old_path']).parts[:2])
                                                                             for r in rows})))
    log(f"                 move log:  {LOG.resolve()} ({len(rows)} entries)")
    real = (ROOT / "data" / "raw").resolve()
    if C.RAW.resolve() == real and not confirm:
        sys.exit(f"REFUSED: {real} is the real raw store. Re-run with --undo --confirm if you really mean it.")
    n = 0
    for r in rows:
        new, old = base / r["new_path"], base / r["old_path"]
        if not new.exists() and Path(str(new) + ".gz").exists() and not str(new).endswith(".gz"):
            new, old = Path(str(new) + ".gz"), Path(str(old) + ".gz")      # compressed after the move
        if new.exists():
            old.parent.mkdir(parents=True, exist_ok=True)
            os.rename(new, old)
            n += 1
    log(f"moved back {n} files; set DATA_LAYOUT: legacy in configs/paths.yaml")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--plan", action="store_true")
    ap.add_argument("--incoming", action="store_true")
    ap.add_argument("--undo", action="store_true")
    ap.add_argument("--confirm", action="store_true", help="required for --undo on the real data/raw/")
    ap.add_argument("--pull-day", default=PULL_DAY, help="date folder for pull-level files (manifest, PC lists) of "
                                                         "this filing, under data/raw/orion/_pulls/")
    a = ap.parse_args()
    globals()["PULL_DAY"] = a.pull_day
    if a.undo:
        return undo(confirm=a.confirm)
    moves, unknown = plan(["incoming"] if a.incoming else ["monthly_pull", "bq", ""])
    print(f"{len(moves)} files to move, {sum((C.DATA / m[0]).stat().st_size for m in moves) / 1e9:.2f} GB; "
          f"unrecognised: {len(unknown)}")
    for rel, _ in unknown:
        print("  UNRECOGNISED (left in place):", rel)
    if a.plan:
        for old, new in moves[:12]:
            print(f"  data/{old} -> data/{new}")
        return
    run(moves)
    for d in ("monthly_pull", "bq", "incoming"):      # remove now-empty old folders
        p = C.DATA / d
        if p.exists():
            for sub in sorted((x for x in p.rglob("*") if x.is_dir()), key=lambda x: -len(x.parts)):
                if not any(sub.iterdir()):
                    sub.rmdir()
            if not any(p.iterdir()):
                p.rmdir()


if __name__ == "__main__":
    main()
