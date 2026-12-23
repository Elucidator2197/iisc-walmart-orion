#!/usr/bin/env python3
"""Estimate (do not apply) how many more tickets could link to a PC by finding a PC name in the ticket text.

  python3 scripts/estimate_text_links.py [--out runs/<date>_features/text_links.json]

A ticket "names a PC" when its title or description contains, as a whole token, the short name of exactly one usable
PC (registry names of at least 6 characters with a digit, not flagged ambiguous). Precision is estimated on 50 random
tickets that are already linked (by CI name or serial) and whose text names exactly one PC: correct = the named PC is
the linked PC. Linking itself is not changed.
"""

import argparse
import json
import re
import sys
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from orion_ew.common import config as C  # noqa: E402
from orion_ew.data import store as ST  # noqa: E402

TOKEN = re.compile(r"[a-z0-9][a-z0-9-]{4,}[a-z0-9]")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(ROOT / "runs" / f"{date.today():%Y-%m-%d}_features" / "text_links.json"))
    a = ap.parse_args()
    reg = ST.pcs_v5()
    reg = reg[reg["pc_key"].isin(ST.usable_pcs_v5(("main", "fresh")))]
    names = reg.assign(h=reg["host"].str.lower())
    names = names[(names["h"].str.len() >= 6) & names["h"].str.contains(r"\d")]
    one = names.groupby("h")["pc_key"].nunique()
    name2pc = names[names["h"].isin(one[one == 1].index)].drop_duplicates("h").set_index("h")["pc_key"].to_dict()
    t = pd.concat([pd.read_parquet(f, columns=["number", "short_description", "description", "pc_key_v5", "source_week"])
                   for f in sorted(C.TICKETS_STORE.glob("*.parquet"))], ignore_index=True)
    usable = ST.usable_pcs_v5(("main", "fresh"))
    t["linked"] = t["pc_key_v5"].fillna("").isin(usable)
    text = (t["short_description"].fillna("") + " " + t["description"].fillna("")).str.lower()
    found = [sorted({name2pc[w] for w in TOKEN.findall(x) if w in name2pc}) for x in text]
    t["n_named"] = [len(f) for f in found]
    t["named"] = [f[0] if len(f) == 1 else "" for f in found]
    un = t[~t["linked"]]
    lk = t[t["linked"] & (t["n_named"] == 1)]
    sample = lk.sample(n=min(50, len(lk)), random_state=42)
    correct = int((sample["named"] == sample["pc_key_v5"]).sum())
    res = {"tickets": int(len(t)), "linked_now": int(t["linked"].sum()), "unlinked_now": int(len(un)),
           "unlinked_naming_exactly_one_pc": int((un["n_named"] == 1).sum()),
           "unlinked_naming_several_pcs": int((un["n_named"] > 1).sum()),
           "unlinked_naming_one_pc_per_week": un[un["n_named"] == 1].groupby("source_week").size().to_dict(),
           "precision_sample": {"cases": int(len(sample)), "named_pc_is_linked_pc": correct,
                                "precision": round(correct / len(sample), 3) if len(sample) else None},
           "precision_all_linked_with_one_name": round(float((lk["named"] == lk["pc_key_v5"]).mean()), 3) if len(lk) else None,
           "linked_with_one_name": int(len(lk))}
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out).write_text(json.dumps(res, indent=1))
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
