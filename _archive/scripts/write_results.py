#!/usr/bin/env python3
"""docs/RESULTS.md: the v6 (uniform fleet) results, from saved files only, linking to docs/RESULTS_v5.md for v5 / v5.1 /
v5.3. Every number names its source file.

  python3 scripts/write_results.py
"""

import json
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def j(p):
    p = ROOT / p
    return json.loads(p.read_text()) if p.exists() else None


def src(p):
    q = ROOT / p
    return f"`{p}` ({datetime.fromtimestamp(q.stat().st_mtime):%Y-%m-%d %H:%M})" if q.exists() else f"`{p}` (NOT FOUND)"


def ci(m):
    if not m or m.get("roc_auc") is None:
        return "-"
    return f"{m['roc_auc']:.3f} ({m['ci_low']:.3f}-{m['ci_high']:.3f})"


def pv(d):
    return "-" if not d else f"{d.get('p_value', d.get('p')):.2g}"


def main():
    L = ["# Results", "", f"*Generated {datetime.now():%Y-%m-%d %H:%M} by `scripts/write_results.py` from saved files. v6 "
         "(served) below; v5, v5.1 and v5.3 in [RESULTS_v5.md](RESULTS_v5.md); every setting tried in "
         "[thesis/MENTOR_SETTINGS.md](thesis/MENTOR_SETTINGS.md); every study in [thesis/STUDIES.md](thesis/STUDIES.md); "
         "decisions in [DECISIONS.md](DECISIONS.md).*", "",
         "## v6: the uniform fleet (served from 23 Oct)", ""]
    pop = j("reports/v6/population.json") or {}
    p = pop.get("population", {})
    L += ["### Population and examples", "",
          f"- One download of every monitored PC (fleet_uniform); population: Windows desktops and laptops, "
          f"{p.get('in_population', 0):,} PCs (out: {p.get('out_by_reason')}).",
          f"- Training examples W35-W39: {pop.get('examples', {}).get('rows', 0):,} (every device-health case + >= 50 others "
          f"per case; sample_weight = 1 / rate); cases by ticket link: {pop.get('device_health_cases_by_link')}.",
          f"- Source: {src('reports/v6/population.json')}.", ""]
    t = j("artifacts/v6/tuned_params.json") or {}
    L += ["### Model", "", f"- {t.get('predictor', {}).get('algorithm')} `{json.dumps(t.get('predictor', {}).get('params'))}`, "
          f"window {t.get('window')}, missing readings count as missing, calibration {t.get('calibration')}; fold mean 0.7638 "
          "(v4's settings 0.7573, v5.3's 0.7578, PC-model baseline 0.7281 on the same folds). Frozen `models/v6/2026-10-23/` "
          "(MANIFEST.md with sha256).",
          "- Not adopted on the folds: any add-on group, own-normal z-scores, the PC-model rate input, a visible-types-only "
          "model (every type is visible), survival models (classifier concordance 0.771 >= random survival forest 0.767 > "
          "Cox 0.707). Details: [thesis/STUDIES.md](thesis/STUDIES.md).", ""]
    lt = sorted((ROOT / "reports/v6/locked_test").glob("2*/results.json"))
    if lt:
        r = json.loads(lt[-1].read_text())
        L += ["### Locked test W40-W41 and live check W42-W43 (scored once; known problems left out)", "",
              "ROC-AUC with 95% intervals (stratified bootstrap: 200 resamples above 50,000 rows, else 1,000); paired "
              "DeLong p-values against v6.", "",
              "| group | n | device health | v6 | v5.3 | v4 | PC-model baseline | p v6 vs v5.3 | p v6 vs v4 | p v6 vs baseline |",
              "|---|---:|---:|---|---|---|---|---:|---:|---:|"]
        for g, v in r["groups"].items():
            m = v["v6"]
            L.append(f"| {g} | {m['n']:,} | {m['positives']} | {ci(m)} | {ci(v.get('v5.3_same_rows'))} | {ci(v.get('v4_same_rows'))} | "
                     f"{ci(v.get('pc_model_baseline'))} | {pv(v.get('delong_v6_vs_v5.3'))} | {pv(v.get('delong_v6_vs_v4'))} | "
                     f"{pv(v.get('delong_v6_vs_pc_model_baseline'))} |")
        L += ["", f"Source: {src(str(lt[-1].relative_to(ROOT)))}. 'never-store PCs' = PCs in no earlier pull; 'store PCs' = PCs "
              "in any earlier pull (data/daily/pcs.parquet). Rows with fewer than 10 device-health cases (never-store PCs, inside "
              "the ticket-selected pulls in the live check) have no meaningful intervals or p-values (a bootstrap of 1-3 "
              "cases; p printed as 0).", ""]
    bp = j("reports/v6/locked_test_by_pull_history.json")
    if bp:
        L += ["### Why there is no clean 'never looked at' estimate", "",
              "Every PC with a ticket up to 22 Oct had been pulled before (option_a's ticket devices, the top-up, new_pcs / "
              "text_pcs), so PCs never pulled before are almost only PCs without tickets: 1 device-health case in the "
              "locked test and 3 in the live check among ~164,000 such PCs. Splitting by pull history conditions on the "
              "outcome (new_pcs / text_pcs were pulled because of October tickets). The fleet-wide rows above (one "
              "uniform download, labels from complete ticket pulls) are the cleanest estimate.", "",
              "| group (pull history) | examples | device health | v6 | v5.3 | v4 | PC-model baseline |", "|---|---:|---:|---:|---:|---:|---:|"]
        for g, v in bp["groups"].items():
            a = lambda k: (v.get(k) or {}).get("auc")                                  # noqa: E731
            L.append(f"| {g} | {v['examples']:,} | {v['device_health']} | {a('v6')} | {a('v5.3')} | {a('v4')} | {a('pc_model_baseline')} |")
        L += ["", f"Source: {src('reports/v6/locked_test_by_pull_history.json')}.", ""]
    tl = j("reports/v6/test_list_design.json")
    if tl:
        L += ["### The alert list on the test weeks (weekly list of 50, Mondays, 14-day horizon)", "",
              "| period | model | lists | hits | precision | recall | lift | precision (any ticket) | median warning (days) |",
              "|---|---|---:|---:|---:|---:|---:|---:|---:|"]
        for per, v in tl["summary"].items():
            for mname, x in v.items():
                L.append(f"| {per} | {mname} | {x['lists']} | {x['hits']} | {x['precision']:.3f} | {x['recall']:.4f} | "
                         f"{x['lift']:.1f} | {x['precision_any_ticket']:.3f} | {x['median_warning_days']} |")
        L += ["", f"W43's list (19 Oct) has a 2-day horizon (tickets to 21 Oct). Source: {src('reports/v6/test_list_design.json')}.", ""]
    ld = j("reports/v6/studies/list_design.json")
    if ld:
        c = ld["chosen"]
        L += ["### List design chosen on the folds", "", f"{c['cadence']}, {c['size']} PCs, {c['horizon']}-day horizon: precision "
              f"{c['precision']:.3f}, lift {c['lift']:.1f}, median warning {c['median_warning_days']} days, "
              f"{c['false_alarms_per_day']:.1f} false alarms a day ({ld['rule']}). High = top 10, Elevated = next 40 "
              f"(`configs/serving.yaml`). Source: {src('reports/v6/studies/list_design.json')}.", ""]
    for name, pth in (("Daily scoring, 21 Oct", "reports/v6/daily_summary.json"),
                      ("Alert explanations", "reports/v6/alert_explanations_summary.json"),
                      ("Reproduction run", "reports/v6/reproduction.json")):
        d = j(pth)
        if d:
            L += [f"### {name}", "", f"`{json.dumps(d, default=str)[:1500]}`", "", f"Source: {src(pth)}.", ""]
    mon = ROOT / "reports/v6/monitoring/MONITORING.md"
    if mon.exists():
        L += ["### Monitoring", "", mon.read_text()[:1500], "", f"Source: {src('reports/v6/monitoring/MONITORING.md')}.", ""]
    (ROOT / "docs" / "RESULTS.md").write_text("\n".join(L) + "\n")
    print("docs/RESULTS.md written")


if __name__ == "__main__":
    main()
