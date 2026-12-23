#!/usr/bin/env python3
"""Prompt 11g step 8: ticket-to-PC links beyond the rule in use (full name / short name / serial / text name).

8a  ad_primary_user as a caller link. A ticket's caller (caller_id, lower-case) is matched to the PCs whose Active
    Directory primary user (d3_device_extra.ad_primary_user, the part after the domain backslash) was that caller on a day
    in the ticket's ISO week or the week before (rule by design: the week of the ticket and the one before cover a PC
    that was not online on the ticket's day; no later day is used); linked when exactly one PC matches (the uniqueness
    rule of every other link). Precision: on tickets already linked by full name / short name / serial, the share where
    the caller link names the same PC (Wilson 95% interval). Then R1 trained with and without the caller links for the
    tickets the rule in use leaves unlinked (seeds 0, 1, 2; scored on R1's validation rows; paired bootstrap interval of
    the seed-averaged gain): kept only if the interval excludes 0.
8b  site links. A PC's site: its default gateways (d3_device_extra.network_gateway, IPv4 only; '[no results]' and IPv6
    link-local dropped) in the ticket's week or the week before; a gateway's site: the department (u_department_id) of
    the name-linked tickets of the PCs on it, when one department has at least `min_n` of them and at least `share` of
    all. The country of custom_tags (market_us / mexico / canada / centralamerica ...) must agree with the department's
    country suffix where both are known. A ticket with no PC under the rule in use is site-linked when its department maps
    to exactly one population PC that week. min_n x share is a grid (1, 2, 3 x 0.5, 0.8, 1.0), each scored by the
    precision on a time hold-out: gateway sites learned from W05-W30 tickets, then W31-W39 name-linked tickets are
    site-linked as if they had no name and compared with their name link. Reported: how many of the unlinked device-health
    tickets each rule links (the 90,912 of Prompt 11f = v5 device-health tickets W23-W39 with no CI and no PC), and
    docs/thesis/hand_check/sitelink_sheet.xlsx with 100 random links of the chosen rule. Not trained on (Prompt HC first).
8c  docs/thesis/hand_check/textlink_sheet.xlsx: 100 random v5 device-health tickets W05-W39 linked by text name only.
Writes runs/2026-10-25_11g/step8_links.json, the links under runs/2026-10-25_11g/links/, results rows.
"""

import json
import sys
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import p11g_common as G  # noqa: E402
import p11g_frame as R  # noqa: E402

STUDY = "11g step 8 links"
SEEDS = (0, 1, 2)
DX = G.FLEET2 / "extra" / "d3_device_extra__device_extra_daily"
LDIR = G.RUN / "links"
LDIR.mkdir(parents=True, exist_ok=True)
HC = ROOT / "docs" / "thesis" / "hand_check"
NAMED = ("full name", "short name", "serial")
COUNTRY = {"market_us": "US", "mexico": "MX", "canada": "CA", "market_ca": "CA", "centralamerica": None}
SRC = "runs/2026-10-25_11g/step8_links.json"


def wilson(k, n, z=1.96):
    if n == 0:
        return [None, None]
    p = k / n
    d = 1 + z * z / n
    c = p + z * z / (2 * n)
    h = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return [float((c - h) / d), float((c + h) / d)]


def iso(ts):
    return R.iso_week(ts)


def prev_week(w):
    y, n = int(w[:4]), int(w[-2:])
    d = pd.Timestamp.fromisocalendar(y, n, 1) - pd.Timedelta(days=7)
    c = d.isocalendar()
    return f"{c[0]}-W{c[1]:02d}"


def tickets():
    t = R.tickets().copy()
    dep = pd.concat([pd.read_parquet(G.TICKETS2 / f"2026-W{w:02d}.parquet", columns=["number", "u_department_id"]) for w in range(5, 40)])
    dep["number"] = dep["number"].astype(str)
    t["dept"] = t["number"].map(dep.drop_duplicates("number").set_index("number")["u_department_id"]).fillna("").astype(str).str.strip().str.upper()
    t["wk"] = iso(t["opened_at"])
    t["caller"] = t["caller_id"].str.strip().str.lower().replace({"none": "", "nan": ""})
    return t


def pc_weeks():
    """pc_key, wk, primary user, gateways (list), country tag - one row per PC-week (latest day of the week).
    Built one week file at a time (bounded memory: the tag strings are long)."""
    con = duckdb.connect(config={"threads": 6, "memory_limit": "4GB", "max_temp_directory_size": "2GB"})
    con.execute(f"SET temp_directory='{ROOT / 'data/fleet/_tmp'}'")
    parts = []
    for fp in sorted(x for x in DX.glob("*.parquet") if x.stem <= "2026-W39"):          # W40-W43 never read
        parts.append(con.execute(f"""
            WITH x AS (SELECT pc_key, date, lower(trim(CAST(ad_primary_user AS VARCHAR))) AS u, CAST(network_gateway AS VARCHAR) AS g,
                              lower(CAST(custom_tags AS VARCHAR)) AS tags
                       FROM read_parquet('{fp}') WHERE pc_key IS NOT NULL AND date < DATE '2026-09-28')
            SELECT pc_key, strftime(date, '%G-W%V') AS wk, arg_max(u, date) AS u, arg_max(g, date) AS g, arg_max(tags, date) AS tags
            FROM x GROUP BY 1, 2""").df())
    con.close()
    d = pd.concat(parts, ignore_index=True)
    d = d.sort_values(["pc_key", "wk"]).drop_duplicates(["pc_key", "wk"], keep="last")   # a week split over two files
    d["user"] = d["u"].fillna("").str.split("\\\\").str[-1].str.strip()
    d["gws"] = d["g"].fillna("").str.split(",").apply(lambda v: sorted({s.strip() for s in v if s.strip().count(".") == 3}))

    def ctry(tags):
        s = {x.strip() for x in str(tags).split(",")}
        c = {COUNTRY[k] for k in COUNTRY if k in s and COUNTRY[k]}
        return c.pop() if len(c) == 1 else ""
    d["country"] = d["tags"].map(ctry)
    return d[["pc_key", "wk", "user", "gws", "country"]]


def two_weeks(t):
    """Ticket rows repeated for the ticket's week and the week before."""
    a = t.assign(look=t["wk"])
    b = t.assign(look=t["wk"].map(prev_week))
    return pd.concat([a, b], ignore_index=True)


def caller_links(t, pw):
    pu = pw[(pw["user"] != "")][["pc_key", "wk", "user"]]
    q = two_weeks(t[t["caller"] != ""][["number", "caller", "wk"]])
    m = q.merge(pu, left_on=["caller", "look"], right_on=["user", "wk"], suffixes=("", "_pc"))
    g = m.groupby("number")["pc_key"].agg(lambda s: sorted(set(s)))
    out = pd.DataFrame({"number": g.index, "cands": g.to_numpy()})
    out["n"] = out["cands"].str.len()
    out["pc_key"] = np.where(out["n"] == 1, out["cands"].str[0], None)
    return out


def gateway_sites(t_named, pwg, min_n, share):
    q = two_weeks(t_named[t_named["dept"] != ""][["number", "pc_key", "dept", "wk"]])
    m = q.merge(pwg, left_on=["pc_key", "look"], right_on=["pc_key", "wk"], suffixes=("", "_pc")).drop_duplicates(["number", "gw"])
    c = m.groupby(["gw", "dept"]).size().rename("n").reset_index()
    tot = c.groupby("gw")["n"].transform("sum")
    c["share"] = c["n"] / tot
    top = c.sort_values("n", ascending=False).drop_duplicates("gw")
    top = top[(top["n"] >= min_n) & (top["share"] >= share)]
    return top.set_index("gw")["dept"]


def site_links(t_free, pwg, sites, pop):
    """Tickets (with dept) -> the population PCs whose gateway's site is the ticket's dept, in its week or the week before."""
    g = pwg[pwg["pc_key"].isin(pop)].copy()
    g["site"] = g["gw"].map(sites)
    g = g.dropna(subset=["site"])
    q = two_weeks(t_free[t_free["dept"] != ""][["number", "dept", "wk"]])
    m = q.merge(g, left_on=["dept", "look"], right_on=["site", "wk"], suffixes=("", "_pc"))
    dc = m["dept"].str.split(".").str[-1]
    m = m[(m["country"] == "") | (dc == m["country"]) | ~dc.isin(["US", "MX", "CA"])]
    gg = m.groupby("number")["pc_key"].agg(lambda s: sorted(set(s)))
    out = pd.DataFrame({"number": gg.index, "cands": gg.to_numpy()})
    out["n"] = out["cands"].str.len()
    out["pc_key"] = np.where(out["n"] == 1, out["cands"].str[0], None)
    return out


def sheet(df, path, cols, note):
    df = df.copy()
    df["hand: is this PC the one with the problem? (yes / no / unsure)"] = ""
    df["hand: notes"] = ""
    with pd.ExcelWriter(path) as xw:
        df[cols + ["hand: is this PC the one with the problem? (yes / no / unsure)", "hand: notes"]].to_excel(xw, sheet_name="links", index=False)
        pd.DataFrame({"about": note}).to_excel(xw, sheet_name="about", index=False)


def train():
    """8a second half: R1 trained with and without the caller links, at the final settings (after steps 3-4)."""
    tm = G.Timer(STUDY + " 8a training")
    res = json.loads((G.RUN / "step8_links.json").read_text())
    a, rows = res["8a"], []
    # train with and without, at the final settings (steps 3-4)
    fs_ = json.loads((G.RUN / "final_settings.json").read_text())
    lb, mc, cfg = fs_["lookback"], fs_["mincov"], fs_["model"]
    f0, x0, _ = R.build_at({}, "R1", lb, mc)
    fc, xc, stc = R.build_at({"extra_links": str(LDIR / "caller_links.parquet")}, "S8a_caller", lb, mc)
    a["frame_with_caller"] = {"rows": int(len(fc)), "device_health": int(fc["label_hw"].sum())}
    for sd in SEEDS:
        for nm, f, x in (("R1", f0, x0), ("with_caller", fc, xc)):
            r = R.run(nm, f, x, ref=(f0, x0), study=STUDY + " 8a", cfg=cfg, seed=sd)
            R.log_variant(r, STUDY + " 8a", "8a caller links in the training labels", nm)
    c = R.paired_ci(STUDY + " 8a", "with_caller", "R1", seeds=SEEDS)
    keep = c["ci95"][0] > 0
    a["train"] = {**c, "better_folds": int(sum(g > 0 for g in c["fold_gains"])), "decision": "keep the caller links" if keep else "leave the caller links out"}
    rows += [G.row(STUDY, "8a R1 trained with caller links vs without (seed-averaged, R1 validation rows)", "with caller links", k, m, v, a["train"]["decision"], SRC)
             for k, m, v in [("mean of 4 folds", "auc_gain", c["mean_gain"]), ("folds better", "count", a["train"]["better_folds"]),
                             ("bootstrap 95% low", "auc_gain", c["ci95"][0]), ("bootstrap 95% high", "auc_gain", c["ci95"][1])]]
    res["8a"] = a
    G.add_rows(rows)
    G.save("step8_links", res)
    tm.done()


def main():
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--part", default="links", choices=["links", "train"])
    if ap.parse_args().part == "train":
        return train()
    tm = G.Timer(STUDY + " links and sheets")
    res, rows = {}, []
    t = tickets()
    reg = R.registry().set_index("pc_key")
    pop = R.population()
    pw = pc_weeks()
    pwg = pw[["pc_key", "wk", "gws", "country"]].explode("gws").dropna(subset=["gws"]).rename(columns={"gws": "gw"})
    dh = t[t["dh_v5"]]
    free = ~t["link"].isin(R.LINKS)
    res["device_extra"] = {"pc_weeks": int(len(pw)), "with_primary_user": int((pw["user"] != "").sum()), "with_gateway": int(pw["gws"].str.len().gt(0).sum()),
                           "weeks": [pw["wk"].min(), pw["wk"].max()]}
    # ---- 8a caller link ----
    tm_a = G.Timer(STUDY + " 8a caller link")
    cl = caller_links(t, pw)
    named = t[t["link"].isin(NAMED)].set_index("number")["pc_key"]
    ev = cl[cl["pc_key"].notna() & cl["number"].isin(named.index)].copy()
    ev["agree"] = ev["pc_key"] == ev["number"].map(named)
    evd = ev[ev["number"].isin(set(dh["number"]))]
    a = {"tickets_with_caller": int((t["caller"] != "").sum()), "caller_matches_a_primary_user": int(len(cl)),
         "unique_pc": int(cl["pc_key"].notna().sum()), "several_pcs": int((cl["n"] > 1).sum()),
         "precision_all_named": {"agree": int(ev["agree"].sum()), "n": int(len(ev)), "share": float(ev["agree"].mean()) if len(ev) else None,
                                 "wilson95": wilson(int(ev["agree"].sum()), len(ev))},
         "precision_device_health_named": {"agree": int(evd["agree"].sum()), "n": int(len(evd)), "share": float(evd["agree"].mean()) if len(evd) else None,
                                           "wilson95": wilson(int(evd["agree"].sum()), len(evd))}}
    new = cl[cl["pc_key"].notna() & cl["number"].isin(set(t.loc[free, "number"]))][["number", "pc_key"]].assign(link="caller (ad_primary_user)")
    a["new_links_all"] = int(len(new))
    a["new_links_device_health"] = int(new["number"].isin(set(dh["number"])).sum())
    a["new_links_device_health_in_population"] = int((new["number"].isin(set(dh["number"])) & new["pc_key"].isin(pop)).sum())
    new.to_parquet(LDIR / "caller_links.parquet", index=False)
    for k in ("precision_all_named", "precision_device_health_named"):
        p = a[k]
        rows += [G.row(STUDY, f"8a caller link (ad_primary_user): {k.replace('_', ' ')}", "agree with the name link", "all W05-W39", "precision", p["share"], "information", SRC),
                 G.row(STUDY, f"8a caller link (ad_primary_user): {k.replace('_', ' ')}", "Wilson 95% low", "all W05-W39", "precision", p["wilson95"][0], "information", SRC),
                 G.row(STUDY, f"8a caller link (ad_primary_user): {k.replace('_', ' ')}", "Wilson 95% high", "all W05-W39", "precision", p["wilson95"][1], "information", SRC),
                 G.row(STUDY, f"8a caller link (ad_primary_user): {k.replace('_', ' ')}", "tickets compared", "all W05-W39", "count", p["n"], "information", SRC)]
    for k in ("new_links_all", "new_links_device_health", "new_links_device_health_in_population"):
        rows.append(G.row(STUDY, "8a caller link (ad_primary_user): tickets it links that the rule in use leaves unlinked", k.replace("_", " "), "W05-W39", "count", a[k], "information", SRC))
    G.log("8a", {k: v for k, v in a.items()})
    res["8a"] = a
    tm_a.done()
    # ---- 8b site links ----
    tm_b = G.Timer(STUDY + " 8b site links")
    b = {"grid": {}}
    tn = t[t["link"].isin(NAMED + ("text name",)) & t["pc_key"].notna()]
    old = tn[tn["wk"] <= "2026-W30"]
    hold = tn[(tn["wk"] >= "2026-W31") & tn["link"].isin(NAMED) & (tn["dept"] != "")]
    free_dh = dh[~dh["link"].isin(R.LINKS)]
    p11f = free_dh[(free_dh["wk"] >= "2026-W23") & free_dh["cmdb_ci"].isin(["", "None", "nan"])]
    b["unlinked_device_health"] = {"W05-W39": int(len(free_dh)), "W23-W39 no CI (Prompt 11f's 90,912)": int(len(p11f)),
                                   "W23-W39 no CI with a department": int((p11f["dept"] != "").sum())}
    for mn in (1, 2, 3):
        for sh in (0.5, 0.8, 1.0):
            k = f"min_n {mn}, share {sh}"
            s_old = gateway_sites(old, pwg, mn, sh)
            ho = site_links(hold, pwg, s_old, pop)
            ho = ho[ho["pc_key"].notna()]
            ag = (ho["pc_key"] == ho["number"].map(hold.set_index("number")["pc_key"]))
            s_all = gateway_sites(tn, pwg, mn, sh)
            sl = site_links(free_dh, pwg, s_all, pop)
            sl11 = sl[sl["number"].isin(set(p11f["number"]))]
            g = {"gateways_with_a_site": int(len(s_all)), "holdout_linked": int(len(ho)), "holdout_agree": int(ag.sum()),
                 "holdout_precision": float(ag.mean()) if len(ho) else None, "holdout_wilson95": wilson(int(ag.sum()), len(ho)),
                 "unlinked_dh_site_matched": int(len(sl)), "unlinked_dh_unique_pc": int(sl["pc_key"].notna().sum()),
                 "p11f_90912_site_matched": int(len(sl11)), "p11f_90912_unique_pc": int(sl11["pc_key"].notna().sum()),
                 "median_pcs_per_site_match": float(sl["n"].median()) if len(sl) else None}
            b["grid"][k] = g
            for m_, v in g.items():
                if not isinstance(v, list):
                    rows.append(G.row(STUDY, "8b site links (gateway site from name-linked tickets, country tag check)", k, "W05-W39 (hold-out W31-W39)", m_, v, "", SRC))
            G.log("8b", k, g)
    # choose: precision >= 0.9 (the text-link bar), Wilson low reported; then the most unique links
    ok = {k: g for k, g in b["grid"].items() if g["holdout_precision"] is not None and g["holdout_precision"] >= 0.9 and g["holdout_linked"] >= 30}
    if ok:
        ch = max(ok, key=lambda k: (ok[k]["unlinked_dh_unique_pc"], ok[k]["holdout_precision"]))
    else:
        ch = max(b["grid"], key=lambda k: (b["grid"][k]["holdout_precision"] or 0))
    b["chosen"] = ch
    b["chosen_reason"] = ("hold-out precision >= 0.90 (the >= 90% bar of the text-name links) on >= 30 hold-out tickets, then the most unique-PC links"
                          if ok else "no setting reaches 0.90 hold-out precision: the most precise is shown for the hand check, flagged")
    mn, sh = int(ch.split(",")[0].split()[-1]), float(ch.split()[-1])
    sl = site_links(free_dh, pwg, gateway_sites(tn, pwg, mn, sh), pop)
    sl = sl[sl["pc_key"].notna()][["number", "pc_key"]].assign(link="site (gateway)")
    sl.to_parquet(LDIR / "site_links.parquet", index=False)
    smp = sl.sample(n=min(100, len(sl)), random_state=11) if len(sl) else sl
    tt = t.set_index("number")
    sd = smp.assign(opened=smp["number"].map(tt["opened_at"]).astype(str), department=smp["number"].map(tt["dept"]),
                    short_description=smp["number"].map(tt["short_description"]), description=smp["number"].map(tt["description"]).str[:1500],
                    cmdb_ci=smp["number"].map(tt["cmdb_ci"]), serial_on_ticket=smp["number"].map(tt["u_serial_number"]),
                    pc_name=smp["pc_key"].map(reg["host"]), pc_model=smp["pc_key"].map(reg["model"]), pc_serials=smp["pc_key"].map(reg["serials"]).astype(str))
    HC.mkdir(parents=True, exist_ok=True)
    sheet(sd, HC / "sitelink_sheet.xlsx", ["number", "opened", "department", "short_description", "description", "cmdb_ci", "serial_on_ticket", "pc_name", "pc_model", "pc_serials"],
          [f"Prompt 11g step 8b: {len(smp)} random site links (seed 11) of rule '{ch}' out of {len(sl)} unlinked v5 device-health tickets W05-W39 linked to exactly one PC.",
           "A ticket's department is matched to the default gateways whose name-linked tickets carry that department; the PC is the only population PC on those gateways that week.",
           "Mark each row: is this PC the one with the problem? The sheet is scored in Prompt HC before any training with site links."])
    b["sheet"] = {"path": "docs/thesis/hand_check/sitelink_sheet.xlsx", "rows": int(len(smp)), "links": int(len(sl)), "seed": 11}
    res["8b"] = b
    tm_b.done()
    # ---- 8c text-link sheet ----
    tm_c = G.Timer(STUDY + " 8c text-link sheet")
    tx = dh[dh["link"] == "text name"]
    smp = tx.sample(n=min(100, len(tx)), random_state=12)
    sd = pd.DataFrame({"number": smp["number"], "opened": smp["opened_at"].astype(str), "short_description": smp["short_description"],
                       "description": smp["description"].str[:1500], "cmdb_ci": smp["cmdb_ci"], "serial_on_ticket": smp["u_serial_number"],
                       "pc_name": smp["pc_key"].map(reg["host"]), "pc_model": smp["pc_key"].map(reg["model"])})
    sheet(sd, HC / "textlink_sheet.xlsx", list(sd.columns),
          [f"Prompt 11g step 8c: {len(smp)} random (seed 12) of the {len(tx)} v5 device-health tickets W05-W39 linked by a PC name in the text only.",
           "Mark each row: is the PC named in the text the one with the problem (not a neighbour, a replacement or a reference)?"])
    res["8c"] = {"path": "docs/thesis/hand_check/textlink_sheet.xlsx", "rows": int(len(smp)), "text_links_device_health": int(len(tx)), "seed": 12}
    rows.append(G.row(STUDY, "8c text-name-only links for the hand check", "random sample, seed 12", "W05-W39", "count", len(smp), "sheet written", SRC))
    tm_c.done()
    G.add_rows(rows)
    G.save("step8_links", res)
    tm.done()


if __name__ == "__main__":
    main()
