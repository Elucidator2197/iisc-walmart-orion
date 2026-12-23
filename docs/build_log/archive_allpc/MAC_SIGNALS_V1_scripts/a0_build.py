"""A0: the per-ticket working table of Part A (Mac against Windows, 8-issue tickets of train W22-W31 and validation W32-W36).

Reads local files only. Identifiers (PC key, ticket id, ticket number, caller, CI host, serial) are used in memory to derive flags and are not kept: the scratch table
results/mac_signals_v1/_tmp/tickets8.parquet holds the hashed PC key (needed to count tickets per PC), flags, labels and categorical fields, no ticket text and no number.
No model is trained or scored.

Run from the project root: .venv/bin/python -I docs/build_log/MAC_SIGNALS_V1_scripts/a0_build.py
"""
from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as C  # noqa: E402

K = 8


def load_rules_module():
    spec = importlib.util.spec_from_file_location("issue_rules_file", str(C.ISSUE_RULES))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def frame_lookup(dirpath: Path, block: str) -> pd.DataFrame:
    """(pc_key, ref_day) -> first-seen days of the PROFILE input, for the frame rows of a block."""
    rows = pd.read_parquet(dirpath / f"rows_{block}.parquet", columns=["pc_key", "ref_day"])
    prof = pd.read_parquet(dirpath / f"inputs_{block}_raw_PROFILE.parquet", columns=["row", "pf_first_seen_days"])
    assert (prof["row"].to_numpy() == np.arange(len(rows))).all(), f"{dirpath} {block}: PROFILE rows are not aligned"
    rows["fs"] = prof["pf_first_seen_days"].to_numpy(float)
    rows["ref_day"] = pd.to_datetime(rows["ref_day"]).astype("datetime64[ns]")
    return rows.drop_duplicates(["pc_key", "ref_day"]).set_index(["pc_key", "ref_day"])


def main() -> None:
    C.guard("a0 start")
    C.TMP.mkdir(parents=True, exist_ok=True)
    checks = []

    def check(name, got, want, note=""):
        ok = (got == want)
        checks.append({"check": name, "this_run": str(got), "expected": str(want), "equal": bool(ok), "note": note})
        C.log(f"check {name}: got {got}, expected {want} -> {'ok' if ok else 'DIFFERENT'}")

    def info(name, value, note=""):
        checks.append({"check": name, "this_run": str(value), "expected": "", "equal": "", "note": note})
        C.log(f"info {name}: {value}")

    # ---------------------------------------------------------------- tickets of the 8 issues, each once, blocks
    P = pd.read_parquet(C.POP_P, columns=["tk", "pc", "opened", "resolved", "res_hours"] + [f"t{i}" for i in range(K)] + ["any_target"])
    P["opened"] = pd.to_datetime(P["opened"])
    P["resolved"] = pd.to_datetime(P["resolved"])
    P = P[P["opened"] < pd.Timestamp(C.TICKET_CUTOFF)].reset_index(drop=True)
    T = P[P["any_target"]].copy()
    T["sat"] = C.saturday_on_or_before(T["opened"].dt.normalize())
    sats_train = {C.saturday_of_week(w) for w in range(C.TRAIN[0], C.TRAIN[1] + 1)}
    tt = T[T["sat"].isin({pd.Timestamp(d) for d in sats_train})]
    n = [int(tt[f"t{i}"].sum()) for i in range(K)]
    order = sorted(range(K), key=lambda i: (-n[i], i))
    check("issue order of the training block", " > ".join(C.SHORT[i] for i in order), " > ".join(C.SHORT[C.TARGETS.index(x)] for x in C.ONCE_ORDER), "FUNNEL_AND_HOURS.md, each ticket once")
    T["wk"] = T["sat"].dt.isocalendar().week.astype(int)
    T = T[T["wk"].between(C.TRAIN[0], C.VALID[1]) & (T["sat"].dt.year == 2026)].reset_index(drop=True)
    pos = {i: k for k, i in enumerate(order)}
    flags = T[[f"t{i}" for i in range(K)]].to_numpy(bool)
    T["prim"] = [min(np.flatnonzero(r), key=lambda i: pos[i]) for r in flags]
    T["n_issues"] = flags.sum(1)
    T["block"] = np.where(T["wk"] <= C.TRAIN[1], "train", "validation")
    check("train tickets of the 8 issues (each once)", int((T["block"] == "train").sum()), 4686, "FUNNEL_AND_HOURS.md section 2a")
    check("validation tickets of the 8 issues (each once)", int((T["block"] == "validation").sum()), 1798, "FUNNEL_AND_HOURS.md section 2a")

    # ---------------------------------------------------------------- platform class from the registry
    reg = pd.read_parquet(C.REG, columns=["pc_key", "host", "serials", "exclusion", "in_population"]).drop_duplicates("pc_key").set_index("pc_key")
    excl = T["pc"].map(reg["exclusion"])
    inpop = T["pc"].map(reg["in_population"]).fillna(False).astype(bool)
    T["cls"] = np.where(excl.isin(["Mac", "Mac (retired)"]), "Mac", np.where(inpop, "Windows", "Other"))
    T["mac_retired"] = excl.eq("Mac (retired)").to_numpy()
    for b, mac_want in (("train", 624), ("validation", 310)):
        check(f"Mac tickets, {b}", int(((T["block"] == b) & (T["cls"] == "Mac")).sum()), mac_want, "MAC_CHECK_V1.md section 3")

    # ---------------------------------------------------------------- frame rows and first-seen days (each class has its own frame)
    T["has_row"] = False
    T["fs"] = np.nan
    for cls, d in (("Windows", C.WIN_FRAME), ("Mac", C.MAC_FRAME)):
        for blk in ("train", "validation"):
            fl = frame_lookup(d, blk)
            m = ((T["cls"] == cls) & (T["block"] == blk)).to_numpy()
            idx = pd.MultiIndex.from_arrays([T.loc[m, "pc"], T.loc[m, "sat"].astype("datetime64[ns]")])
            hit = fl["fs"].reindex(idx)
            has = idx.isin(fl.index)
            T.loc[m, "has_row"] = has
            T.loc[m, "fs"] = hit.to_numpy()
            C.log(f"{cls} {blk}: tickets {int(m.sum())}, with a frame row {int(has.sum())}")
    T["new"] = T["has_row"] & (T["fs"] < 43)
    check("Mac validation tickets with a frame row", int(((T["cls"] == "Mac") & (T["block"] == "validation") & T["has_row"]).sum()), 257, "MAC_V1.md")

    # ---------------------------------------------------------------- labels: resolution class and fix type (resolved before 7 Sep 2026 only)
    kg = pd.read_parquet(C.KG_TICKETS, columns=["tk", "resolved", "resolution", "u_resolution_type", "close_code", "assignment_group"]).drop_duplicates("tk").set_index("tk")
    res_ok = (kg["resolved"].notna() & (pd.to_datetime(kg["resolved"]) < C.END_LABEL))
    cls_lab = kg["resolution"].where(res_ok & kg["resolution"].notna() & (kg["resolution"] != "Unresolved / other"), None)
    ass = pd.read_parquet(C.FT_ASSIGN, columns=["tk", "fixtype"]).drop_duplicates("tk").set_index("tk")
    lab = pd.read_csv(C.FT_LABELS, usecols=["fixtype", "name"])
    name_of = {int(i): s for i, s in zip(lab["fixtype"], lab["name"])}
    ft_name = ass["fixtype"].map(lambda x: name_of[int(x)])
    ft_name = ft_name.where(res_ok.reindex(ft_name.index).fillna(False), None)
    T["res_class"] = T["tk"].map(cls_lab)
    T["fixtype"] = T["tk"].map(ft_name)
    T["class_known"] = T["res_class"].notna()
    T["ft_known"] = T["fixtype"].notna()
    T["nondev_class"] = T["res_class"].isin(C.NON_DEVICE_CLASSES)
    T["nondev_type"] = T["fixtype"].isin(list(C.NON_DEVICE_TYPES))
    T["nondev"] = T["nondev_class"] | T["nondev_type"]
    T["hours"] = T["res_hours"].astype(float)

    # ---------------------------------------------------------------- repeat of the same issue in the 14 days before the alert Saturday (same rule as improve_v1.why_missed)
    pcs = set(T["pc"])
    O = P[P["any_target"] & P["pc"].isin(pcs)][["tk", "pc", "opened", "resolved"] + [f"t{i}" for i in range(K)]]
    m = T[["tk", "pc", "sat"] + [f"t{i}" for i in range(K)]].merge(O, on="pc", suffixes=("", "_o"))
    m = m[m["tk"] != m["tk_o"]]
    share = np.zeros(len(m), bool)
    for i in range(K):
        share |= m[f"t{i}"].to_numpy(bool) & m[f"t{i}_o"].to_numpy(bool)
    sat, op, rs = m["sat"], m["opened"], m["resolved"]
    lo = sat - pd.Timedelta(days=14)
    rec = share & (op < sat) & ((op >= lo) | ((rs >= lo) & (rs < sat)) | ((op < lo) & (rs.isna() | (rs >= sat))))
    T["repeat"] = T["tk"].isin(set(m.loc[rec, "tk"])).to_numpy()
    # all tickets of the 8 issues on the same PC in the same Saturday window (for the repeat-caller view of A3)
    del m, O

    # ---------------------------------------------------------------- exclusive group, first match: a no row > b new > c not a device fault > d repeat > rest
    g = np.full(len(T), 4)
    for k, mk in ((3, T["repeat"].to_numpy() & T["has_row"].to_numpy()), (2, T["nondev"].to_numpy()), (1, T["new"].to_numpy()), (0, ~T["has_row"].to_numpy())):
        g[mk] = k
    T["group"] = [C.GROUPS[i] for i in g]

    # ---------------------------------------------------------------- compare with the stored Windows validation attributes of improve_v1 (part 1)
    A = pd.read_pickle(C.ATTR_PKL)
    S = T[(T["block"] == "validation") & (T["cls"] == "Windows")].merge(A[["tk", "has_row", "new", "nondevice", "repeat", "group"]].rename(columns=lambda c: c if c == "tk" else "old_" + c), on="tk", how="inner")
    check("Windows validation tickets found in the stored attribute table", len(S), int((T["cls"].eq("Windows") & T["block"].eq("validation")).sum()), "improve_v1 part 1 attributes")
    for nm, o in (("has_row", "old_has_row"), ("new", "old_new"), ("nondev", "old_nondevice"), ("repeat", "old_repeat")):
        check(f"stored attribute {nm}: tickets where this run differs", int((S[nm].to_numpy(bool) != S[o].to_numpy(bool)).sum()), 0, "per ticket, Windows validation")
    old_g = S["old_group"].str[:1].map({"a": 0, "b": 1, "c": 2, "d": 3, "e": 4, "f": 4}).to_numpy()
    new_g = S["group"].map({s: i for i, s in enumerate(C.GROUPS)}).to_numpy()
    check("stored first-match group (e and f merged): tickets where this run differs", int((old_g != new_g).sum()), 0, "Windows validation")
    del A, S

    # ---------------------------------------------------------------- text-side fields of the weekly ticket files (joined on PC key and opened time, as in MAC_CHECK_V1 s1)
    con = C.connect()
    files = C.files_for(["data/store/tickets_refresh_vpn1/2026-W*.parquet"], 5, 37)
    need = "number, opened_at, short_description, category, subcategory, u_ci_class_name, contact_type, u_opened_from, u_record_producer, close_code, u_resolution_type, assignment_group, caller_id, cmdb_ci, u_serial_number"
    con.execute(f"CREATE TEMP TABLE wk AS SELECT number, try_cast(opened_at AS TIMESTAMP) AS opened, short_description, category, subcategory, u_ci_class_name, contact_type, u_opened_from, u_record_producer, "
                f"close_code, u_resolution_type, assignment_group, caller_id, cmdb_ci, u_serial_number FROM (SELECT {need}, row_number() OVER (PARTITION BY number ORDER BY filename DESC) AS rn "
                f"FROM read_parquet({files}, union_by_name=true, filename=true) WHERE opened_at < '{C.TICKET_CUTOFF}') WHERE rn = 1")
    con.execute(f"CREATE TEMP TABLE lk AS SELECT number, pc_key_fleet AS pc, link_fleet FROM read_parquet('{C.LINKS}') WHERE pc_key_fleet IS NOT NULL")
    con.execute("CREATE TEMP TABLE tx AS SELECT lk.pc, wk.opened, lk.link_fleet, wk.short_description, wk.category, wk.subcategory, wk.u_ci_class_name, wk.contact_type, wk.u_opened_from, wk.u_record_producer, "
                "wk.close_code, wk.u_resolution_type, wk.assignment_group, wk.caller_id, wk.cmdb_ci, wk.u_serial_number, count(*) OVER (PARTITION BY lk.pc, wk.opened) AS n_same FROM wk JOIN lk USING (number)")
    mine = T[["tk", "pc", "opened"]].copy()
    con.register("mine_df", mine)
    X = con.execute("SELECT m.tk, x.link_fleet, x.short_description, x.category, x.subcategory, x.u_ci_class_name, x.contact_type, x.u_opened_from, x.u_record_producer, x.close_code AS close_code_t, "
                    "x.u_resolution_type, x.assignment_group, x.caller_id, x.cmdb_ci, x.u_serial_number, x.n_same FROM mine_df m LEFT JOIN tx x ON x.pc = m.pc AND x.opened = m.opened").df()
    X = X.drop_duplicates("tk")
    C.log(f"tickets with a weekly-file row: {int(X['n_same'].notna().sum()):,} of {len(X):,}; shared PC and opened time: {int((X['n_same'] > 1).sum())}")
    T = T.merge(X, on="tk", how="left")
    T["text_ok"] = T["n_same"].eq(1)
    # an ambiguous (PC, opened) pair is not used for any text-side table
    for c in ["link_fleet", "short_description", "category", "subcategory", "u_ci_class_name", "contact_type", "u_opened_from", "u_record_producer", "close_code_t", "u_resolution_type", "assignment_group", "caller_id", "cmdb_ci", "u_serial_number"]:
        T.loc[~T["text_ok"], c] = None
    info("tickets joined to exactly one weekly-file row", int(T["text_ok"].sum()), f"of {len(T)}; the others share PC and opened time with another ticket or have no row")
    for cl in ("Mac", "Windows"):
        mm = T["cls"] == cl
        info(f"{cl}: tickets without a text row", int((mm & ~T["text_ok"]).sum()), f"of {int(mm.sum())}")

    # ---------------------------------------------------------------- issue rules: the project's rule file, then the sub-rules (title keywords, category / subcategory part)
    R = load_rules_module()
    cat = T["category"].fillna("").astype(str)
    sub = T["subcategory"].fillna("").astype(str)
    ci = T["u_ci_class_name"].fillna("").astype(str)
    ttl = T["short_description"].fillna("").astype(str).str.lower()
    rules = R.build(cat, sub, ci, ttl)
    byname = {r[0]: r[3].to_numpy() for r in rules}
    has = lambda *w: ttl.str.contains(R._rx(*w), regex=True).to_numpy()
    c = lambda x: (cat == x).to_numpy()
    s_ = lambda x: (sub == x).to_numpy()
    cat_in = lambda xs: cat.isin(xs).to_numpy()
    SUB = {
        "Slow / unresponsive": [("title: slow", has("slow")), ("title: unresponsive", has("unresponsive")), ("title: performance", has("performance")), ("title: lenta / lento (whole word)", has("lenta!", "lento!")),
                                ("subcategory Performance in Hardware / Application / End user equipment", s_("Performance") & cat_in(["Hardware", "Application", "End user equipment"]))],
        "Freezing / hanging": [("title: freez", has("freez")), ("title: froze", has("froze")), ("title: hang", has("hang")), ("title: not responding", has("not responding"))],
        "Crash / blue screen / restart": [("title: crash", has("crash")), ("title: blue screen / bsod", has("blue screen", "bsod")), ("title: restart", has("restart")), ("title: reboot", has("reboot"))],
        "Boot / power": [("title: boot", has("boot")), ("title: power on / powering on", has("power on", "powering on")), ("title: not turning on / won't start", has("not turning on", "won.t start")),
                         ("title: power supply", has("power supply")), ("title: power (whole word)", has("power!"))],
        "Disk space / storage": [("title: disk", has("disk")), ("title: storage", has("storage")), ("title: espacio", has("espacio")), ("title: low space", has("low space")),
                                 ("subcategory Capacity in Hardware / End user equipment", s_("Capacity") & cat_in(["Hardware", "End user equipment"]))],
        "Driver reinstall": [("title: driver", has("driver"))],
        "Wi-Fi": [("title: wifi / wi-fi", has("wifi", "wi-fi")), ("title: wireless", has("wireless"))],
        "Battery / charger": [("title: battery", has("battery")), ("title: charger", has("charger")), ("title: bateria", has("bateria", "batería"))],
    }
    ok = T["text_ok"].to_numpy()
    names, ruleinfo = [], []
    for ti, issue in enumerate(C.TARGETS):
        orr = np.zeros(len(T), bool)
        for j, (lab_, arr) in enumerate(SUB[issue]):
            col = f"r{ti}_{j}"
            T[col] = arr & ok
            orr |= arr
            ruleinfo.append({"col": col, "issue_index": ti, "issue": issue, "rule": lab_})
        T[f"rule_any_{ti}"] = byname[issue] & ok
        # the sub-rules together must be the project's rule, and the rule must equal the issue flag stored in P
        check(f"{issue}: sub-rules together differ from the rule file", int((orr[ok] != byname[issue][ok]).sum()), 0)
        check(f"{issue}: rule file differs from the flag t{ti} of P", int((byname[issue][ok] != T.loc[ok, f"t{ti}"].to_numpy(bool)).sum()), 0, "tickets with a weekly-file row")
    (C.TMP / "rule_info.json").write_text(json.dumps(ruleinfo, indent=1))

    # ---------------------------------------------------------------- derived flags for A3 (identifiers become flags or hashed integers)
    T["caller_h"] = pd.util.hash_pandas_object(T["caller_id"].fillna("").astype(str), index=False).to_numpy().astype("uint64").view("int64")
    T.loc[T["caller_id"].isna() | T["caller_id"].fillna("").astype(str).str.strip().eq(""), "caller_h"] = 0
    host_s = T["pc"].map(reg["host"]).fillna("").astype(str).str.lower().str.split(".").str[0]
    ci_s = T["cmdb_ci"].fillna("").astype(str).str.strip().str.lower().str.split(".").str[0]
    T["ci_state"] = np.where(~T["text_ok"], "no text row", np.where(ci_s.eq(""), "no CI named", np.where(ci_s.eq(host_s), "CI names the linked PC", "CI names another host")))
    sers = T["pc"].map(reg["serials"])
    sn = T["u_serial_number"].fillna("").astype(str).str.strip().str.lower()
    in_ser = [bool(s) and isinstance(v, (list, np.ndarray)) and (s in {str(x).lower() for x in v}) for s, v in zip(sn, sers)]
    T["serial_state"] = np.where(~T["text_ok"], "no text row", np.where(sn.eq(""), "no serial named", np.where(in_ser, "serial matches the linked PC", "serial names another device")))

    keep = ["pc", "cls", "mac_retired", "block", "wk", "sat", "opened", "resolved", "hours", "prim", "n_issues"] + [f"t{i}" for i in range(K)] + \
           ["has_row", "fs", "new", "class_known", "ft_known", "res_class", "fixtype", "nondev_class", "nondev_type", "nondev", "repeat", "group", "text_ok", "link_fleet", "category", "subcategory", "u_ci_class_name",
            "contact_type", "u_opened_from", "u_record_producer", "close_code_t", "u_resolution_type", "assignment_group", "caller_h", "ci_state", "serial_state"] + \
           [r["col"] for r in ruleinfo] + [f"rule_any_{i}" for i in range(K)]
    out = T[keep].reset_index(drop=True)
    out.to_parquet(C.TMP / "tickets8.parquet", index=False)
    C.log(f"tickets8.parquet: {len(out):,} rows, {out.shape[1]} columns; free disk {C.free_text()}")
    C.write_csv(pd.DataFrame(checks), "a0_checks.csv")
    bad = [x for x in checks if x["equal"] is False]
    C.log(f"{sum(1 for x in checks if x['equal'] != '')} checks, {len(bad)} differ; {sum(1 for x in checks if x['equal'] == '')} information lines")


if __name__ == "__main__":
    main()
