"""Step 2: funnel to population P and the problem-describing columns.
P = tickets tied to a PC by ticket_links, minus tickets whose rules point at different PCs (script 01), where the PC has an
Orion reading (fleet telemetry) on a day before the ticket's opened day.
Writes docs/eda/issues/T1_funnel.csv, T1b_funnel_by_week.csv, T2a_problem_columns.csv, C1_funnel.png and <scratch>/P.parquet
(ticket numbers + PC keys, kept outside docs/).
Run from the project root: python3 -I docs/eda/issues/scripts/02_funnel_and_population.py <scratch_dir>"""
import glob, os, sys
import numpy as np, pandas as pd
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt

SCR = sys.argv[1]; OUT = "docs/eda/issues/"
FILES = sorted(glob.glob("data/store/tickets/2026-W*.parquet"))
KEEP = ["number", "opened_at", "resolved_at", "category", "subcategory", "u_ci_class_name", "close_code", "short_description"]
# columns that could describe the problem (profile on all tickets; share empty counted over every weekly file)
PROFILE = ["category", "subcategory", "u_ci_class_name", "close_code", "short_description", "description", "close_notes", "assignment_group",
           "affected_application", "u_resolution_type", "contact_type", "cause", "u_possible_root_cause", "u_workaround", "business_service", "u_record_producer"]
USED = {"category": "yes: issue rules", "subcategory": "yes: issue rules", "u_ci_class_name": "yes: issue rules", "short_description": "yes: issue rules (title words)",
        "close_code": "no: only reported next to each issue (it is filled when the ticket closes, not a description of the problem)"}

tk = pd.read_parquet(os.path.join(SCR, "ticket_pc.parquet"))
parts, empt, nrow = [], {c: 0 for c in PROFILE}, 0
for f in FILES:
    x = pd.read_parquet(f, columns=list(dict.fromkeys(KEEP + PROFILE)))
    nrow += len(x)
    for c in PROFILE:
        empt[c] += int((x[c].isna() | (x[c].astype(str).str.strip() == "")).sum())
    parts.append(x[KEEP])
t = pd.concat(parts, ignore_index=True); del parts
t = t.merge(tk, on="number", how="left")
t["opened"] = pd.to_datetime(t["opened_at"], errors="coerce"); t["resolved"] = pd.to_datetime(t["resolved_at"], errors="coerce")

# first Orion reading per PC
first = None
for f in sorted(glob.glob("data/store/fleet/telemetry/*.parquet")):
    g = pd.read_parquet(f, columns=["pc_key", "date"]).groupby("pc_key")["date"].min()
    first = g if first is None else pd.concat([first, g]).groupby(level=0).min()
t["s1_all"] = True
t["s2_tied"] = t["pc"].notna()
t["s3_noconf"] = t["s2_tied"] & ~t["conflict"].fillna(False)
t["s4_P"] = t["s3_noconf"] & (t["pc"].map(first) < t["opened"].dt.normalize())
steps = [("s1_all", "all tickets", ""), ("s2_tied", "tied to a PC", "ticket_links gives no PC (no rule matched, or a serial / name matches several machines)"),
         ("s3_noconf", "conflicts removed", "two rules that fire point at different PCs"),
         ("s4_P", "PC has an Orion reading before the ticket (= P)", "no fleet telemetry reading for the PC on any day before the opened day (PC not in telemetry, or first reading later)")]
rows, prev = [], None
total = len(t)
for k, name, why in steps:
    n = int(t[k].sum())
    rows.append(dict(step=name, tickets_left=n, removed=(prev - n) if prev is not None else 0, pct_of_previous_step=100 * n / prev if prev else 100.0, pct_of_all=100 * n / total, reason=why))
    prev = n
pd.DataFrame(rows).to_csv(OUT + "T1_funnel.csv", index=False)
t["wk"] = t["opened"].dt.isocalendar().week.astype("Int64")
w = t.groupby("wk")[[k for k, _, _ in steps]].sum().astype(int)
w.columns = ["all_tickets", "tied_to_a_PC", "after_conflicts_removed", "P"]
w["pct_tied"] = 100 * w["tied_to_a_PC"] / w["all_tickets"]; w["pct_P_of_all"] = 100 * w["P"] / w["all_tickets"]
w["removed_conflicts"] = w["tied_to_a_PC"] - w["after_conflicts_removed"]; w["removed_no_reading"] = w["after_conflicts_removed"] - w["P"]
w.insert(0, "week", ["2026-W%02d" % k for k in w.index]); w.to_csv(OUT + "T1b_funnel_by_week.csv", index=False)

# problem-describing columns
prof = []
for c in PROFILE:
    s = t[c] if c in t.columns else None
    P = t[t["s4_P"]]
    if c in KEEP:
        dP, e0, d0 = P[c].nunique(), (t[c].isna() | (t[c].astype(str).str.strip() == "")).mean(), t[c].nunique()
        eP = (P[c].isna() | (P[c].astype(str).str.strip() == "")).mean()
    else:
        dP, d0, eP, e0 = np.nan, np.nan, np.nan, empt[c] / nrow
    prof.append(dict(column=c, free_text=c in ("short_description", "description", "close_notes", "cause", "u_workaround", "u_possible_root_cause"), share_empty_P=eP, distinct_P=dP,
                     share_empty_all_tickets=e0, distinct_all_tickets=d0, used=USED.get(c, "no")))
pd.DataFrame(prof).to_csv(OUT + "T2a_problem_columns.csv", index=False)

t[t["s4_P"]][KEEP + ["pc", "wk", "opened", "resolved"]].drop(columns=["opened_at", "resolved_at"]).to_parquet(os.path.join(SCR, "P.parquet"), index=False)

# funnel chart
fig, ax = plt.subplots(figsize=(9, 3.8)); d = pd.DataFrame(rows)
ax.barh(d["step"][::-1], d["tickets_left"][::-1], color="#4c78a8"); ax.set_xscale("log")
for i, v in enumerate(d["tickets_left"][::-1]): ax.text(v, i, f" {v:,}", va="center", fontsize=9)
ax.set_xlabel("tickets (log scale)"); ax.set_title("Funnel to population P"); ax.spines[["top", "right"]].set_visible(False)
ax.set_xlim(1e4, 2e7); fig.tight_layout(); fig.savefig(OUT + "C1_funnel.png", dpi=160); plt.close(fig)
print(pd.DataFrame(rows).round(2).to_string())
