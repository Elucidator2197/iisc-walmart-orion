"""24-I item 1: the ticket sets behind '12,332 resolved before the test weeks (9,905 with a usable fix type)' and 'the week-15 graph holds 12,304 past tickets (9,880 with a fix type)'.
Saved tables only: results/kg_v1/tickets/tickets.parquet (hashed ticket keys, no text), results/kg_v1/vectors/vector_index_full.parquet (tickets with a text vector), results/kg_v2/fixtypes/{assignments.parquet,labels.csv},
reports/compare_v1/kg_generic_types_dropped.csv. Only counts are written."""
import os
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]; os.chdir(ROOT)
import numpy as np, pandas as pd
OUT = ROOT / "reports" / "i_24i"; OUT.mkdir(exist_ok=True)
t = pd.read_parquet("results/kg_v1/tickets/tickets.parquet")
vi = pd.read_parquet("results/kg_v1/vectors/vector_index_full.parquet")
a = pd.read_parquet("results/kg_v2/fixtypes/assignments.parquet")
lab = pd.read_csv("results/kg_v2/fixtypes/labels.csv")
drop = pd.read_csv("reports/compare_v1/kg_generic_types_dropped.csv")
dropped_names = [x for x in drop["fix_type"] if x.startswith("FT")]
print(lab.columns.tolist()[:6], len(lab), dropped_names)
name_of = dict(zip(lab["fixtype"], lab["name"]))
t["resolved"] = pd.to_datetime(t["resolved"]); t["opened"] = pd.to_datetime(t["opened"])
n = len(t)
tgt = t["any_target"].to_numpy(bool)
has_vec = np.zeros(n, bool); has_vec[vi["row"].to_numpy()] = True
res = t["resolved"].notna().to_numpy()
fix = np.full(n, None, dtype=object); fix[a["row"].to_numpy()] = [name_of[int(x)] for x in a["fixtype"]]
has_note_type = np.array([x is not None for x in fix])
usable = np.array([x is not None and x not in dropped_names for x in fix])
print(f"table rows {n}; any_target {tgt.sum()}; opened range {t['opened'].min()} .. {t['opened'].max()}; resolved range {t['resolved'].min()} .. {t['resolved'].max()}")
# the PC link: every ticket has a pc key in the table
has_pc = t["pc"].notna().to_numpy()
def row(name, m, rule):
    return dict(set=name, rule=rule, tickets=int(m.sum()), with_text_vector=int((m & has_vec).sum()), with_a_fix_type_of_the_50=int((m & has_note_type).sum()), with_a_usable_fix_type_41=int((m & usable).sum()),
                share_usable=float((m & usable).sum() / max(m.sum(), 1)), with_pc_key=int((m & has_pc).sum()))
cut7 = pd.Timestamp("2026-09-07"); cut5 = pd.Timestamp("2026-09-05"); cut29 = pd.Timestamp("2026-08-29"); cut6 = pd.Timestamp("2026-09-06")
R = []
R.append(row("A: thesis 12,332 (tickets of the 8 issues resolved before 7 Sep)", tgt & res & (t["resolved"] < cut7).to_numpy(), "any of the 8 issues, resolved < 2026-09-07 00:00, opened < 2026-09-07, any PC of population P"))
R.append(row("B: week-15 graph 12,304 (past tickets of Saturday 5 Sep)", tgt & res & has_vec & (t["resolved"] < cut5).to_numpy(), "any of the 8 issues, has a text vector, resolved < 2026-09-05 00:00 (the day before the Saturday is the last full day)"))
R.append(row("B': same without the text-vector condition", tgt & res & (t["resolved"] < cut5).to_numpy(), "resolved < 2026-09-05 00:00"))
R.append(row("A and not B (in A, not in the graph)", tgt & res & (t["resolved"] < cut7).to_numpy() & ~(tgt & res & has_vec & (t["resolved"] < cut5).to_numpy()), "difference of the two sets"))
# tickets resolved in week 15, several readings of 'week 15'
w15 = {"resolved 5 Sep 00:00 - 6 Sep 23:59 (after the graph cut, before the 7 Sep cut)": (cut5, cut7),
       "resolved 29 Aug 00:00 - 4 Sep 23:59 (the 7 days before the week-15 Saturday)": (cut29, cut5),
       "resolved Mon 31 Aug - Sun 6 Sep (ISO week 36)": (pd.Timestamp("2026-08-31"), cut7)}
for k, (lo, hi) in w15.items():
    m = tgt & res & (t["resolved"] >= lo).to_numpy() & (t["resolved"] < hi).to_numpy()
    R.append(row("week-15 resolutions: " + k, m, f"resolved in [{lo.date()}, {hi.date()})"))
# per day of 29 Aug - 6 Sep
for d in pd.date_range("2026-08-29", "2026-09-06"):
    m = tgt & res & (t["resolved"].dt.normalize() == d).to_numpy()
    R.append(dict(set=f"resolved on {d.date()}", rule="calendar day", tickets=int(m.sum()), with_text_vector=int((m & has_vec).sum()), with_a_fix_type_of_the_50=int((m & has_note_type).sum()), with_a_usable_fix_type_41=int((m & usable).sum()), share_usable=np.nan, with_pc_key=int((m & has_pc).sum())))
R = pd.DataFrame(R); R.to_csv(OUT / "item1_ticket_sets.csv", index=False)
pd.set_option("display.width", 260); pd.set_option("display.max_colwidth", 90); print(R.drop(columns=["rule"]).to_string())
# PCs in the graph: GraphC has 10,532 PC nodes = all PCs with a past ticket in any of the five graphs + extras; GraphH 10,240 on 5 Sep
mB = tgt & res & has_vec & (t["resolved"] < cut5).to_numpy()
print("distinct PCs behind B:", t.loc[mB, "pc"].nunique(), " behind A:", t.loc[tgt & res & (t["resolved"] < cut7).to_numpy(), "pc"].nunique())
