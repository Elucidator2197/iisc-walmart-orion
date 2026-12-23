"""ALLPC_EDA_V1, part 3a: issues from the start, all PCs. Applies the issue rules (docs/eda/issues/scripts/issue_rules.py, unchanged) to every P ticket and counts, per PC type:

- every rule (the 8 predicted issues, the 7 left-out device issues, the other hardware-family rules and all non-device rules) with its tickets;
- the ticket classes: device (the 8 / the 7), other hardware-family rule only, not about the PC, no issue;
- for the no-issue tickets and the device tickets: the most common category | subcategory values and the most common dictionary words and word pairs of the title.

Title text is read inside this script only. Words are counted if they are in the system dictionary (lower-case entries) or in a short hardware vocabulary list written below (no PC name,
user name, number or ticket text is written); a word or pair is written only when at least MIN_WORD tickets of the group hold it.
Writes reports/allpc_eda_v1/p3a_*.csv and the scratch table results/allpc_eda_v1/_tmp/p_flags.parquet (flags per P ticket; no text).

Run: .venv/bin/python -I docs/build_log/ALLPC_EDA_V1_scripts/p3_issues.py
"""
import glob
import importlib.util
import os
import re
import sys
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import numpy as np
import pandas as pd

import common as C

MIN_WORD = 25
STOP = set("a an and are as at be but by for from has have i in into is it its me my no not of on or our please so that the their there this to up was we with you your can cannot need new via re also been will would "
           "issue issues problem problems request".split())
KEEP_STOP = {"not", "on", "no", "up"}               # kept inside word pairs (not responding, power on, no power)
# words that matter for devices and are missing from the system dictionary (a fixed list written here, not taken from tickets)
HW_VOCAB = set("trackpad macbook imac macos wifi bsod usb hdmi bluetooth touchscreen touchpad webcam laptop desktop headset vpn ssd bios intune airpods airpod monitor dock docking charger charging "
               "keyboard mouse battery display screen freezing frozen reboot restart rebooting crashing crashed blackscreen unresponsive responding hardware software outlook teams onedrive laptops "
               "monitors printer printers scanner scanners thunderbolt displayport ethernet wireless wlan lan bios firmware drivers driver".split())


def load_rules():
    spec = importlib.util.spec_from_file_location("issue_rules_eda", C.RULES_FILE)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def dictionary() -> set:
    words = set()
    with open("/usr/share/dict/words", encoding="latin-1") as f:
        for w in f:
            w = w.strip()
            if w.isalpha() and w.islower() and len(w) >= 3:
                words.add(w)
    return words | HW_VOCAB


TOK = re.compile(r"[a-z]+")


def known(w: str, vocab: set) -> bool:
    """A dictionary word, or a plain inflection of one (plural, -es, -ing, -ed), since the dictionary lists base forms."""
    if w in vocab:
        return True
    if len(w) > 4:
        if w.endswith("s") and w[:-1] in vocab:
            return True
        if w.endswith("es") and w[:-2] in vocab:
            return True
        if w.endswith("ing") and (w[:-3] in vocab or w[:-3] + "e" in vocab or (len(w) > 5 and w[-4] == w[-5] and w[:-4] in vocab)):
            return True
        if w.endswith("ed") and (w[:-2] in vocab or w[:-1] in vocab or (len(w) > 5 and w[-3] == w[-4] and w[:-3] in vocab)):
            return True
    return False


def tokens(title: str, vocab: set) -> list:
    return [w for w in TOK.findall(title) if known(w, vocab) or w in KEEP_STOP or w in STOP]


def top_words(titles: pd.Series, vocab: set, label: dict) -> list:
    """Unigram and pair counts: number of tickets holding the word / pair (once per ticket), written when >= MIN_WORD."""
    uni, pair = Counter(), Counter()
    for s in titles:
        z = tokens(s, vocab)
        uni.update({w for w in z if w not in STOP})
        pair.update({(a, b) for a, b in zip(z, z[1:]) if (a not in STOP or a in KEEP_STOP) and (b not in STOP or b in KEEP_STOP) and not (a in STOP and b in STOP)})
    rows = [{**label, "kind": "word", "value": w, "tickets": n} for w, n in uni.most_common(400) if n >= MIN_WORD]
    rows += [{**label, "kind": "word pair", "value": f"{a} {b}", "tickets": n} for (a, b), n in pair.most_common(400) if n >= MIN_WORD]
    return rows


def main() -> None:
    C.guard("start p3a")
    tt = pd.read_parquet(C.TMP / "tk_tied.parquet")
    P = tt[tt["in_p"]].reset_index(drop=True)
    C.log(f"P tickets: {len(P):,}")
    need = set(P["number"])
    cols = ["number", "category", "subcategory", "u_ci_class_name", "short_description", "close_code"]
    parts = []
    for f in sorted(glob.glob(str(C.TICKETS / "2026-W*.parquet"))):
        x = pd.read_parquet(f, columns=cols)
        parts.append(x[x["number"].isin(need)])
    X = pd.concat(parts, ignore_index=True)
    P = P.merge(X, on="number", how="left")
    assert len(P) == len(tt[tt["in_p"]])
    cat = P["category"].fillna("").astype(str)
    sub = P["subcategory"].fillna("").astype(str)
    ci = P["u_ci_class_name"].fillna("").astype(str)
    title = P["short_description"].fillna("").astype(str).str.lower()
    mod = load_rules()
    rules = mod.build(cat, sub, ci, title)
    M = pd.DataFrame({r[0]: r[3].to_numpy() for r in rules})
    fam = {r[0]: r[1] for r in rules}
    txt = {r[0]: r[2] for r in rules}
    C.log(f"{M.shape[1]} rules; tickets fitting no rule: {int((M.sum(axis=1) == 0).sum()):,}")
    # same flags as the stored P.parquet (checked on the 15 device issues)
    Pq = pd.read_parquet(C.POP_P)
    Pq["opened"] = pd.to_datetime(Pq["opened"])
    chk = P[["pc", "opened"]].copy()
    for i, n in enumerate(C.TARGETS):
        chk[f"t{i}"] = M[n].to_numpy()
    for i, n in enumerate(C.EXCLUDED):
        chk[f"x{i}"] = M[n].to_numpy()
    fl = [f"t{i}" for i in range(8)] + [f"x{i}" for i in range(7)]
    mm = chk.groupby(["pc", "opened"])[fl].sum().astype(int).reset_index().merge(Pq.groupby(["pc", "opened"])[fl].sum().astype(int).reset_index(), on=["pc", "opened"], suffixes=("", "_P"))
    same = all((mm[f] == mm[f + "_P"]).all() for f in fl)
    C.log(f"device-issue flags equal to P.parquet: {same} ({len(mm):,} (PC, opened) groups)")
    assert same
    out = P[["number", "pc", "ptype", "grp", "block", "wk", "opened", "resolved", "h", "category", "subcategory", "u_ci_class_name", "close_code"]].copy()
    for n in M.columns:
        out["r::" + n] = M[n].to_numpy()
    out.to_parquet(C.TMP / "p_flags.parquet", index=False)

    # ------------------------------------------------------------------ rule table: tickets per rule and PC type (whole period) and per block
    groups = {"ALL PCs": P["ptype"].isin(C.WORK), **{p: P["ptype"] == p for p in C.WORK + C.OTHER_TYPES}}
    other_hw = [n for n in M.columns if fam[n] == "Hardware" and n not in C.DEVICE15]
    rows = []
    for n in M.columns:
        role = "predicted (8)" if n in C.TARGETS else "left out (7)" if n in C.EXCLUDED else "other hardware-family rule" if n in other_hw else "not about the PC"
        r = {"issue": n, "family": fam[n], "role": role, "rule": txt[n]}
        for g, gm in groups.items():
            r[f"tickets {g}"] = int((M[n].to_numpy() & gm.to_numpy()).sum())
        rows.append(r)
    R = pd.DataFrame(rows).sort_values("tickets ALL PCs", ascending=False)
    C.write_csv(R, "p3a_rules_by_type.csv")
    rb = []
    for n in M.columns:
        for g, gm in groups.items():
            for b in C.BLOCKS:
                m = M[n].to_numpy() & gm.to_numpy() & (P["block"] == b).to_numpy()
                rb.append({"issue": n, "ptype": g, "block": b, "tickets": int(m.sum())})
    C.write_csv(pd.DataFrame(rb), "p3a_rules_by_type_and_block.csv")

    # ------------------------------------------------------------------ ticket classes
    d15 = M[C.DEVICE15].any(axis=1).to_numpy()
    d8 = M[C.TARGETS].any(axis=1).to_numpy()
    d7 = M[C.EXCLUDED].any(axis=1).to_numpy()
    ohw = M[other_hw].any(axis=1).to_numpy()
    anyr = M.any(axis=1).to_numpy()
    cls = np.select([d8, d7 & ~d8, ohw & ~d15, anyr & ~d15 & ~ohw, ~anyr], ["device: one of the 8 predicted issues", "device: one of the 7 left-out issues only", "other hardware-family rule only",
                                                                            "not about the PC (other rules only)", "fits no issue"], default="?")
    rows = []
    for g, gm in groups.items():
        for b in C.BLOCKS + ["whole period"]:
            bm = (P["block"] == b).to_numpy() if b in C.BLOCKS else np.ones(len(P), bool)
            m = gm.to_numpy() & bm
            n = int(m.sum())
            for c in ["device: one of the 8 predicted issues", "device: one of the 7 left-out issues only", "other hardware-family rule only", "not about the PC (other rules only)", "fits no issue"]:
                k = int((m & (cls == c)).sum())
                rows.append({"ptype": g, "block": b, "ticket_class": c, "tickets": k, "share_of_P_of_type": round(k / n, 4) if n else np.nan})
            rows.append({"ptype": g, "block": b, "ticket_class": "all P tickets", "tickets": n, "share_of_P_of_type": 1.0})
    C.write_csv(pd.DataFrame(rows), "p3a_ticket_classes_by_type.csv")

    # ------------------------------------------------------------------ category | subcategory and words for the no-issue and the device tickets
    vocab = dictionary()
    C.log(f"dictionary words: {len(vocab):,}")
    cs = (cat.replace("", "(empty)") + " | " + sub.replace("", "(empty)")).to_numpy()
    sets = {"fits no issue": cls == "fits no issue", "device (the 15)": d15, "other hardware-family rule only": cls == "other hardware-family rule only"}
    wrows, crows = [], []
    for sname, sm in sets.items():
        for g, gm in groups.items():
            if g in ("no profile",):
                continue
            m = sm & gm.to_numpy()
            if m.sum() == 0:
                continue
            vc = pd.Series(cs[m]).value_counts()
            for v, n in vc.items():
                if n >= MIN_WORD:
                    crows.append({"set": sname, "ptype": g, "category | subcategory": v, "tickets": int(n), "share_of_set": round(n / int(m.sum()), 4), "set_size": int(m.sum())})
            wrows += top_words(title[m], vocab, {"set": sname, "ptype": g, "set_size": int(m.sum())})
        C.log(f"words done for {sname}")
    C.write_csv(pd.DataFrame(crows), "p3a_categories_no_issue_and_device.csv")
    C.write_csv(pd.DataFrame(wrows), "p3a_words_no_issue_and_device.csv")
    C.log(f"free disk {C.free_text()}")


if __name__ == "__main__":
    main()
