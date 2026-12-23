"""Frame R1: one row = one PC on one reference day (PLAN 2.5), and every variant of it.

A row's label is 1 when the PC gets a device-health ticket (v5 labels) in the next `horizon_days` days. Windows
end `gap_days` before the reference day and are cut from the Orion readings only after the rows exist.
Design r1: Saturday reference days for W05-W34 and ticket days (the v6 design: one example per PC, half the clean
PCs held out) for W35-W39. Design all_saturday: Saturday reference days for W05-W39. Every case brings
`healthy_per_case` healthy PCs picked by a salted hash of the PC key (never by outcome); their weight is 1/rate.
Rows with fewer than `min_days` days of readings in the feature window are dropped (counted).

Ported from _archive/scripts/p11g_frame.py (sat_rows, v6_rows, build, known_flag) and
_archive/old_src/orion_ew/features/v5_dataset.py (assign, sample_healthy). All settings: configs/frame.yaml.
The default settings must give exactly the frame the old code built on 25 Oct (485,056 rows, 9,636 cases).
Tickets of W40 and later are never read here (cutoff), and no reading after the cutoff day is ever loaded.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import asdict, dataclass, field, fields
from datetime import date, timedelta
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import pandas as pd

from ew.cases import features as F
from ew.cases import folds as FO
from ew.core import config, paths
from ew.core.hashing import canonical_json, sha256_bytes, sha256_file, sha256_str
from ew.core.privacy import key as salted_key

_FRAME = config.load_section("frame")
_R1 = _FRAME["r1"]
_WEEKDAYS = {"monday": 1, "tuesday": 2, "wednesday": 3, "thursday": 4, "friday": 5, "saturday": 6, "sunday": 7}


@dataclass(frozen=True)
class FrameSettings:
    """The settings of a frame variant; defaults come from configs/frame.yaml (r1)."""
    window_days: int = int(_R1["window_days"])
    min_days: int = int(_R1["min_days"])
    gap_days: int = int(_R1["gap_days"])
    horizon_days: int = int(_R1["horizon_days"])
    reference_weekday: str = str(_R1["reference_weekday"])
    healthy_per_case: int = int(_R1["healthy_per_case"])
    design: str = str(_R1["design"])
    # dev scale: weeks before `thin_before_week` use `thin_per_case` healthy PCs per case; later weeks keep healthy_per_case
    thin_per_case: Optional[int] = None
    thin_before_week: Optional[str] = None

    def as_dict(self) -> Dict[str, Any]:
        return asdict(self)

    def with_(self, **kw) -> "FrameSettings":
        return FrameSettings(**{**self.as_dict(), **kw})

    @property
    def weekday_number(self) -> int:
        return _WEEKDAYS[self.reference_weekday.lower()]

    @property
    def feature_span(self) -> int:
        """Feature window = days [end - span, end]; the window ends gap_days before the reference day."""
        return self.window_days - self.gap_days

    def per_case_for(self, week: str) -> int:
        if self.thin_per_case is not None and self.thin_before_week and week < self.thin_before_week:
            return int(self.thin_per_case)
        return int(self.healthy_per_case)


def settings_from_variant(variant: Optional[Dict[str, Any]] = None) -> FrameSettings:
    """Variant dict (window_days, min_days, gap_days, horizon_days, reference_weekday, healthy_per_case, design)."""
    variant = dict(variant or {})
    ok = {f.name for f in fields(FrameSettings)}
    bad = sorted(set(variant) - ok)
    if bad:
        raise ValueError(f"unknown frame variant key(s): {', '.join(bad)}")
    return FrameSettings(**variant)


def salted_u(key: str, salt: str) -> float:
    """Deterministic uniform [0, 1) from a PC key and a purpose text (the 'salted hash' of the plan)."""
    return int(hashlib.sha256(f"{key}|{salt}".encode()).hexdigest()[:15], 16) / 16 ** 15


def iso_week_label(ts) -> np.ndarray:
    iso = pd.to_datetime(pd.Series(ts)).dt.isocalendar()
    return (iso["year"].astype(str) + "-W" + iso["week"].astype(str).str.zfill(2)).to_numpy()


def week_number(week: str) -> int:
    return int(week[-2:])


def ref_day(week_no: int, weekday: int, year: int = 2026) -> date:
    return date.fromisocalendar(year, week_no, weekday)


def tickets_cutoff() -> pd.Timestamp:
    return pd.Timestamp(_R1["tickets_cutoff"])


# ---------------------------------------------------------------------------------------------- inputs from stores
def registry() -> pd.DataFrame:
    return pd.read_parquet(paths.get_fleet_store() / "pcs.parquet")


def population(reg: pd.DataFrame, base: str) -> set:
    b = reg["in_population"] if base == "in_population" else reg["exclusion"].eq(base)
    return set(reg.loc[b, "pc_key"])


def load_tickets(first_week: int = 5, last_week: int = 39) -> pd.DataFrame:
    """Tickets of weeks W05..W39 opened before the cutoff: one row per ticket with its v4/v5 labels and link."""
    FO.assert_readable([f"2026-W{w:02d}" for w in range(first_week, last_week + 1)])
    tdir = paths.get_ticket_store()
    cols = ["number", "opened_at_ts", "is_device_health", "issue_type", "resolution"]
    wk = [f"2026-W{w:02d}" for w in range(first_week, last_week + 1)]
    t = pd.concat([pd.read_parquet(tdir / f"{w}.parquet", columns=cols) for w in wk if (tdir / f"{w}.parquet").exists()],
                  ignore_index=True)
    t["number"] = t["number"].astype(str)
    t["opened_at"] = pd.to_datetime(t.pop("opened_at_ts"))
    t = t[t["opened_at"] < tickets_cutoff()].drop_duplicates("number").reset_index(drop=True)
    lab = pd.concat([pd.read_parquet(tdir / "labels" / f"{w}.parquet") for w in wk if (tdir / "labels" / f"{w}.parquet").exists()],
                    ignore_index=True)
    v5 = lab[lab["label_version"] == _R1["label_version"]].drop_duplicates("number").set_index("number")
    t["dh_v4"] = t.pop("is_device_health").astype(bool)
    t["issue_v4"] = t.pop("issue_type").astype(str)
    t["dh_v5"] = t["number"].map(v5["is_device_health"]).fillna(False).astype(bool)
    t["issue_v5"] = t["number"].map(v5["issue_type"]).astype(str)
    t["physical_damage"] = t["number"].map(v5["physical_damage"]).fillna(False).astype(bool)
    lk = pd.read_parquet(tdir / "ticket_links.parquet").drop_duplicates("number", keep="last").set_index("number")
    t["pc_key"] = t["number"].map(lk["pc_key_fleet"])
    t["link"] = t["number"].map(lk["link_fleet"]).fillna("none").astype(str)
    t["day"] = t["opened_at"].dt.normalize()
    t["resolution"] = t["resolution"].astype(str)
    return t


def telemetry_coverage(weeks: List[int], s: FrameSettings, cache_dir: Path) -> pd.DataFrame:
    """Days with readings per PC in [ref - gap - window, ref - gap] for each Saturday-design week (cached)."""
    import duckdb
    cache_dir.mkdir(parents=True, exist_ok=True)
    p = cache_dir / f"sat_coverage_d{s.weekday_number}_g{s.gap_days}_w{s.window_days}.parquet"
    have = pd.read_parquet(p) if p.exists() else pd.DataFrame(columns=["pc_key", "days", "week"])
    need = [w for w in weeks if f"2026-W{w:02d}" not in set(have["week"])]
    if need:
        con = duckdb.connect(config={"threads": 8, "memory_limit": "8GB"})
        parts = [have] if len(have) else []
        for w in need:
            end = ref_day(w, s.weekday_number) - timedelta(days=s.gap_days)
            start = end - timedelta(days=s.window_days)
            FO.assert_day_readable(pd.Timestamp(end))
            fl = [str(f) for f in F.telemetry_files(pd.Timestamp(start), pd.Timestamp(end))]
            d = con.execute(f"""SELECT pc_key, count(DISTINCT date) AS days FROM read_parquet({fl})
                                WHERE date >= DATE '{start}' AND date <= DATE '{end}' GROUP BY 1""").df()
            d["week"] = f"2026-W{w:02d}"
            parts.append(d)
        con.close()
        have = pd.concat(parts, ignore_index=True)
        have.to_parquet(p, index=False)
    return have


# ---------------------------------------------------------------------------------------------- Saturday design
def saturday_rows(t: pd.DataFrame, reg: pd.DataFrame, s: FrameSettings, last_week: int,
                  cache_dir: Path) -> Tuple[pd.DataFrame, Dict[str, Dict[str, Any]]]:
    """Cases and sampled healthy PCs for each week W05..last_week on its reference day (Saturday)."""
    pop = population(reg, _R1["population_saturday"])
    links = tuple(_R1["links"])
    t = t[t["pc_key"].isin(pop) & t["link"].isin(links)]
    weeks = list(range(int(_R1["sat_first_week"]), last_week + 1))
    cov = telemetry_coverage(weeks, s, cache_dir)
    cutoff = tickets_cutoff()
    out, st = [], {}
    for w in weeks:
        wk = f"2026-W{w:02d}"
        ref = pd.Timestamp(ref_day(w, s.weekday_number))
        last = ref + pd.Timedelta(days=s.horizon_days - 1)
        if last >= cutoff:  # labels only as known at the cutoff
            last = cutoff - pd.Timedelta(days=1)
        win = t[(t["day"] >= ref) & (t["day"] <= last)]
        dh = win[win["dh_v5"]].sort_values("opened_at").drop_duplicates("pc_key")
        any_pcs = set(win["pc_key"])
        c = cov[(cov["week"] == wk) & (cov["days"] >= s.min_days)]
        elig = set(c["pc_key"]) & pop
        phys = set(win.loc[win["physical_damage"], "pc_key"]) if _R1["physical_damage_left_out"] else set()
        dh_f = sorted((set(dh["pc_key"]) & elig) - phys)
        healthy = sorted(elig - set(dh["pc_key"]) - phys)
        per_case = s.per_case_for(wk)
        rate = min(1.0, per_case * len(dh_f) / len(healthy)) if dh_f and healthy else 1.0
        samp = [h for h in healthy if salted_u(h, _R1["salt_sample"]) < rate]
        dmap = dh.set_index("pc_key")
        for h in dh_f:
            out.append((h, ref, 1, 1, wk, 1.0, dmap.at[h, "number"], dmap.at[h, "opened_at"], "sat", last))
        for h in samp:
            out.append((h, ref, 0, int(h in any_pcs), wk, 1.0 / rate, "", pd.NaT, "sat", last))
        st[wk] = {"dh_in_window": int(dh["pc_key"].nunique()), "cases": len(dh_f), "eligible": len(elig),
                  "healthy_candidates": len(healthy), "healthy_per_case": per_case, "rate": rate,
                  "healthy_sampled": len(samp), "physical_damage_left_out": len(phys & elig),
                  "label_last_day": str(last.date())}
    f = pd.DataFrame(out, columns=["pc_key", "ref_day", "label", "label_any", "week", "weight", "ticket_number",
                                   "ticket_opened", "part", "label_end"])
    return f, st


# ---------------------------------------------------------------------------------------------- v6 design
def v6_assign(tk: pd.DataFrame, pcs_main: set, share: float) -> Tuple[pd.DataFrame, Dict[str, Any]]:
    """One training row per PC: positive at its first device-health ticket by the cutoff, else an other-ticket
    negative at its first ticket, else (clean PCs) a negative on a day drawn from the positives' days; half of the
    clean PCs (by salted hash) are held out of the training part. PCs with a physical-damage ticket are left out."""
    end_cut = pd.Timestamp(_FRAME["splits_v5"]["label_cutoff"]) + pd.Timedelta(days=1)
    tk = tk[tk["host"].isin(pcs_main)].sort_values("opened_at")
    before = tk[tk["opened_at"] < end_cut]
    rows = []

    def ticket_row(t, label_hw):
        return {"host": t["host"], "ref_date": t["opened_at"].normalize(), "label_any": 1, "label_hw": int(label_hw),
                "issue_type": t["issue_type"], "resolution": t["resolution"], "incident_number": t["number"],
                "source": "incident", "role": "train"}

    first_hw = before[before["is_hardware"].astype(bool)].groupby("host").first().reset_index()
    first_any = before.groupby("host").first().reset_index()
    first_any = first_any[~first_any["host"].isin(first_hw["host"])]
    for _, t in first_hw.iterrows():
        rows.append(ticket_row(t, 1))
    for _, t in first_any.iterrows():
        rows.append(ticket_row(t, 0))
    ticketed = set(first_hw["host"]) | set(first_any["host"])
    clean = sorted(set(pcs_main) - ticketed)
    to_test = {h for h in clean if salted_u(h, _R1["salt_test_pool"]) < share}
    pos_days = np.sort(pd.to_datetime(first_hw["opened_at"]).dt.normalize().to_numpy())
    for h in clean:
        if h in to_test:
            continue
        d = pos_days[int(salted_u(h, _R1["salt_train_day"]) * len(pos_days))]
        rows.append({"host": h, "ref_date": pd.Timestamp(d), "label_any": 0, "label_hw": 0, "issue_type": "None",
                     "resolution": "None", "incident_number": "", "source": "control", "role": "train"})
    out = pd.DataFrame(rows)
    n_damage = 0
    if "physical_damage" in tk:
        dmg_hosts = set(tk.loc[tk["physical_damage"].astype(bool) & (tk["opened_at"] < end_cut), "host"])
        hit = out["host"].isin(dmg_hosts).to_numpy()
        n_damage = int(hit.sum())
        out = out[~hit].reset_index(drop=True)
    out["ref_date"] = pd.to_datetime(out["ref_date"])
    out["week"] = iso_week_label(out["ref_date"])
    return out, {"clean_at_freeze": len(clean), "clean_to_test_pool": len(to_test),
                 "ticketed_by_cutoff": len(ticketed), "left_out_physical_damage": n_damage}


def v6_sample_healthy(rows: pd.DataFrame, s: FrameSettings) -> Tuple[pd.DataFrame, Dict[str, Any]]:
    """Every device-health example and a sample of the others, per week at rate min(1, per_case * cases / others)."""
    wk = iso_week_label(rows["ref_date"])
    keep = np.ones(len(rows), bool)
    w = np.ones(len(rows))
    rates = {}
    for week in sorted(set(wk)):
        m = wk == week
        pos = int(rows.loc[m, "label_hw"].sum())
        neg = int(m.sum() - pos)
        per_case = s.per_case_for(week)
        rate = min(1.0, per_case * pos / neg) if neg else 1.0
        rates[week] = {"device_health": pos, "others": neg, "healthy_per_case": per_case, "rate": rate}
        others = m & (rows["label_hw"] == 0).to_numpy()
        u = np.array([salted_u(h, _R1["salt_sample"]) for h in rows.loc[others, "host"]])
        keep[np.flatnonzero(others)[u >= rate]] = False
        w[others] = 1.0 / rate if rate > 0 else 1.0
    out = rows.assign(sample_weight=w)[keep].reset_index(drop=True)
    return out, {"weeks": rates, "kept_rows": int(len(out)), "rows_before": int(len(rows))}


def v6_rows(t: pd.DataFrame, reg: pd.DataFrame, s: FrameSettings) -> Tuple[pd.DataFrame, Dict[str, Any]]:
    pop = population(reg, _R1["population_v6"])
    links = tuple(_R1["links"])
    t = t[t["pc_key"].isin(pop) & t["link"].isin(links) & (t["opened_at"] >= pd.Timestamp(_R1["v6_from"]))]
    tk = pd.DataFrame({"host": t["pc_key"].to_numpy(), "opened_at": t["opened_at"].to_numpy(),
                       "is_hardware": t["dh_v5"].to_numpy(), "issue_type": t["issue_v5"].to_numpy(),
                       "resolution": t["resolution"].to_numpy(), "number": t["number"].to_numpy()})
    if _R1["physical_damage_left_out"]:
        tk["physical_damage"] = t["physical_damage"].to_numpy()
    rows, st = v6_assign(tk, pop, float(_R1["v6_clean_share"]))
    rows, st["sampling"] = v6_sample_healthy(rows, s)
    rows = rows[rows["week"].isin(_R1["v6_weeks"])].reset_index(drop=True)
    f = pd.DataFrame({"pc_key": rows["host"], "ref_day": pd.to_datetime(rows["ref_date"]), "label": rows["label_hw"],
                      "label_any": rows["label_any"], "week": rows["week"], "weight": rows["sample_weight"],
                      "ticket_number": rows["incident_number"].astype(str), "ticket_opened": pd.NaT, "part": "v6",
                      "label_end": pd.to_datetime(rows["ref_date"])})
    f["ticket_opened"] = f["ticket_number"].map(t.set_index("number")["opened_at"])
    return f, st


def known_flag(f: pd.DataFrame, t: pd.DataFrame, s: FrameSettings) -> np.ndarray:
    """The alert list's known-problem rule: any linked ticket opened in the recent-ticket days up to the window end."""
    lk = t[t["link"].isin(tuple(_R1["links"]))][["pc_key", "day"]]
    q = pd.DataFrame({"i": np.arange(len(f)), "pc_key": f["pc_key"].to_numpy(),
                      "asof": (f["ref_day"] - pd.Timedelta(days=s.gap_days)).to_numpy()})
    m = q.merge(lk, on="pc_key")
    days = int(_FRAME["recent_ticket_days"])
    hit = m[(m["day"] > m["asof"] - pd.Timedelta(days=days)) & (m["day"] <= m["asof"])]["i"].unique()
    out = np.zeros(len(f), bool)
    out[hit] = True
    return out


# ---------------------------------------------------------------------------------------------- hashes
def code_files() -> List[Path]:
    root = paths.get_root()
    return [root / "src" / "ew" / "cases" / n for n in ("frame.py", "folds.py", "features.py", "labels.py", "link.py")]


def config_identity() -> Dict[str, Any]:
    """The configuration values that decide the rows (not gate, EDA or add-on settings, which cannot change a row)."""
    fr, da, lb = config.load_section("frame"), config.load_section("data"), config.load_section("labels")
    return {"frame": {k: fr[k] for k in ("r1", "folds", "scales", "features", "protocol", "splits_v5", "recent_ticket_days")},
            "data": {k: da[k] for k in ("ingest", "readings")}, "labels": lb}


def data_identity() -> str:
    """Hash of the two store build records (what the 25 Oct stores were built from)."""
    parts = []
    for p in (paths.get_fleet_store() / "_build.json", paths.get_ticket_store() / "_build.json"):
        parts.append(sha256_file(p) if p.is_file() else "missing")
    return sha256_str(canonical_json(parts))


def frame_hash(s: FrameSettings, scale: str) -> str:
    """Hash of what defines the rows: settings, scale, store identity and the frame code and configs."""
    code = sha256_str(canonical_json([sha256_file(p) for p in code_files() if p.is_file()]))
    return sha256_str(canonical_json({"settings": s.as_dict(), "scale": scale, "data": data_identity(), "code": code,
                                      "config": config_identity()}))


def content_hash(f: pd.DataFrame) -> str:
    """Hash of the row identities, labels and weights (what 'exactly as before' is checked on)."""
    d = f[["pc_key", "ref_day", "label", "weight"]].copy()
    d["ref_day"] = pd.to_datetime(d["ref_day"]).dt.strftime("%Y-%m-%d")
    d["weight"] = d["weight"].round(9)
    d = d.sort_values(["pc_key", "ref_day"], kind="mergesort")
    return sha256_str(d.to_csv(index=False))


# ---------------------------------------------------------------------------------------------- build
def build_frame(s: Optional[FrameSettings] = None, cache_dir: Optional[Path] = None,
                with_inputs: bool = True, log=print) -> Tuple[pd.DataFrame, Dict[str, Any]]:
    """Build the frame of one variant: rows of both parts, purge flags, the 135 inputs and the profile codes.

    Returns (frame, stats). stats holds every count the build computed (saved as CSVs by save_frame).
    """
    from ew.data import gate
    gate.require_passed()                      # later layers refuse to start when the data gate is missing or failed
    s = s or FrameSettings()
    cache_dir = cache_dir or paths.get_cases_dir()
    reg = registry()
    t = load_tickets()
    sat_last = 39 if s.design == "all_saturday" else int(_R1["sat_last_week"])
    a, sa = saturday_rows(t, reg, s, sat_last, cache_dir)
    b, sb = (pd.DataFrame(), {}) if s.design == "all_saturday" else v6_rows(t, reg, s)
    f = pd.concat([x for x in (a, b) if len(x)], ignore_index=True)
    f["ref_day"] = pd.to_datetime(f["ref_day"])
    f["label_end"] = pd.to_datetime(f["label_end"])
    f["label"] = f["label"].astype(int)
    f["weight"] = f["weight"].astype(float)
    f["end_day"] = [F.to_day(r) - s.gap_days for r in f["ref_day"]]
    f["known_problem"] = known_flag(f, t, s)
    if _R1["purge"]:
        for v in _FRAME["folds"]["validation_weeks"]:
            mon = pd.Timestamp(date.fromisocalendar(2026, week_number(v), 1))
            f[f"purge_{v}"] = (f["part"] == "sat").to_numpy() & (f["label_end"] >= mon).to_numpy() & (f["week"] < v).to_numpy()
    stats: Dict[str, Any] = {"saturday": sa, "v6": {k: v for k, v in sb.items() if k != "sampling"},
                             "v6_sampling": sb.get("sampling"), "rows_before_coverage": len(f)}
    if with_inputs:
        x, cov = F.compute_inputs(f[["pc_key", "end_day"]], s.feature_span, last_allowed_day=tickets_cutoff() - pd.Timedelta(days=1))
        keep = cov >= s.min_days
        stats["dropped_low_coverage"] = {wk: int(((~keep) & (f["week"] == wk).to_numpy()).sum()) for wk in sorted(f["week"].unique())}
        f = f[keep].reset_index(drop=True)
        f["coverage"] = cov[keep]
        inputs = pd.DataFrame(x[keep].astype("float32"), columns=F.FEATURE_COLS)
        prof = pd.DataFrame(F.profile_codes(f["pc_key"], f["end_day"]).astype("float64"), columns=F.PROFILE_COLS)
        f = pd.concat([f.reset_index(drop=True), inputs, prof], axis=1)
    f["ticket_key"] = [salted_key(n, "tk") if n else "" for n in f["ticket_number"]]
    f = f.drop(columns=["ticket_number"])
    stats["rows"] = int(len(f))
    stats["cases"] = int(f["label"].sum())
    return f, stats


def counts_tables(f: pd.DataFrame, stats: Dict[str, Any]) -> Dict[str, pd.DataFrame]:
    """Every count the build computed, as tables (rule 11: saved as CSV next to the frame)."""
    sat = pd.DataFrame.from_dict(stats["saturday"], orient="index").rename_axis("week").reset_index() \
        if stats["saturday"] else pd.DataFrame()
    v6 = stats.get("v6_sampling") or {}
    v6w = pd.DataFrame.from_dict(v6.get("weeks", {}), orient="index").rename_axis("week").reset_index() \
        if v6.get("weeks") else pd.DataFrame()
    per = f.groupby(["week", "part"]).agg(rows=("pc_key", "size"), cases=("label", "sum"), pcs=("pc_key", "nunique")).reset_index()
    drop = pd.DataFrame(sorted(stats.get("dropped_low_coverage", {}).items()), columns=["week", "dropped_low_coverage"])
    purge = pd.DataFrame([{"fold": v, "purged_rows": int(f[f"purge_{v}"].sum())}
                          for v in _FRAME["folds"]["validation_weeks"] if f"purge_{v}" in f])
    return {"frame_rows_per_week": per, "frame_saturday_counts": sat, "frame_v6_sampling_counts": v6w,
            "frame_dropped_low_coverage": drop, "frame_purge_counts": purge}


def save_frame(f: pd.DataFrame, stats: Dict[str, Any], out_dir: Path, name: str, s: FrameSettings, scale: str) -> Dict[str, str]:
    """Write frame_<name>.parquet (zstd), its counts as CSV, and a small JSON record. Returns the paths."""
    out_dir.mkdir(parents=True, exist_ok=True)
    fp = out_dir / f"frame_{name}.parquet"
    tmp = fp.with_name(fp.name + ".tmp")
    f.to_parquet(tmp, index=False, compression="zstd")
    tmp.replace(fp)
    written = {"frame": str(fp)}
    for tname, df in counts_tables(f, stats).items():
        p = out_dir / f"{tname}_{name}.csv"
        df.to_csv(p, index=False)
        written[tname] = str(p)
    rec = {"name": name, "scale": scale, "settings": s.as_dict(), "frame_hash": frame_hash(s, scale),
           "content_hash": content_hash(f), "rows": int(len(f)), "cases": int(f["label"].sum()),
           "stats": {k: v for k, v in stats.items() if k in ("rows_before_coverage", "rows", "cases")}}
    jp = out_dir / f"frame_{name}.json"
    jp.write_text(json.dumps(rec, indent=1, default=str), encoding="utf-8")
    written["record"] = str(jp)
    return written
