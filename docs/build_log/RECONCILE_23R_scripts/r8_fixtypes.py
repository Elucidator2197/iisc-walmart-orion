"""23-R: the 50 Ward fix-type groups as a table (generic names, category, training-week notes, top issue) and the share of the most common type per issue on three populations."""
import json, os, sys
sys.path.insert(0, "src"); os.environ["EW_MIXED_CONTEST"] = "mixed_v2"
from pathlib import Path
import numpy as np, pandas as pd
from ew.dashboard import build_cache as BC, settings as S
from ew.frame_v3b import settings as FS, tickets as TK
from ew.kg import settings as KS
OUT = Path("reports/reconcile_23r"); K = 8; R = Path("results/compare_v1")
SHORT = S.SHORT
lab = pd.read_csv("results/kg_v2/fixtypes/labels.csv").sort_values("fixtype")
GENERIC = ["FT01", "FT17", "FT42", "FT44", "FT47", "FT48", "FT07", "FT49", "FT50"]
NOTE_ONLY = ["FT02", "FT33", "FT39", "FT06", "FT38", "FT32", "FT35", "FT12", "FT21"]
NAMES = {  # generic names written for this table: no note text, no language names
 "FT01": "Single closing word", "FT02": "Short note, no fix described (disk)", "FT03": "Licence or access request fixed", "FT04": "Browser cache or stuck task cleared",
 "FT05": "Training module or service cleanup", "FT06": "Templated 'problem resolved' note", "FT07": "Survey-feedback template", "FT08": "Boot or input-device check",
 "FT09": "Registry or control value set", "FT10": "Disk storage increased", "FT11": "Peripheral or group setting changed", "FT12": "Duplicate ticket confirmation",
 "FT13": "Charging or power-button procedure", "FT14": "Password or login steps", "FT15": "Accessibility feature pack ready", "FT16": "Disk cleanup for performance",
 "FT17": "Caller closed ticket", "FT18": "Web or setting reset", "FT19": "Camera or meeting-app driver", "FT20": "Application launch or version fix",
 "FT21": "Templated follow-up note (charger)", "FT22": "Office licence or storage account", "FT23": "Headset or audio device", "FT24": "Account lock or password category",
 "FT25": "Accessibility feature reinstalled", "FT26": "Monitor or cable reconnected", "FT27": "Recovery key or login", "FT28": "Mail or meeting licence",
 "FT29": "Printer driver or printing", "FT30": "Proxy or policy login", "FT31": "Faulty charger or cable replaced", "FT32": "Templated 'worked, resolved' note",
 "FT33": "Short note, no fix described (monitor or drive)", "FT34": "Disconnected task, voice response", "FT35": "Training-course progress note", "FT36": "Optimisation or cleanup checker",
 "FT37": "Application freezing, login fix", "FT38": "Temporary-fix team note", "FT39": "Very short note, no fix described", "FT40": "Configuration change and restart (memory)",
 "FT41": "Browser proxy prompt", "FT42": "Parent ticket closed", "FT43": "Registry path change (temporary)", "FT44": "Closure wording ('provided')",
 "FT45": "Computer replacement note", "FT46": "Registry export or backup", "FT47": "Contact wording (customer)", "FT48": "Second single closing word", "FT49": "Survey template (technician)", "FT50": "Survey template (feedback)"}
P, order = BC.load_population()
kgt = pd.read_parquet(BC.KG_TICKETS, columns=["tk", "pc", "opened", "resolved", "any_target"] + [f"t{i}" for i in range(K)])
asg = pd.read_parquet(BC.KG_ASSIGN, columns=["tk", "fixtype"])
t = kgt[kgt.any_target].merge(asg, on="tk", how="left")
t["opened"] = pd.to_datetime(t["opened"])
FLg = t[[f"t{i}" for i in range(K)]].to_numpy(bool); t["first"] = BC.first_issue(FLg, order)
t["code"] = t["fixtype"].map(lambda x: lab.set_index("fixtype")["name"].get(int(x)) if pd.notna(x) else None)
tr = t[(t.opened >= "2026-05-30") & (t.opened < "2026-08-08")]
va = t[(t.opened >= "2026-08-08") & (t.opened < "2026-09-12")]
# --- table of the 50 groups
rows = []
for _, r in lab.iterrows():
    c = r["name"]; a = tr[tr.code == c]
    ti = a["first"].value_counts()
    carry = [(SHORT[i], int(a[f"t{i}"].sum())) for i in range(K)]
    top = max(carry, key=lambda x: x[1])
    rows.append(dict(id=c, generic_name=NAMES[c], category=("dropped (generic)" if c in GENERIC else "note-only (kept, not a fix)" if c in NOTE_ONLY else "real fix"),
                     notes_used_to_form_groups_training_weeks=int(r["training_tickets"]), all_assigned_notes_W05_W36=int(r["all_tickets_with_a_note"]), training_week_tickets_of_the_8_issues_with_this_type=int(len(a)),
                     top_issue_first_issue=(SHORT[int(ti.index[0])] if len(ti) else ""), top_issue_share=float(ti.iloc[0] / len(a)) if len(a) else np.nan,
                     top_issue_carrying=top[0] if top[1] else "", top_issue_carrying_share=float(top[1] / len(a)) if len(a) else np.nan))
T = pd.DataFrame(rows); T.to_csv(OUT / "fix_types_50_groups.csv", index=False)
print(T.category.value_counts().to_string()); print(T.groupby("category")[["notes_used_to_form_groups_training_weeks", "all_assigned_notes_W05_W36", "training_week_tickets_of_the_8_issues_with_this_type"]].sum().to_string())
# --- shares of the most common type per issue
pairs_known = None
ref = np.load(R / "kg" / "reference.npz", allow_pickle=True)
Pp = FS.load_population(); ordr = TK.train_order(Pp); bva = TK.block_tickets(Pp, "validation", ordr)
fl = bva[[f"t{i}" for i in range(K)]].to_numpy(bool); ti_, ii_ = np.nonzero(fl)
t0_ = pd.read_parquet(KS.sub("tickets") / "tickets.parquet", columns=["tk", "pc", "any_target"]); okpc = set(t0_.pc[t0_.any_target]); keep = np.array([p_ in okpc for p_ in bva["pc"].to_numpy()[ti_]]); ti_, ii_ = ti_[keep], ii_[keep]
pr = pd.DataFrame({"issue": ii_, "prim": bva["prim"].to_numpy()[ti_], "tf": ref["pair_true_fixtype"]}); pr = pr[(pr.issue == pr.prim) & (pr.tf > -2)]
c41 = [c for c in lab["name"] if c not in GENERIC]
pr["code"] = [c41[x] if x >= 0 else None for x in pr.tf]
out = []
def share(df, issue, pop, codecol="code", carrying=False):
    d = df[df[f"t{issue}"].astype(bool)] if carrying else df[df["first"] == issue]
    d = d[d[codecol].notna()]
    vc = d[codecol].value_counts()
    sp = d[codecol].isin(["FT02", "FT33", "FT39"]).sum()
    out.append(dict(population=pop, issue=SHORT[issue], tickets_with_type=len(d), top_type=vc.index[0] if len(vc) else "", top_count=int(vc.iloc[0]) if len(vc) else 0, top_share=float(vc.iloc[0] / len(d)) if len(d) else np.nan,
                    second=vc.index[1] if len(vc) > 1 else "", second_share=float(vc.iloc[1] / len(d)) if len(vc) > 1 else np.nan, share_FT02_FT33_FT39=float(sp / len(d)) if len(d) else np.nan))
pr["first"] = pr["issue"]
for i in (4, 5, 7):
    share(pr, i, "(a) validation, the 970 tickets with a known 41-type label, first issue")
for nm, df, cc in (("(b1) training-week notes W22-W31, 50 types, first issue", tr, "code"), ("(b2) training-week notes W22-W31, 41 kept types (generic dropped), first issue", tr.assign(c41=tr.code.where(~tr.code.isin(GENERIC))), "c41"),
                   ("(c) training + validation W22-W36, 41 kept types, first issue", pd.concat([tr, va]).assign(c41=lambda d: d.code.where(~d.code.isin(GENERIC))), "c41"),
                   ("(d) validation tickets with any type (50 types), first issue", va, "code")):
    for i in (4, 5, 7):
        share(df, i, nm, cc)
for nm, df, cc in (("(b3) training-week notes W22-W31, 41 kept types, tickets CARRYING the issue", tr.assign(c41=tr.code.where(~tr.code.isin(GENERIC))), "c41"), ("(b4) training-week notes W22-W31, 50 types, tickets CARRYING the issue", tr, "code")):
    for i in (4, 5, 7):
        share(df, i, nm, cc, True)
O = pd.DataFrame(out); O.to_csv(OUT / "fix_type_top_share_per_issue.csv", index=False)
pd.set_option("display.width", 250); pd.set_option("display.max_colwidth", 80); print(O.round(3).to_string())
# --- Model A (tower) Driver tickets across fix types, validation
reg = BC.registry(pd.read_parquet(BC.UNIVERSE)["pc_key"].to_numpy())
top_model = pd.read_csv("reports/examiner_21q/q8_top_models_driver.csv")["model"].iloc[0]
t["model"] = reg["model"].reindex(t["pc"]).to_numpy()
vd = t[(t.opened >= "2026-08-08") & (t.opened < "2026-09-12") & t["t5"].astype(bool) & (t.model == top_model)]
vc = vd.code.fillna("no note / no type").value_counts()
tt = pd.DataFrame({"fix_type": vc.index, "generic_name": [NAMES.get(c, "") for c in vc.index], "tickets": vc.values}); tt["share"] = tt.tickets / tt.tickets.sum()
tt.to_csv(OUT / "modelA_driver_validation_by_fix_type.csv", index=False); print(len(vd), tt.head(8).to_string())
