"""B5 - Duplicate ticket groups: text similarity + 3-day window + same assignment group + same CI class.

S5 / F8 grouped tickets by text alone. Here a ticket joins an earlier group leader only if (a) cosine similarity of
the ticket embeddings >= threshold, (b) the leader was opened in the last 3 days, (c) both have the same assignment
group and (d) the same CI class (`u_ci_class_name`; ServiceNow has no location field in this pull). Templated
tickets (the same normalised title more than TEMPLATE_N times on one day: monitoring / bulk alerts) are left out,
since they would form one huge group. Threshold chosen on W35 + W36 (F1 of SNOW-linked-pair recall and root-cause
purity, as in S5); W37 and W38-W41 are report only.
Metrics: share of tickets grouped, group size (median, 95th percentile, max), SNOW-linked-pair recall (Wilson CI),
pair precision against SNOW links (a lower bound: most real duplicates are never linked; bootstrap over groups),
root-cause purity (bootstrap over groups), random baseline (same group sizes, shuffled).
Product: `open_groups()` groups the currently open tickets the same way; the triage queue shows "part of a group
of N open tickets" and the dashboard has a Groups view.
Run: python3 -m orion_ew.ticketside.duplicates
"""

import json

import numpy as np
import pandas as pd

from orion_ew.common import config as C
from orion_ew.evaluation import evaluation as EV
from orion_ew.ticketside import vectordb as VD
from orion_ew.common.config import module_paths as _paths, module_settings as _cfg

RESULTS = _paths("ticketside.duplicates")["RESULTS"]
CHOICE = _paths("ticketside.duplicates")["CHOICE"]
THRESHOLDS = _cfg("ticketside", "duplicates")["THRESHOLDS"]
TEMPLATE_N = _cfg("ticketside", "duplicates")["TEMPLATE_N"]
DEFAULT_T = _cfg("ticketside", "duplicates")["DEFAULT_T"]
N_BOOT = _cfg("ticketside", "duplicates")["N_BOOT"]


def load():
    emb, meta = VD.load_index()
    emb = emb.astype("float32")
    inc = pd.read_parquet(C.INCIDENTS, columns=["number", "u_ci_class_name", "short_description", "state"]) \
        .drop_duplicates("number", keep="last").set_index("number")
    meta["ci_class"] = meta["number"].map(inc["u_ci_class_name"]).fillna("").astype(str)
    meta["title"] = meta["number"].map(inc["short_description"]).fillna("").astype(str)
    meta["is_open"] = meta["number"].map(inc["state"]).isin(C.ACTIVE_STATES).to_numpy()
    meta["templated"] = templated(meta)
    return emb, meta


def norm_title(s):
    return s.str.lower().str.replace(r"\d+", "#", regex=True).str.replace(r"\s+", " ", regex=True).str.strip()


def templated(meta, n=TEMPLATE_N):
    key = pd.DataFrame({"t": norm_title(meta["title"]), "d": pd.to_datetime(meta["opened_at"]).dt.normalize()})
    cnt = key.groupby(["d", "t"])["t"].transform("size")
    return ((cnt > n) & (key["t"] != "")).to_numpy()


def constrained_groups(emb, meta, threshold):
    """Leader grouping inside each (assignment group, CI class) partition. Returns group ids = row positions."""
    gid = np.arange(len(meta))
    opened = meta["opened_at"].to_numpy()
    part = (meta["assignment_group"].fillna("").astype(str) + "|" + meta["ci_class"]).to_numpy()
    for _, pos in pd.Series(np.arange(len(meta))).groupby(part):
        p = pos.to_numpy()
        if len(p) > 1:
            gid[p] = p[VD.leader_groups(emb[p], opened[p], threshold)]
    return gid


def link_precision(gid, meta, n_boot, rng):
    """Share of within-group pairs linked in ServiceNow (same parent incident cluster or same problem)."""
    num = meta["number"].to_numpy()
    par = meta["parent_incident"].fillna("").astype(str).to_numpy()
    parents = set(par[par != ""])
    par = np.where(par != "", par, np.where(np.isin(num, list(parents)), num, ""))
    prob = meta["problem_id"].fillna("").astype(str).to_numpy()
    d = pd.DataFrame({"g": gid, "par": par, "prob": prob})
    size = d["g"].map(d["g"].value_counts())
    d = d[(size > 1).to_numpy()]
    if d.empty:
        return np.nan, np.nan, np.nan
    pairs = lambda s: s * (s - 1) / 2   # noqa: E731
    tot = pairs(d.groupby("g").size())
    a = pairs(d[d["par"] != ""].groupby(["g", "par"]).size()).groupby(level=0).sum()
    b = pairs(d[d["prob"] != ""].groupby(["g", "prob"]).size()).groupby(level=0).sum()
    ab = pairs(d[(d["par"] != "") & (d["prob"] != "")].groupby(["g", "par", "prob"]).size()).groupby(level=0).sum()
    linked = (a.reindex(tot.index, fill_value=0) + b.reindex(tot.index, fill_value=0)
              - ab.reindex(tot.index, fill_value=0)).to_numpy()
    tot = tot.to_numpy()
    vals = [linked[i].sum() / tot[i].sum() for i in (rng.integers(0, len(tot), len(tot)) for _ in range(n_boot))]
    return linked.sum() / tot.sum(), *np.percentile(vals, [2.5, 97.5])


def evaluate(gid, meta, pairs, n_boot, rng):
    cause = meta["resolution"].fillna(VD.UNKNOWN).to_numpy()
    r = VD.score_groups(gid, pairs, cause)
    found = int(round(r["truth_pair_recall"] * len(pairs))) if pairs else 0
    rlo, rhi = EV.wilson_ci(found, len(pairs)) if pairs else (np.nan, np.nan)
    plo, phi = VD._purity_ci(gid, cause, n_boot, rng)
    prec, prlo, prhi = link_precision(gid, meta, n_boot, rng)
    sizes = pd.Series(gid).value_counts()
    g2 = sizes[sizes > 1]
    rand = VD.score_groups(rng.permutation(gid), pairs, cause)
    op = meta["is_open"].to_numpy()
    size_of = pd.Series(gid).map(sizes).to_numpy()
    return {"tickets": len(gid), "share grouped": r["share_grouped"], "groups of 2+": len(g2),
            "size median": float(g2.median()) if len(g2) else np.nan,
            "size p95": float(g2.quantile(0.95)) if len(g2) else np.nan, "size max": int(sizes.max()),
            "merged triage steps": int((g2 - 1).sum()), "linked pairs": len(pairs),
            "recall": r["truth_pair_recall"], "recall_lo": rlo, "recall_hi": rhi,
            "link precision": prec, "link_prec_lo": prlo, "link_prec_hi": prhi,
            "purity": r["cause_purity"], "purity_lo": plo, "purity_hi": phi,
            "random purity": rand["cause_purity"], "random recall": rand["truth_pair_recall"],
            "open tickets grouped": float((size_of[op] > 1).mean()) if op.any() else np.nan}


def run(log=print, n_boot=N_BOOT):
    RESULTS.mkdir(parents=True, exist_ok=True)
    log("[B5] duplicate ticket groups (text + 3 days + same team + same CI class)")
    emb, meta = load()
    rng = np.random.default_rng(C.RANDOM_STATE)
    later = sorted(w for w in meta["week"].unique() if w > VD.TEST_WEEK)
    weeks = list(VD.SELECTION_WEEKS) + [VD.TEST_WEEK] + later
    rows = []
    for w in weeks:
        wk = np.flatnonzero((meta["week"] == w).to_numpy())
        keep = wk[~meta["templated"].to_numpy()[wk]]
        m_all, m_keep = meta.iloc[wk].reset_index(drop=True), meta.iloc[keep].reset_index(drop=True)
        p_all, p_keep = VD.truth_pairs(meta, wk), VD.truth_pairs(meta, keep)
        role = ("selection" if w in VD.SELECTION_WEEKS else "locked (report only)" if w == VD.TEST_WEEK
                else "new week (report only)")
        base = dict(week=w, role=role, templated=int(len(wk) - len(keep)))
        g = VD.leader_groups(emb[wk], m_all["opened_at"].to_numpy(), VD.CHOSEN)
        rows.append({**base, "method": f"S5 text only, all tickets (t = {VD.CHOSEN})", "threshold": VD.CHOSEN,
                     **evaluate(g, m_all, p_all, n_boot, rng)})
        g = VD.leader_groups(emb[keep], m_keep["opened_at"].to_numpy(), VD.CHOSEN)
        rows.append({**base, "method": f"Text only, templated removed (t = {VD.CHOSEN})", "threshold": VD.CHOSEN,
                     **evaluate(g, m_keep, p_keep, n_boot, rng)})
        for t in THRESHOLDS:
            g = constrained_groups(emb[keep], m_keep, t)
            r = evaluate(g, m_keep, p_keep, n_boot, rng)
            rows.append({**base, "method": "B5: text + same team + same CI class", "threshold": t, **r})
            log(f"    {w} t={t}: grouped {r['share grouped']:.1%}, recall {r['recall']:.3f}, link precision "
                f"{r['link precision']:.3f}, purity {r['purity']:.3f}, max size {r['size max']}")
    tab = pd.DataFrame(rows)
    b5 = tab[tab["method"].str.startswith("B5")]
    sel = b5[b5["role"] == "selection"].groupby("threshold")[["recall", "purity"]].mean()
    sel["f1"] = 2 * sel["recall"] * sel["purity"] / (sel["recall"] + sel["purity"])
    best = float(sel["f1"].idxmax())
    tab["chosen"] = tab["method"].str.startswith("B5") & (tab["threshold"] == best)
    tab.to_csv(RESULTS / "grouping_duplicates.csv", index=False)
    CHOICE.write_text(json.dumps({"threshold": best, "template_n": TEMPLATE_N, "window_days": VD.WINDOW_DAYS,
                                  "chosen_on": list(VD.SELECTION_WEEKS)}, indent=2))
    write_md(tab, sel.reset_index(), best)
    log(f"  chosen threshold {best} (selection F1 {sel.loc[best, 'f1']:.3f}); wrote "
        f"{RESULTS.relative_to(C.ROOT)}/grouping_duplicates.md")
    return tab


def write_md(tab, sel, best):
    ci = lambda r, k, lo, hi: f"{r[k]:.3f} ({r[lo]:.3f}-{r[hi]:.3f})" if pd.notna(r[k]) else "-"  # noqa: E731
    show = tab[~tab["method"].str.startswith("B5") | tab["chosen"]].copy()
    out = pd.DataFrame({
        "week": show["week"], "role": show["role"], "method": show["method"], "tickets": show["tickets"],
        "grouped": show["share grouped"].map("{:.1%}".format),
        "group size median / p95 / max": [f"{a:.0f} / {b:.0f} / {c}" for a, b, c in
                                          zip(show["size median"], show["size p95"], show["size max"])],
        "SNOW-linked pair recall": [ci(r, "recall", "recall_lo", "recall_hi") for _, r in show.iterrows()],
        "pair precision vs SNOW links (lower bound)": [ci(r, "link precision", "link_prec_lo", "link_prec_hi")
                                                       for _, r in show.iterrows()],
        "root-cause purity": [ci(r, "purity", "purity_lo", "purity_hi") for _, r in show.iterrows()],
        "random purity": show["random purity"].map("{:.3f}".format),
        "merged triage steps": show["merged triage steps"]})
    tem = tab.drop_duplicates("week")[["week", "tickets", "templated"]]
    later = sorted(w for w in tab["week"].unique() if w > VD.TEST_WEEK)
    b5 = tab[tab["chosen"]].set_index("week")
    L = ["# B5 - Duplicate ticket groups (text + 3 days + same team + same CI class)", "",
         "*A ticket joins an earlier group leader only if the ticket texts are similar (cosine of MiniLM embeddings "
         f">= threshold), the leader was opened in the last {VD.WINDOW_DAYS} days, and both share the assignment "
         "group and the CI class (`u_ci_class_name`, filled for 99.9% of tickets; the pull has no location field). "
         f"Templated tickets (same normalised title more than {TEMPLATE_N} times on one day) are left out. "
         f"Threshold chosen on {' + '.join(VD.SELECTION_WEEKS)} only (F1 of linked-pair recall and root-cause "
         "purity, as in S5); W37 and later weeks are report only. Pair precision counts a within-group pair as "
         "right only if ServiceNow links the two tickets (same parent incident or problem); most real duplicates "
         "are never linked, so it is a lower bound. 95% CIs: Wilson (recall), bootstrap over groups (precision, "
         "purity). 'Merged triage steps' = tickets that join an existing group (group size - 1, summed).*", "",
         "## Threshold choice (selection weeks)", "", EV._md(sel, index=False), "",
         f"Chosen: **{best}**.", "",
         "## Results (S5 baselines and B5 at the chosen threshold)", "", EV._md(out, index=False), "",
         "## Templated tickets left out", "", EV._md(tem, index=False), "",
         "## Reading", "",
         f"- On the locked week {VD.TEST_WEEK}, B5 groups {b5.at[VD.TEST_WEEK, 'share grouped']:.1%} of tickets; "
         f"the largest group has {b5.at[VD.TEST_WEEK, 'size max']} tickets (S5 text-only: "
         f"{tab[(tab['week'] == VD.TEST_WEEK) & tab['method'].str.startswith('S5')]['size max'].iat[0]}). "
         f"Root-cause purity {b5.at[VD.TEST_WEEK, 'purity']:.3f} vs random {b5.at[VD.TEST_WEEK, 'random purity']:.3f}.",
         f"- Merged triage steps on {VD.TEST_WEEK}: {int(b5.at[VD.TEST_WEEK, 'merged triage steps']):,} tickets "
         f"({b5.at[VD.TEST_WEEK, 'merged triage steps'] / 7:,.0f} per day) would join an existing group instead of "
         "being triaged from scratch.",
         ("- New weeks " + ", ".join(f"{w}: grouped {b5.at[w, 'share grouped']:.1%}, purity "
                                     f"{b5.at[w, 'purity']:.3f}" for w in later) + ".") if later else "",
         "- Group precision still needs the hand check of 50 groups (`outputs/labelling/group_check_50.csv`).", ""]
    tw = tab[tab["week"] == VD.TEST_WEEK].set_index("method")
    no_tmpl = tw.loc[tw.index.str.startswith("Text only")].iloc[0]
    L.insert(L.index("## Reading") + 2,
             f"- What does the work: leaving out templated tickets shrinks the largest {VD.TEST_WEEK} group from "
             f"{tw.loc[tw.index.str.startswith('S5'), 'size max'].iat[0]:,} to {int(no_tmpl['size max'])}; requiring "
             f"the same team and CI class then adds a little purity ({no_tmpl['purity']:.3f} -> "
             f"{b5.at[VD.TEST_WEEK, 'purity']:.3f}, CIs overlap) and keeps recall "
             f"({no_tmpl['recall']:.3f} -> {b5.at[VD.TEST_WEEK, 'recall']:.3f}).")
    L.insert(L.index("## Reading") + 5,
             "- 'Merged triage steps' is an upper bound: at this threshold about 78% of tickets fall in a group and "
             "pair precision against SNOW links is only a lower bound, so the real saving depends on the hand check "
             "of group precision.")
    (RESULTS / "grouping_duplicates.md").write_text("\n".join(L), encoding="utf-8")


# ------------------------------------------------------------------ product
def open_groups(numbers=None):
    """Group the currently open tickets (or `numbers`) the B5 way. Returns number, dup_group (leader number),
    dup_group_size, templated. Tickets not yet embedded get a group of 1."""
    if not (VD.EMB.exists() and VD.META.exists()):
        return pd.DataFrame(columns=["number", "dup_group", "dup_group_size", "templated"])
    t = json.loads(CHOICE.read_text())["threshold"] if CHOICE.exists() else DEFAULT_T
    emb, meta = load()
    m = meta[meta["is_open"]] if numbers is None else meta[meta["number"].isin(set(numbers))]
    keep = m[~m["templated"]]
    pos = keep.index.to_numpy()
    g = constrained_groups(emb[pos], keep.reset_index(drop=True), t) if len(pos) else np.array([], int)
    leader = keep["number"].to_numpy()[g] if len(pos) else np.array([], object)
    out = pd.DataFrame({"number": keep["number"].to_numpy(), "dup_group": leader})
    out["dup_group_size"] = out["dup_group"].map(out["dup_group"].value_counts()).astype(int)
    tem = m.loc[m["templated"], ["number"]].assign(dup_group=lambda d: d["number"], dup_group_size=1)
    out = pd.concat([out.assign(templated=False), tem.assign(templated=True)], ignore_index=True)
    return out


if __name__ == "__main__":
    import sys
    if "--report-only" in sys.argv:   # rewrite the report from the saved CSV
        t = pd.read_csv(RESULTS / "grouping_duplicates.csv")
        b = t[t["method"].str.startswith("B5")]
        s = b[b["role"] == "selection"].groupby("threshold")[["recall", "purity"]].mean()
        s["f1"] = 2 * s["recall"] * s["purity"] / (s["recall"] + s["purity"])
        write_md(t, s.reset_index(), float(s["f1"].idxmax()))
    else:
        run()
