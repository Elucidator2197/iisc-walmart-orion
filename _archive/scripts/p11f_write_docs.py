#!/usr/bin/env python3
"""Prompt 11f: write the documents from the saved results (no number is typed by hand):
  runs/2026-10-24_11f/STUDIES_prompt_11f.md (then scripts/write_studies.py regenerates docs/thesis/STUDIES.md),
  docs/thesis/ASSUMPTIONS.md, the Prompt 11f section of docs/DECISIONS.md, and the results rows of the raw parse stage.
Interpretation text that depends on the results is in NOTES (written after reading them).
"""

import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import p11f_common as P  # noqa: E402

RUN = P.RUN
WEEKS = [f"2026-W{w:02d}" for w in range(23, 40)]


def j(name):
    p = RUN / name
    return json.loads(p.read_text()) if p.exists() else {}


def f4(x):
    return "-" if x is None or (isinstance(x, float) and np.isnan(x)) else f"{x:.4f}"


def sg(x):
    return "-" if x is None else f"{x:+.4f}"


def pw_table(pw, ids, measures, title, weeks=WEEKS, rename=None):
    d = pw[pw["id"].isin(ids) & pw["measure"].isin(measures)]
    t = d.pivot_table(index="week", columns="measure", values="value", aggfunc="first").reindex(weeks)
    t = t[[m for m in measures if m in t.columns]]
    cols = [rename.get(c, c) if rename else c for c in t.columns]
    L = [f"**{title}**", "", "| week | " + " | ".join(cols) + " |", "|---|" + "---:|" * len(cols)]
    for wk, r in t.iterrows():
        L.append(f"| {wk} | " + " | ".join("-" if pd.isna(v) else (f"{v:,.0f}" if float(v).is_integer() else f"{v:.3f}") for v in r) + " |")
    tot = t.sum(numeric_only=True)
    L.append("| **total** | " + " | ".join(f"{v:,.0f}" for v in tot) + " |")
    return L + [""]


def variant_rows(s5, names):
    out = []
    v = s5.get("variants", {})
    cmp = s5.get("comparisons", {})
    for n in names:
        if n not in v:
            continue
        r = v[n]
        folds = r["folds"]
        ref = [fo["ref"]["auc"] for fo in folds if "ref" in fo]
        own = [fo["own"]["auc"] for fo in folds]
        c = next((cc for k, cc in cmp.items() if k.startswith(f"{n} vs ")), None)
        base = next((k.split(" vs ")[1] for k in cmp if k.startswith(f"{n} vs ")), "")
        ci = c["paired_bootstrap"]["ci95"] if c and isinstance(c.get("paired_bootstrap"), dict) else None
        out.append({"name": n, "what": r.get("what", ""), "rows": r["rows"], "dh": r["device_health"],
                    "ref": ref, "own": own, "mean_ref": float(np.mean(ref)) if ref else None,
                    "base": base, "gains": c["gains_ref"] if c else None, "mean_gain": c["mean_gain_ref"] if c else None,
                    "better": c["better_folds_ref"] if c else None, "ci": ci, "decision": c.get("decision", "") if c else "reference",
                    "rule": c.get("rule", "") if c else "", "p50": [fo["ref"]["p_at_100"] for fo in folds if "ref" in fo],
                    "fleet": [fo["ref"]["fleet_p_top_0.5pct"] for fo in folds if "ref" in fo]})
    return out


def table_variants(rows):
    L = ["| variant | what | rows | device health | AUC on R0's validation rows W36 / W37 / W38 / W39 | mean | vs | gain per fold | mean gain | better | bootstrap 95% | mean precision top 100 | own rows AUC W36-W39 | decision |",
         "|---|---|---:|---:|---|---:|---|---|---:|---:|---|---:|---|---|"]
    for r in rows:
        L.append(f"| {r['name']} | {r['what']} | {r['rows']:,} | {r['dh']:,} | {' / '.join(f4(x) for x in r['ref'])} | {f4(r['mean_ref'])} | "
                 f"{r['base']} | {' / '.join(sg(x) for x in r['gains']) if r['gains'] else '-'} | {sg(r['mean_gain'])} | "
                 f"{r['better'] if r['better'] is not None else '-'}/4 | {('[' + ', '.join(f'{x:+.4f}' for x in r['ci']) + ']') if r['ci'] else '-'} | "
                 f"{np.mean(r['p50']):.3f} | {' / '.join(f4(x) for x in r['own'])} | {r['decision']} |")
    return L + [""]


def main():
    tm = P.Timer("11f step 6 documents")
    led = pd.read_csv(RUN / "step1_drop_ledger.csv")
    pw = pd.read_csv(RUN / "step1_drop_per_week.csv")
    raw = pd.read_csv(RUN / "step1_raw_parse.csv")
    s1, s3, s4 = j("step1_drops.json"), j("step3_sources.json"), j("step4_population.json")
    s5, s5c, s5a = j("step5_tests.json"), j("step5_controls.json"), j("addon_recheck/addon_recheck.json")
    s2, ex = j("step2_parameters.json"), j("step1_extra_checks.json")
    fx = j("fix_w34_tickets.json")
    tim = j("timings.json")
    import p11f_notes as NOTES
    allv = {}
    for fp in sorted((RUN / "variants").glob("*.json")):
        v = json.loads(fp.read_text())
        v["what"] = s5.get("variants", {}).get(v["name"], {}).get("what") or NOTES.WHAT.get(v["name"], "")
        allv[v["name"]] = v
    allc = dict(s5.get("comparisons", {}))
    for k, c in s5c.items():
        if k.startswith("K_"):
            allc[f"{k} vs R0"] = {**c, "decision": "control"}
        elif " seed " in k:
            nm, sd = k.split(" seed ")
            allc[f"{nm}_seed{sd} vs R0_seed{sd}"] = {**c, "decision": "control"}
    allc["M_et_90 vs R1"] = {**j("step5_window_vs_r1.json")["M_et_90 vs R1"], "gains_ref": j("step5_window_vs_r1.json")["M_et_90 vs R1"]["fold_gains"],
                             "mean_gain_ref": j("step5_window_vs_r1.json")["M_et_90 vs R1"]["mean_gain"], "better_folds_ref": 3,
                             "paired_bootstrap": j("step5_window_vs_r1.json")["M_et_90 vs R1"], "decision": "information"}
    s5 = {"variants": allv, "comparisons": allc}
    s5c = {}
    # results rows of the raw parse stage (once)
    flag = RUN / ".raw_parse_rows_logged"
    if not flag.exists():
        rows = []
        for r in raw.to_dict("records"):
            for k, v in r.items():
                if k in ("table", "week", "seconds"):
                    continue
                rows.append(P.row("11f step 1 raw parse", f"{r['table']}: {k}", "fleet_uniform raw file", r["week"], "count", v,
                                  "measured", "runs/2026-10-24_11f/step1_raw_parse.csv", pop="every fleet PC (raw rows)"))
        P.add_rows(rows)
        flag.write_text("logged")
    write_studies(led, pw, raw, s1, s2, s3, s4, s5, s5c, s5a, ex, fx, tim, NOTES)
    write_assumptions(led, pw, raw, s1, s2, s3, s4, s5, s5c, s5a, ex, fx, NOTES)
    write_decisions(NOTES)
    subprocess.run([sys.executable, str(ROOT / "scripts/write_studies.py")], cwd=ROOT, check=False)
    tm.done()


def write_studies(led, pw, raw, s1, s2, s3, s4, s5, s5c, s5a, ex, fx, tim, N):
    L = ["## Prompt 11f (24 Oct): every exclusion and untested assumption, in one pass", "", N.SETUP, ""]
    for st in N.STUDIES:
        L += [f"### {st['id']}. {st['title']}", "", f"- **Question.** {st['q']}", f"- **Why.** {st['why']}",
              f"- **Method.** {st['method']}", f"- **Result.** {st['result']}", f"- **Source.** {st['source']}",
              f"- **Decision.** {st['decision']}", f"- **Reason.** {st['reason']}", ""]
        if st.get("variants"):
            L += ["**Every value tried and its scores**", ""] + table_variants(variant_rows(s5, st["variants"]))
        if st.get("extra"):
            L += st["extra"](s1, s3, s4, s5, s5c, s5a, ex, fx, raw, pw) + [""]
    L += ["**Add-on inputs rechecked (fold AUC gains over the 135 inputs, W36 / W37 / W38 / W39)**", "",
          "| inputs | labels | week join | gains | mean | better | decision |", "|---|---|---|---|---:|---:|---|"]
    for k, v in s5a.items():
        if k.startswith("6a_all") or k.startswith("7C_top25"):
            parts = [x.strip() for x in k.split("|")]
            L.append(f"| {parts[0]} | {parts[1] if len(parts) > 1 else ''} | {parts[2] if len(parts) > 2 else 'selection per fold'} | "
                     f"{' / '.join(sg(x) for x in v['gains'])} | {sg(v['mean_gain'])} | {v['better_folds']}/4 | {'kept' if v['kept'] else 'not kept'} |")
    L.append("")
    L += ["**Time per step (Prompt 11f)**", "", "| step | minutes |", "|---|---:|"]
    for k, v in tim.items():
        L.append(f"| {k} | {v['seconds'] / 60:.1f} |")
    (RUN / "STUDIES_prompt_11f.md").write_text("\n".join(L) + "\n")


def write_assumptions(led, pw, raw, s1, s2, s3, s4, s5, s5c, s5a, ex, fx, N):
    L = ["# Assumptions", "", N.ASSUMPTIONS_INTRO, "", "## 1. What Prompt 11f changed", ""] + N.CHANGES + [""]
    L += ["## 2. Every exclusion, filter and rule (raw files to the served model)", "",
          "One row per drop point (`runs/2026-10-24_11f/step1_drop_ledger.csv`; per week: `step1_drop_per_week.csv`). "
          "\"How decided\" says whether the reason was tested (with the result) or is a judgement (with the reason).", "",
          "| id | stage | where | what it does | what it removes | reason recorded | how decided | result / note |",
          "|---|---|---|---|---|---|---|---|"]
    for r in led.to_dict("records"):
        L.append(f"| {r['id']} | {r['stage']} | `{r['file_line']}` | {r['what_it_does']} | {r['removes_total']} | {r['reason_recorded']} | "
                 f"{r['tested_or_judgement']} | {'; '.join(x for x in (str(r['test_result']) if not pd.isna(r['test_result']) else '', str(r['note']) if not pd.isna(r['note']) else '') if x)} |")
    for r in N.EXTRA_LEDGER:
        L.append("| " + " | ".join(r) + " |")
    L += ["", "### 2a. Parse stage of the raw files (W31-W39, fleet_uniform)", "",
          "| table | raw rows | rows without a PC name | rows with a bad date | PC-days kept | PC-days with several raw rows (maximum kept) | values present but read as missing |",
          "|---|---:|---:|---:|---:|---:|---|"]
    for t, g in raw.groupby("table"):
        lost = {c[5:]: int(g[c].sum()) for c in g.columns if c.startswith("lost_") and g[c].sum() > 0}
        L.append(f"| {t} | {int(g['raw_rows'].sum()):,} | {int(g['rows_no_name'].sum()):,} | {int(g['rows_bad_date'].sum()):,} | "
                 f"{int(g['pc_days'].sum()):,} | {int(g['dedup_keys_with_several_rows'].sum()):,} | "
                 + "; ".join(f"{k} {v:,}" for k, v in lost.items()) + " |")
    L += ["", "Per week: `runs/2026-10-24_11f/step1_raw_parse.csv`. Event rows without a category (or '[no results]'): "
          f"{int(raw['event_rows_no_category'].sum()):,} (counted in no reading). Crash rows read as missing are mostly "
          "'[no results]' rows: a PC-day with no crash gets crash_count 0.", ""]
    L += ["### 2b. Per week", ""]
    L += pw_table(pw, ["LB"], ["tickets", "device health v4", "removed by 'not the PC: store device' (v4 device health -> not)",
                               "physical damage flag", "device health v5", "device health v5, linked to a population PC",
                               "store-device removals, linked to a population PC", "physical damage, linked to a population PC"],
                  "Tickets and labels (opened 1 Jun - 27 Sep)",
                  rename={"removed by 'not the PC: store device' (v4 device health -> not)": "store-device removal",
                          "device health v5, linked to a population PC": "v5 DH linked (population)",
                          "store-device removals, linked to a population PC": "store-device, linked",
                          "physical damage, linked to a population PC": "physical damage, linked"})
    kinds = ["none", "full name", "serial", "text name", "short name", "caller", "serial matches several machines", "ambiguous machine"]
    L += pw_table(pw, ["L1"], [f"device-health tickets (v5), link '{k}'" for k in kinds], "Links of the device-health tickets (v5)",
                  rename={f"device-health tickets (v5), link '{k}'": k for k in kinds})
    why = sorted({m for m in pw.loc[pw["id"] == "L9", "measure"]})
    L += pw_table(pw, ["L9"], why, "Why device-health tickets stay unlinked",
                  rename={w: w.replace("unlinked device-health tickets (v5): ", "") for w in why})
    groups = ["in", "retired", "Mac", "virtual machine", "chassis type not among store PCs", "not Windows",
              "ambiguous name (case variants with disjoint serials)", "(not in registry)"]
    L += pw_table(pw, ["S11"], [f"PC-days, group '{g}'" for g in groups], "PC-days per registry group (fleet telemetry)",
                  rename={f"PC-days, group '{g}'": g for g in groups})
    L += pw_table(pw, ["S11"], [f"linked device-health tickets (v5), group '{g}'" for g in groups if g != "(not in registry)"],
                  "Linked device-health tickets per registry group", rename={f"linked device-health tickets (v5), group '{g}'": g for g in groups})
    L += pw_table(pw, ["E-sat"], ["dh_in_window", "dh_with_7_days", "device-health cases in data/examples_11c (before the W34 fix)",
                                  "eligible", "healthy_candidates", "rate", "healthy_sampled"],
                  "Prompt 11c's W23-W34 rows rebuilt (R0)", weeks=WEEKS[:12],
                  rename={"device-health cases in data/examples_11c (before the W34 fix)": "dh in examples_11c (as built)"})
    L += pw_table(pw, ["E6"], ["v6 part: device health before sampling", "v6 part: others before sampling", "v6 part: sampling rate"],
                  "W35-W39 rows (v6 design) before sampling", weeks=WEEKS[12:])
    L += pw_table(pw, ["E7", "E11", "E2"], ["rows dropped: < 7 days in the 42-day span", "rows a 14-day known-problem rule would hide",
                                             "device-health rows it would hide",
                                             "later device-health tickets ignored (one example per PC), distinct PC-weeks"],
                  "Coverage drops, known problems, one example per PC (R0)")
    L += ["## 3. Population: every one of the 385,652 fleet PCs", "", N.POPULATION_INTRO, "",
          "| group | PCs | linked tickets | device-health tickets | PCs with device health | what it is | in the early warning? |",
          "|---|---:|---:|---:|---:|---|---|"]
    for g in s4.get("groups", []):
        meta = N.GROUPS.get(g["exclusion"], ("", ""))
        L.append(f"| {g['exclusion']} | {g['pcs']:,} | {int(g['linked_tickets']):,} | {int(g['device_health_tickets']):,} | "
                 f"{g['pcs_with_device_health']:,} | {meta[0]} | {meta[1]} |")
    L.append(f"| **total** | {sum(g['pcs'] for g in s4.get('groups', [])):,} | | | | | |")
    L += ["", "Outside the fleet list:", ""]
    for k, v in s4.get("outside_the_fleet_list", {}).items():
        L.append(f"- {k}: " + ", ".join(f"{kk} {vv:,}" for kk, vv in v.items()))
    L += ["", "Population PCs by chassis (`in` group):", "", "| chassis | PCs | device-health tickets |", "|---|---:|---:|"]
    for r in s4.get("in_by_chassis", []):
        L.append(f"| {r['chassis_family']} | {r['pcs']:,} | {int(r['device_health_tickets']):,} |")
    L += ["", "By role (`in` group):", "", "| role | PCs | device-health tickets |", "|---|---:|---:|"]
    for r in s4.get("in_by_role", []):
        L.append(f"| {r['role']} | {r['pcs']:,} | {int(r['device_health_tickets']):,} |")
    L += ["", "## 4. What the sources hold that we never took", "", N.SOURCES, ""]
    L += ["## 5. Fixed numbers", "", f"`docs/thesis/PARAMETERS.md` lists all {s2.get('rows', 0)} values: " +
          ", ".join(f"{k} {v}" for k, v in s2.get("by_status", {}).items()) + ". Its section 2 lists the judgement calls.", ""]
    L += ["## 6. The judgement calls tested in Prompt 11f", "", N.TESTS_INTRO, ""]
    L += table_variants(variant_rows(s5, N.ALL_VARIANTS))
    L += N.TESTS_AFTER
    L += ["## 7. Judgement calls that remain, and what each would take to test", ""] + N.REMAINING + [""]
    (ROOT / "docs/thesis/ASSUMPTIONS.md").write_text("\n".join(L) + "\n")


def write_decisions(N):
    p = ROOT / "docs/DECISIONS.md"
    s = p.read_text()
    head = "## Prompt 11f (24 Oct): every exclusion and untested assumption"
    block = [head, "", "| date | id | decision | reason | evidence |", "|---|---|---|---|---|"]
    block += [f"| 2026-10-24 | {a} | {b} | {c} | {d} |" for a, b, c, d in N.DECISIONS]
    block = "\n".join(block) + "\n\n"
    if head in s:
        a = s.index(head)
        b = s.index("\n## ", a + 5)
        s = s[:a] + block + s[b + 1:]
    else:
        s = s.replace("## Open\n", block + "## Open\n")
    p.write_text(s)


if __name__ == "__main__":
    main()
