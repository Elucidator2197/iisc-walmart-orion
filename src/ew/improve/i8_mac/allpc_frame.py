"""ONE input builder for all PCs (allpc_v1). The inputs are those of the Windows frame (frame_v3b: 924 kept inputs of CORE, EVENTS, NEW, PRESENCE, PROFILE, HISTORY), computed for any PC by the same code from the same tables;
an input a PC type does not produce is MISSING (a Mac has no Windows system events, hygiene, DHCP, GPU, driver errors or driver presence rows; they come out empty, not imputed). PC type is one more input
(`pf_platform__mac`, `pf_platform__vm`; both 0 for a Windows PC). Two groups exist only where they exist: the Apple model identifier one-hots and the Mac-only readings (performance categories, memory pressure; the 104 that
passed the Mac rules in mac_v1), missing on every other PC. The PROFILE one-hots (model, maker, chassis, role, OS) use the vocabulary of the Windows frame; a value outside it falls in 'other'.

Rows: Windows = the frame_v3b rows; Macs = the mac_v1 rows (registry Macs, active and retired); virtual machines = registry 'virtual machine' (active) and '(retired)' under the same row rules (7 or more days of readings in
the 43-day window ending the day before the Saturday, W22-W36, the same label, the same healthy sampling and weights).
Output: results/allpc_v1/unified/<platform>_<block>.parquet (the columns UCOLS, float32; Windows is read from the frame itself).
"""

from __future__ import annotations

import json
import time
from typing import Dict, List

import numpy as np
import pandas as pd

from ew.core import paths
from ew.direct import data as DT
from ew.frame_v3b import build as BU
from ew.frame_v3b import features as FE
from ew.frame_v3b import rows as RW
from ew.frame_v3b import settings as ST
from ew.frame_v3b import static as SC
from ew.improve.i8_mac import allpc_settings as A
from ew.improve.i8_mac import frame as FR
from ew.improve.i8_mac import rows as MR

A4 = ["CORE", "EVENTS", "NEW", "PRESENCE", "PROFILE", "HISTORY"]
PLATFORMS = ["windows", "mac", "vm"]


def vm_set() -> set:
    r = MR.registry()
    return set(r.loc[r["exclusion"].isin(["virtual machine", "virtual machine (retired)"]), "pc_key"])


def rows_dir(platform: str):
    return MR.frame_dir() if platform == "mac" else A.sub("frame_" + platform)


def build_vm_rows(log=A.log) -> Dict[str, int]:
    d = rows_dir("vm")
    if (d / "rows_validation.parquet").exists():
        return json.loads((d / "rows_summary.json").read_text())
    t0 = time.time()
    el, stats = MR.eligible(vm_set(), log)
    rows = RW.sample_rows(el, log=lambda m: None)
    el.to_parquet(d / "eligible_all.parquet", index=False, compression="zstd")
    stats.to_csv(d / "saturday_counts.csv", index=False)
    for b in ("train", "validation"):
        rows[rows["block"] == b].reset_index(drop=True).to_parquet(d / f"rows_{b}.parquet", index=False, compression="zstd")
    res = {"train_rows": int((rows["block"] == "train").sum()), "validation_rows": int((rows["block"] == "validation").sum()), "train_cases": int(rows[rows["block"] == "train"]["label"].sum()),
           "validation_cases": int(rows[rows["block"] == "validation"]["label"].sum()), "eligible_pc_saturdays": int(len(el)), "seconds": time.time() - t0}
    (d / "rows_summary.json").write_text(json.dumps(res, indent=1))
    log(f"VM rows: train {res['train_rows']:,} ({res['train_cases']} cases), validation {res['validation_rows']:,} ({res['validation_cases']} cases)")
    return res


def load_rows(platform: str) -> pd.DataFrame:
    d = rows_dir(platform)
    return pd.concat([pd.read_parquet(d / "rows_train.parquet"), pd.read_parquet(d / "rows_validation.parquet")], ignore_index=True)


def ucols() -> Dict[str, List[str]]:
    wcols = DT.kept_columns(1, A4)
    rec = FR.record()
    mac_only = [c for g in ("PROFILE", "MACX") for c in rec["kept"][g] if c not in set(wcols)]
    return {"windows": wcols, "flags": ["pf_platform__mac", "pf_platform__vm"], "mac_only": mac_only, "all": wcols + ["pf_platform__mac", "pf_platform__vm"] + mac_only}


def style_profile(rows: pd.DataFrame, wcols: List[str]) -> pd.DataFrame:
    """The PROFILE one-hots of the Windows frame for any PC (same vocabulary; a value outside it falls in 'other')."""
    reg = pd.read_parquet(paths.get_fleet_store() / "pcs.parquet", columns=["pc_key", "model", "manufacturer", "chassis_type", "operating_system", "device_role_type"]).drop_duplicates("pc_key").set_index("pc_key")
    r = reg.reindex(rows["pc_key"].to_numpy())
    out = {}
    for key, col, other in (("model", "model", "other_model"), ("mfr", "manufacturer", "other"), ("chassis", "chassis_type", "other"), ("role", "device_role_type", "other")):
        names = [c[len(f"pf_{key}__"):] for c in wcols if c.startswith(f"pf_{key}__")]
        s = r[col].astype(str).reset_index(drop=True)
        v = s.where(s.isin(names), other)
        for n in names:
            out[f"pf_{key}__{n}"] = (v == n).to_numpy(np.float32)
    o = r["operating_system"].map(SC._os_class).reset_index(drop=True)
    for c in [c for c in wcols if c.startswith("pf_os__")]:
        out[c] = (o == c[len("pf_os__"):]).to_numpy(np.float32)
    return pd.DataFrame(out)


def build_platform(platform: str, log=A.log) -> None:
    """All inputs of the rows of a platform, in the unified layout (train and validation files)."""
    d = A.sub("unified")
    if (d / f"{platform}_validation.parquet").exists():
        return
    t0 = time.time()
    A.check_disk(f"unified {platform}")
    U = ucols()
    rows = load_rows(platform)
    log(f"unified inputs of {platform}: {len(rows):,} rows (about 2 min, 0.1 GB of disk); free disk {A.free_gb():.1f} GB")
    con = BU.connect()
    cols = BU.source_columns()
    caps = BU.top_process_caps(con)["caps"]
    b = FE.Builder(con, cols, caps, ST.frame_dir(), MR.GAP)
    out = b.build(rows, ("CORE", "EVENTS", "NEW"), variants=("raw",), log=lambda m: None)["raw"]
    P = ST.load_population()
    L = SC.long_tickets(P, SC.open_forever(P))
    chg = SC.change_counts(rows, MR.GAP, con)
    pres = SC.presence(rows, MR.GAP, con)
    hist = SC.history(rows, L)
    dev = SC.device_extra_profile(con, rows.reset_index(drop=True), MR.GAP)
    bat = SC.has_battery_reading(con, rows.reset_index(drop=True), MR.GAP)
    prof = pd.concat([style_profile(rows, U["windows"]), dev.reset_index(drop=True), bat.reset_index(drop=True)], axis=1)
    data = pd.concat([out["CORE"], out["EVENTS"], out["NEW"], chg, pres, prof, hist], axis=1)
    X = pd.DataFrame({c: (data[c].to_numpy(np.float32) if c in data.columns else np.full(len(rows), np.nan, np.float32)) for c in U["windows"]})
    X["pf_platform__mac"] = np.float32(1.0 if platform == "mac" else 0.0)
    X["pf_platform__vm"] = np.float32(1.0 if platform == "vm" else 0.0)
    mac_only = {}
    if platform == "mac":
        for blk in ("train", "validation"):
            pass
        cand = {}
        for blk in ("train", "validation"):
            for g in ("PROFILE", "MACX"):
                x = pd.read_parquet(FR.fdir() / f"candidates_{blk}_raw_{g}.parquet").drop(columns=["row"])
                for c in x.columns:
                    cand.setdefault(c, []).append(x[c].to_numpy(np.float32))
        mac_only = {c: np.concatenate(cand[c]) for c in U["mac_only"]}
    for c in U["mac_only"]:
        X[c] = mac_only[c] if c in mac_only else np.float32(np.nan)
    X = X[U["all"]].astype(np.float32)
    for blk in ("train", "validation"):
        m = (rows["block"] == blk).to_numpy()
        x = X[m].reset_index(drop=True)
        x.to_parquet(d / f"{platform}_{blk}.parquet", index=False, compression="zstd")
    log(f"unified inputs of {platform} built in {time.time() - t0:.0f} s")


def load_unified(platform: str, block: str) -> pd.DataFrame:
    """Rows (keys, labels, weight) and the unified inputs of a platform block."""
    U = ucols()
    if platform == "windows":
        x = DT.load_block(1, block, A4)
        keys = [c for c in x.columns if c not in set(U["windows"])]
        out = x[keys + U["windows"]].copy()
        out["pf_platform__mac"] = np.float32(0.0)
        out["pf_platform__vm"] = np.float32(0.0)
        for c in U["mac_only"]:
            out[c] = np.float32(np.nan)
        return out.reset_index(drop=True)
    rows = pd.read_parquet(rows_dir(platform) / f"rows_{block}.parquet")
    x = pd.read_parquet(A.sub("unified") / f"{platform}_{block}.parquet")
    return pd.concat([rows.reset_index(drop=True), x], axis=1)


def run(log=A.log):
    build_vm_rows(log)
    for p in ("mac", "vm"):
        build_platform(p, log)
