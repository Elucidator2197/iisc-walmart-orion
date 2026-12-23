"""allpc_compare_v1 shared paths and helpers (read-only on the data; named folders only; free-disk guard 22 GB; no reading after Fri 18 Sep 2026)."""
import shutil
import time
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
DATA_ROOT = ROOT / "data"
TICKETS = DATA_ROOT / "store" / "tickets_refresh_vpn1"
REG = DATA_ROOT / "store" / "fleet" / "pcs.parquet"
RES = ROOT / "results" / "allpc_compare_v1"
DATA = RES / "data"
TMP = RES / "tmp"
OUT = ROOT / "reports" / "allpc_compare_v1"
FLOOR_GB = 5.0            # owner, 2 Nov: floor 5 GB (was 22 GB, then 10 GB)
WORK = ["Windows", "Mac", "VM"]
LAST_READING_DAY = pd.Timestamp("2026-09-18")
for p in (RES, DATA, TMP, OUT):
    p.mkdir(parents=True, exist_ok=True)


def free_gb() -> float:
    return shutil.disk_usage(str(DATA_ROOT)).free / 1e9


def guard(where: str = "") -> float:
    g = free_gb()
    if g < FLOOR_GB:
        print(f"STOP: free disk {g:.2f} GB is under {FLOOR_GB} GB at {where}", flush=True)
        raise SystemExit(3)
    return g


def clean_tmp() -> None:
    """Empty the temp folder of this contest (duckdb spill, scratch); called after every saved setting."""
    for q in TMP.iterdir():
        shutil.rmtree(q, ignore_errors=True) if q.is_dir() else q.unlink(missing_ok=True)


def log(msg: str) -> None:
    line = time.strftime("%Y-%m-%d %H:%M:%S ") + msg
    print(line, flush=True)
    with open(RES / "run.log", "a") as f:
        f.write(line + "\n")


def write_csv(df: pd.DataFrame, name: str) -> Path:
    bad = {"pc", "pc_key", "number", "host", "serial", "short_description", "tk"} & set(map(str, df.columns))
    if bad:
        raise ValueError(f"identifier columns refused in {name}: {sorted(bad)}")
    p = OUT / name
    df.to_csv(p, index=False)
    return p
