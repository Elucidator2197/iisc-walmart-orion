#!/usr/bin/env python3
"""Prompt 11g step 0a / 0b / 0e: build the fleet store again, from the raw files, into a new dated folder
data/fleet_2026-10-25/ (data/fleet stays as it was: the frozen v6 and the earlier prompts read it).

  telemetry  one file per ISO week, 2025-W37 .. 2026-W43: one row per PC (pc_key) and day with the 15 readings.
             Weeks up to 2026-W30 from every core_readings_daily pull (fleet_history, fleet_history_2, retired_pcs,
             retired_mac_other, older_readings), rows assigned to the ISO week of their own day (a week folder can hold
             days of the next week), duplicates of a PC-day merged by the maximum of each reading (the rule of the store);
             W31-W42 = the fleet_uniform weeks of data/fleet/telemetry (complete against the raw files: Prompt D4-local);
             W43 = that week + newest_readings (22-23 Oct).
             Fixes the W18 gap: the 24 Oct build never wrote fleet_history_2's 27-30 Apr into the W18 file (it existed
             from fleet_history), and integrate_11d2.step3 added only PCs 'not already in the week' (by pc_key, not by
             PC-day).
  registry   data/fleet_2026-10-25/pcs.parquet: build_fleet_store.registry() over device_daily_detail W31-W43 (so PCs
             first seen after 27 Sep are in it), fleet details merged; then every other PC key of the telemetry: the
             retired Windows desktops / laptops (retired_pcs.csv: 'retired', in the population), the retired Macs / VMs /
             others (all_retired_hosts.csv: their type, not in the population), and PCs seen only before 1 Feb with no
             profile anywhere ('no profile', not in the population).
  extras     every Prompt D3 pull -> data/fleet_2026-10-25/extra/<pull>/<week>.parquet (pc_key, date + the pulled
             columns; weekly user table: pc_key, week).
Usage: p11g_build_store.py telemetry|registry|extras
"""

import glob
import json
import re
import shutil
import sys
import time
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))
import p11g_common as P  # noqa: E402
from orion_ew.common import anonymise as A  # noqa: E402
from orion_ew.common import config as C  # noqa: E402

OUT = P.FLEET2
METRICS = list(C.METRICS)
RAWC = ROOT / "data/raw/orion/core_readings_daily"


def con_():
    c = duckdb.connect(config={"threads": 8, "memory_limit": "8GB", "max_temp_directory_size": "6GB"})
    c.execute(f"SET temp_directory='{ROOT / 'data/fleet/_tmp'}'")
    c.execute("SET preserve_insertion_order=false")
    return c


def weeks_between(a, b):
    d = pd.date_range(pd.Timestamp.fromisocalendar(int(a[:4]), int(a[-2:]), 1), pd.Timestamp.fromisocalendar(int(b[:4]), int(b[-2:]), 1), freq="7D")
    return [f"{x.isocalendar()[0]}-W{x.isocalendar()[1]:02d}" for x in d]


def namemap(con, files, col="computer_name"):
    n = con.execute(f"SELECT DISTINCT lower(trim(CAST({col} AS VARCHAR))) AS n FROM read_json({files}, format='newline_delimited', "
                    f"columns={{'{col}': 'VARCHAR'}}, ignore_errors=true) WHERE {col} IS NOT NULL AND trim({col}) != ''").df()
    n["k"] = [A.key(x, "pc") for x in n["n"]]
    return n


def unify(nk):
    """Prompt 11g: Orion named PCs by their full domain name in Sep-Oct 2025 and by the short name later, so one PC can
    carry two names. A name whose full-name key is not a registry PC (device rows W31-W43) takes the key of the registry
    PC with the same short host, when exactly one non-ambiguous registry PC has that short host."""
    base = pd.read_parquet(OUT / "pcs_base.parquet", columns=["pc_key", "host", "ambiguous"])
    keys = set(base["pc_key"])
    ok = base[~base["ambiguous"]]
    cnt = base.groupby("host")["pc_key"].nunique()
    uniq = ok[ok["host"].isin(cnt[cnt == 1].index)].set_index("host")["pc_key"]
    sh = nk["n"].str.split(".").str[0]
    move = ~nk["k"].isin(keys) & sh.isin(uniq.index)
    nk = nk.copy()
    nk["k_full"] = nk["k"]
    nk.loc[move, "k"] = sh[move].map(uniq)
    nk["unified"] = move
    # the other names (retired PCs, PCs seen only in the history pulls): one key per short host, the key of the bare
    # short name (the form Orion reports from late 2025 on), so a PC's long and short names become one PC
    rest = ~nk["k"].isin(keys) & (nk["n"] != sh)
    nk.loc[rest, "k"] = [A.key(x, "pc") for x in sh[rest]]
    nk.loc[rest, "unified"] = True
    dom = nk.loc[~nk["k_full"].isin(keys)].assign(sh=sh, dom=nk["n"].str.partition(".")[2])
    nk.attrs["short_hosts_with_several_domains"] = int((dom.groupby("sh")["dom"].nunique() > 1).sum())
    return nk


def registry_base():
    tm = P.Timer("11g step 0e registry base")
    import build_fleet_store as B
    B.FLEET = OUT
    OUT.mkdir(parents=True, exist_ok=True)
    st = B.registry(B.weeks("2026-W31..2026-W43"), log=lambda *a: None)
    shutil.move(OUT / "pcs.parquet", OUT / "pcs_base.parquet")
    P.save("step0e_registry_base", st)
    tm.done({"pcs": st["pcs"]})


def telemetry():
    tm = P.Timer("11g step 0a/0b build telemetry")
    tel = OUT / "telemetry"
    tel.mkdir(parents=True, exist_ok=True)
    con = con_()
    allf = sorted(glob.glob(str(RAWC / "*/*.jsonl.gz")))
    nk = unify(namemap(con, allf))
    con.register("NK", nk)
    P.log(f"core_readings_daily: {len(allf)} files, {len(nk):,} names, {int(nk['unified'].sum()):,} unified to the PC of their short host; "
          f"short hosts outside the registry with several domain names (could be two machines): {nk.attrs['short_hosts_with_several_domains']}")
    nk[["unified"]].assign(n_dots=nk["n"].str.contains(r"\.")).value_counts().reset_index().to_csv(P.RUN / "step0_name_unify.csv", index=False)
    spec = ", ".join([f"'{c}': 'VARCHAR'" for c in ("computer_name", "load_date")] + [f"'{m}': 'DOUBLE'" for m in METRICS])
    stats = {}
    for wk in weeks_between("2025-W37", "2026-W43"):
        t0 = time.time()
        dst = tel / f"{wk}.parquet"
        if wk >= "2026-W31" and wk <= "2026-W42":
            shutil.copy2(ROOT / f"data/fleet/telemetry/{wk}.parquet", dst)
            n = con.execute(f"SELECT count(*), count(DISTINCT pc_key) FROM read_parquet('{dst}')").fetchone()
            stats[wk] = {"rows": int(n[0]), "pcs": int(n[1]), "source": "data/fleet/telemetry (fleet_uniform)"}
            P.log(wk, stats[wk])
            continue
        y, w = int(wk[:4]), int(wk[-2:])
        mon = pd.Timestamp.fromisocalendar(y, w, 1)
        near = {f"{(mon + pd.Timedelta(days=k)).isocalendar()[0]}-W{(mon + pd.Timedelta(days=k)).isocalendar()[1]:02d}" for k in (-7, 0, 7)}
        fl = [f for f in allf if Path(f).parts[-2] in near]
        parts = []
        if fl:
            parts.append(f"""SELECT NK.k AS pc_key, split_part(NK.n, '.', 1) AS host, CAST(substr(r.load_date, 1, 10) AS DATE) AS date,
                             {', '.join('r.' + m for m in METRICS)}, regexp_extract(r.filename, '/([a-z_0-9]+)\\.jsonl', 1) AS pulls
                             FROM read_json({fl}, format='newline_delimited', columns={{{spec}}}, ignore_errors=true, filename=true) r
                             JOIN NK ON NK.n = lower(trim(r.computer_name))
                             WHERE TRY_CAST(substr(r.load_date, 1, 10) AS DATE) IS NOT NULL
                               AND strftime(CAST(substr(r.load_date, 1, 10) AS DATE), '%G-W%V') = '{wk}'""")
        if wk == "2026-W43":
            parts.append(f"SELECT pc_key, host, CAST(date AS DATE) AS date, {', '.join(METRICS)}, pulls FROM read_parquet('{ROOT / 'data/fleet/telemetry/2026-W43.parquet'}')")
        if not parts:
            continue
        q = " UNION ALL ".join(parts)
        agg = ", ".join(f"CAST(max({m}) AS FLOAT) AS {m}" for m in METRICS)
        con.execute(f"""COPY (SELECT pc_key, first(host) AS host, CAST(date AS TIMESTAMP) AS date, {agg}, string_agg(DISTINCT pulls, '+') AS pulls
                              FROM ({q}) GROUP BY pc_key, date ORDER BY pc_key, date) TO '{dst}' (FORMAT PARQUET, COMPRESSION ZSTD)""")
        n = con.execute(f"SELECT count(*), count(DISTINCT pc_key) FROM read_parquet('{dst}')").fetchone()
        stats[wk] = {"rows": int(n[0]), "pcs": int(n[1]), "source": "raw core_readings_daily" + (" + fleet_uniform" if wk == "2026-W43" else ""),
                     "seconds": round(time.time() - t0)}
        P.log(wk, stats[wk])
    (OUT / "_build.json").write_text(json.dumps({"prompt": "Prompt 11g", "telemetry": stats}, indent=1))
    P.add_rows([P.row("11g step 0a build telemetry", "fleet store week rebuilt (data/fleet_2026-10-25)", v["source"], wk, "rows", v["rows"], "built",
                      "data/fleet_2026-10-25/_build.json", pop="fleet store") for wk, v in stats.items()])
    tm.done({"weeks": len(stats)})


def registry():
    tm = P.Timer("11g step 0e build registry")
    st = json.loads((P.RUN / "step0e_registry_base.json").read_text())
    reg = pd.read_parquet(OUT / "pcs_base.parquet")
    # fleet details (Prompt 11d2 step 4): country, role, manufacturer, model per fleet PC
    fd = pd.read_csv(ROOT / "data/incoming/fleet_details/fleet_details.csv.gz")
    fd["host"] = fd["host"].astype(str).str.lower().str.strip()
    fd = fd.drop_duplicates("host").set_index("host")
    reg["country"] = reg["host"].map(fd["country"])
    reg["device_role_type"] = reg["host"].map(fd["device_role_type"])
    # every other PC key of the telemetry
    tel = sorted(glob.glob(str(OUT / "telemetry/*.parquet")))
    con = con_()
    k = con.execute(f"SELECT pc_key, first(host) AS host, min(date) AS first_day, max(date) AS last_day, string_agg(DISTINCT pulls, '+') AS pulls "
                    f"FROM read_parquet({tel}) GROUP BY pc_key").df()
    miss = k[~k["pc_key"].isin(set(reg["pc_key"]))].copy()
    rp = pd.read_csv(ROOT / "data/incoming/retired_pcs/retired_pcs.csv.gz")
    rp["host"] = rp["host"].astype(str).str.lower().str.strip()
    ar = pd.read_csv(ROOT / "data/incoming/retired_pcs/all_retired_hosts.csv.gz")
    ar["host"] = ar["host"].astype(str).str.lower().str.strip()
    ar = ar.drop_duplicates("host").set_index("host")
    rph = set(rp["host"])

    def group(h, pulls):
        if h in rph:
            return "retired"
        if h in ar.index:
            r = ar.loc[h]
            os_, ch = str(r["operating_system"]).lower(), str(r["chassis_type"])
            if "mac" in os_ or ch.startswith(("Mac", "iMac")):
                return "Mac (retired)"
            if str(r["is_virtual"]) == "Yes" or ch == "Virtual":
                return "virtual machine (retired)"
            return "other (retired)"
        return "no profile (seen only before 1 Feb or only in history pulls)"
    miss["exclusion"] = [group(h, p) for h, p in zip(miss["host"], miss["pulls"])]
    for c in ("chassis_type", "operating_system", "is_virtual"):
        miss[c] = miss["host"].map(ar[c]) if c in ar.columns else None
    miss.loc[miss["exclusion"] == "retired", "chassis_type"] = miss["host"].map(rp.drop_duplicates("host").set_index("host")["chassis_type"])
    miss["in_population"] = miss["exclusion"].eq("retired")
    miss["ambiguous"] = False
    miss["case_variants"] = 1
    miss["first_day"] = pd.to_datetime(miss["first_day"]).dt.strftime("%Y-%m-%d")
    miss["last_day"] = pd.to_datetime(miss["last_day"]).dt.strftime("%Y-%m-%d")
    miss["serials"] = [[] for _ in range(len(miss))]
    out = pd.concat([reg, miss.drop(columns=["pulls"])], ignore_index=True)
    out["names_for_short_host"] = out.groupby("host")["pc_key"].transform("nunique")
    out.to_parquet(OUT / "pcs.parquet", index=False)
    old = pd.read_parquet(ROOT / "data/fleet/pcs.parquet", columns=["pc_key", "exclusion", "in_population"])
    res = {"registry_from_device_detail_W31_W43": st, "pcs": int(len(out)), "by_exclusion": out["exclusion"].value_counts().to_dict(),
           "in_population": int(out["in_population"].sum()), "telemetry_keys": int(len(k)),
           "telemetry_keys_not_in_registry": int((~k["pc_key"].isin(set(out["pc_key"]))).sum()),
           "old_registry_pcs": int(len(old)), "old_pcs_missing_now": int((~old["pc_key"].isin(set(out["pc_key"]))).sum()),
           "group_changed_vs_old": int((old.set_index("pc_key")["exclusion"] != out.set_index("pc_key")["exclusion"].reindex(old["pc_key"]).values).sum()),
           "new_pcs_vs_old": int((~out["pc_key"].isin(set(old["pc_key"]))).sum())}
    P.save("step0e_registry", res)
    P.add_rows([P.row("11g step 0e registry", "PCs per group (registry rebuilt from W31-W43 + every telemetry key)", g, "", "pcs", int(n), "built",
                      "runs/2026-10-25_11g/step0e_registry.json", pop="fleet registry") for g, n in res["by_exclusion"].items()]
               + [P.row("11g step 0e registry", "registry check", kk, "", "count", res[kk], "built", "runs/2026-10-25_11g/step0e_registry.json", pop="fleet registry")
                  for kk in ("pcs", "in_population", "telemetry_keys", "telemetry_keys_not_in_registry", "old_pcs_missing_now", "group_changed_vs_old", "new_pcs_vs_old")])
    print(json.dumps({kk: v for kk, v in res.items() if kk != "registry_from_device_detail_W31_W43"}, indent=1))
    tm.done()


def extras():
    tm = P.Timer("11g step 0a build D3 extras")
    con = con_()
    man = pd.read_csv(ROOT / "data/incoming/PULL_MANIFEST_D3_orion.csv")
    groups = {}
    for f in glob.glob(str(ROOT / "data/raw/orion/*/*/d3_*.jsonl.gz")):
        p = Path(f)
        groups.setdefault((p.name.split(".")[0], p.parts[-3]), []).append(f)
    allf = [f for v in groups.values() for f in v]
    nk = unify(namemap(con, allf))
    con.register("NK", nk)
    stats = {}
    for (pull, tab), fl in sorted(groups.items()):
        d = OUT / "extra" / f"{pull}__{tab}"
        d.mkdir(parents=True, exist_ok=True)
        for f in sorted(fl):
            wk = Path(f).parts[-2]
            dst = d / f"{wk}.parquet"
            if dst.exists():
                continue
            per = "week" if tab == "device_user_all_weekly" else "date"
            dexpr = "r.wk AS week" if per == "week" else "CAST(substr(CAST(r.day AS VARCHAR), 1, 10) AS DATE) AS date"
            keep_id = tab in ("device_extra_daily", "storage_predictions", "stability_predictions", "slowness_predictions",
                              "remediation_actions", "tanium_targets", "slowness_tanium_targets", "stability_tanium_targets")
            drop = ["computer_name", "host"] + ([] if keep_id else ["computer_id", "serial"])
            have = list(con.execute(f"DESCRIBE SELECT * FROM read_json('{f}', format='newline_delimited', sample_size=20000)").df()["column_name"])
            ex = ", ".join(c for c in drop if c in have)
            con.execute(f"""COPY (SELECT NK.k AS pc_key, {dexpr}, r.* EXCLUDE ({ex})
                                  FROM read_json('{f}', format='newline_delimited', union_by_name=true, sample_size=20000) r
                                  LEFT JOIN NK ON NK.n = lower(trim(CAST(r.computer_name AS VARCHAR))))
                            TO '{dst}' (FORMAT PARQUET, COMPRESSION ZSTD)""")
        n = con.execute(f"SELECT count(*), count(DISTINCT pc_key) FROM read_parquet('{d}/*.parquet')").fetchone()
        sz = sum(x.stat().st_size for x in d.glob("*.parquet"))
        stats[f"{pull}/{tab}"] = {"files": len(fl), "rows": int(n[0]), "pcs": int(n[1]), "bytes": int(sz)}
        P.log(pull, tab, stats[f"{pull}/{tab}"])
    b = json.loads((OUT / "_build.json").read_text()) if (OUT / "_build.json").exists() else {}
    b["extras"] = stats
    (OUT / "_build.json").write_text(json.dumps(b, indent=1))
    P.add_rows([P.row("11g step 0a build D3 extras", "D3 pull built into data/fleet_2026-10-25/extra", k, "", "rows", v["rows"], "built",
                      "data/fleet_2026-10-25/_build.json", pop="fleet store") for k, v in stats.items()])
    tm.done({"pulls": len(stats)})


if __name__ == "__main__":
    {"registry_base": registry_base, "telemetry": telemetry, "registry": registry, "extras": extras}[sys.argv[1]]()
