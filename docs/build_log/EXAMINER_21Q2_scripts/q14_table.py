"""21-Q2 item 14: every setting study as one table, absolute count of tickets named right (top 3) out of the 1,359 scorable validation tickets of the sampled frame, the model compared with (BASE) and the paired interval.
Reads the saved result.json of improve_v1 (results/improve_v1/variants/*) and of the gap runs of this step (results/examiner_21q2/variants/*)."""
import json
from pathlib import Path
import pandas as pd

V1, V2 = Path("results/improve_v1/variants"), Path("results/examiner_21q2/variants")
STUDIES = [
    ("reading window", "43 days (BASE)", V1 / "BASE"), ("reading window", "28 days, same training weeks", V1 / "window28_same_weeks"), ("reading window", "14 days, same training weeks", V1 / "window14_same_weeks"),
    ("reading window", "28 days + 2 extra training weeks", V1 / "window28_extra_weeks"), ("reading window", "14 days + 4 extra training weeks", V1 / "window14_extra_weeks"),
    ("gap before the Saturday", "1 day (BASE, frame inputs)", V1 / "BASE"), ("gap before the Saturday", "1 day, kernel inputs (control)", V2 / "gap1_kernel"), ("gap before the Saturday", "3 days, kernel inputs", V2 / "gap3"),
    ("healthy rows per case", "20 (BASE)", V1 / "BASE"), ("healthy rows per case", "10", V1 / "s3_healthy_half"), ("healthy rows per case", "40", V1 / "s3_healthy_double"),
    ("calibration", "isotonic on W28-W31 (BASE)", V1 / "BASE"), ("calibration", "none (raw score)", V1 / "cal_none"), ("calibration", "isotonic on W26-W31", V1 / "cal_isotonic_w26_31"), ("calibration", "Platt on W28-W31", V1 / "cal_platt_w28_31"),
    ("training weeks", "10 weeks W22-W31 (BASE)", V1 / "BASE"), ("training weeks", "last 8", V1 / "curve_last8_weeks"), ("training weeks", "last 6", V1 / "curve_last6_weeks"), ("training weeks", "last 4", V1 / "curve_last4_weeks"), ("training weeks", "last 2", V1 / "curve_last2_weeks"),
]
rows = []
for study, opt, d in STUDIES:
    f = d / "result.json"
    if not f.exists():
        rows.append({"study": study, "option": opt, "status": "not run yet"})
        continue
    r = json.loads(f.read_text())
    g = lambda k: r.get(k)
    rows.append({"study": study, "option": opt, "scorable_tickets": int(r["scorable_tickets"]), "named_right_top3": int(r["h3_tickets"]), "top3_lo": r["h3_tickets_lo"], "top3_hi": r["h3_tickets_hi"],
                 "diff_vs_BASE": g("vs_base_h3_tickets_diff") or 0, "diff_lo": g("vs_base_h3_tickets_diff_lo") or 0, "diff_hi": g("vs_base_h3_tickets_diff_hi") or 0,
                 "top1": int(r["h1_tickets"]), "catch_1pct": int(r["c1_tickets"]), "c1_diff": g("vs_base_c1_tickets_diff") or 0, "c1_lo": g("vs_base_c1_tickets_diff_lo") or 0, "c1_hi": g("vs_base_c1_tickets_diff_hi") or 0,
                 "catch_5pct": int(r["c5_tickets"]), "c5_diff": g("vs_base_c5_tickets_diff") or 0, "c5_lo": g("vs_base_c5_tickets_diff_lo") or 0, "c5_hi": g("vs_base_c5_tickets_diff_hi") or 0, "training_rows": r.get("n_train_rows")})
D = pd.DataFrame(rows)
D.to_csv("reports/examiner_21q2/q14_setting_studies.csv", index=False)
pd.set_option("display.width", 250)
print(D.round(0).to_string())
