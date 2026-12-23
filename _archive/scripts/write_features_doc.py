#!/usr/bin/env python3
"""docs/FEATURES.md from the reports of scripts/build_features.py and the files in data/features/.

  python3 scripts/write_features_doc.py [--run runs/<date>_features]
"""

import argparse
import json
from datetime import date
from pathlib import Path

import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parents[1]
import sys  # noqa: E402
sys.path.insert(0, str(ROOT / "src"))
from orion_ew.common import config as C  # noqa: E402

ORDER = ["health_perf_category", "health_system_events", "health_smart", "health_battery", "health_driver_errors",
         "health_app_perf", "health_top_process", "health_wifi", "network_adapter", "network_dhcp", "eventlog",
         "versions", "static", "profile", "personal"]
WEEKS = [f"2026-W{w}" for w in range(31, 42)]
EX_WEEKS = [f"2026-W{w}" for w in range(35, 42)]


V53_BLOCK = ['## Core inputs: missing readings and pull differences (v5.3, 23 Oct)', '', "- **A reading missing for the whole window counts as missing, never as risk.** Median imputation put every PC with no readings of a kind (e.g. no CPU-table rows: ~3% of examples) on one value the trees could isolate, so the gap itself scored (14 of v5.1's 54 alerts of 21 Oct listed missing CPU readings as a reason). v5.3 wraps the model in `models.estimators.MissingAsMissing` (settings key `predictor.missing: donor`): in training, a missing reading's 9 summaries are copied from a random training example that has the reading; in scoring, the risk is the mean over 5 such fills (the expected risk given the readings the PC has). Out of sample on synthetic data, PCs missing a reading scored 0.618 vs 0.189 under median imputation and 0.231 vs 0.230 with the fill.", '- **Collection differences between the store pulls:** `cpu_queue` has no values in W31-W32 in any pull, and from W33 the share of examples with no `cpu_queue` in the window is 0.41 (option_a), 0.40 (option_a_topup), 0.33 (sep_incident_pull), 0.16 (sep_controls); `mem_pressure` 0.62 / 0.63 / 0.71 / 0.88. The other 13 readings are missing for 0-3.5% of examples in every pull. The fill removes the missing-share signal; leaving the two readings out was tried and lowered the clean fold mean (0.6495 vs 0.6566), so they stay.', '- **Real differences between the PC populations** (not fixable by input rules): free disk (median 320 GB option_a vs 158 GB sep_controls), disk used, network-outage and latency event days, crash counts per crash day. Crash days are the same share in every pull (0.23-0.25), so the crash table was delivered alike. Pull check (`reports/v5.3/pull_check.json`): mean pairwise ROC-AUC 0.757 as built, 0.753 with the fill.', '']  # v5.3 input rules (numbers from reports/v5.3/)


def unstable(r):
    """Coverage changes a lot between weeks: share of examples with data moves by > 0.20, or source PCs by > 1.5x."""
    sh = [v["share"] for w, v in r["examples_with_data_per_week"].items()]
    src = r.get("source_coverage_per_week") or {}
    if src and "pcs" not in next(iter(src.values())):
        src = next(iter(src.values()))
    pcs = [v["pcs"] for w, v in src.items() if w in WEEKS]
    return (max(sh) - min(sh) > 0.20) or (bool(pcs) and min(pcs) > 0 and max(pcs) / min(pcs) > 1.5) or \
        (bool(pcs) and len(pcs) < len(WEEKS))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", default=str(ROOT / "runs" / f"{date.today():%Y-%m-%d}_features"))
    run = Path(ap.parse_args().run).resolve()
    reps = {json.loads(f.read_text())["group"]: json.loads(f.read_text()) for f in run.glob("*.json")
            if "group" in json.loads(f.read_text())}
    links = json.loads((run / "text_links.json").read_text()) if (run / "text_links.json").exists() else None
    core = json.loads((run / "core_readings_pull_check.json").read_text()) \
        if (run / "core_readings_pull_check.json").exists() else None
    L = [f"# Model inputs", "",
         f"*Built by `python3 scripts/build_features.py` ({date.today()}; reports in `{run.relative_to(ROOT)}/`); this file by "
         f"`scripts/write_features_doc.py`. Code: `src/orion_ew/features/groups.py`. Nothing here was tuned or trained.*", "",
         "## How every group is built", "",
         "- **Examples:** every example of `configs/splits.yaml` (v5 protocol: training W35-W39, locked test and "
         "fresh-PC test W40-W41) under **both** label versions - v4 and the decided v5 of "
         "`runs/2026-10-15_label_check/DECISION.md` (v4 minus the store-device tickets; physical-damage PCs left out) - "
         "47,380 keys (host = pc_key, ref_date, week, role). Files: `data/features/<group>/<week>.parquet`, one row per "
         "example; join on host + ref_date + role.",
         "- **Window:** the core one - 30-day lookback ending 3 days (GAP) before the reference day.",
         "- **Summaries:** level readings get the 9 core summaries (mean, min, max, std, first, last, delta, slope, "
         "cusum); event counts get total, days with an event, busiest day and last 7 days; version / static / profile / "
         "personal inputs are values as of the window end.",
         "- **Has-data flag and missing values:** every group has `<group>__has_data` (any day of the source in the "
         "window) and `<group>__days`. Inputs are NaN when the PC has no data in the window - never filled with 0. "
         "Counts are 0 only on days the source covered the PC (core-telemetry days in ISO weeks in which the source has "
         "a row for that PC). Values beyond float32 (garbage) are treated as missing.",
         "- **Coverage rule:** a group marked *unstable coverage* below changes coverage a lot between weeks; use it only "
         "together with its has-data flag, and evaluate it only on the PCs and weeks it covers, so a model cannot learn "
         "the week (or the pull) from missing data.",
         "- **Sources:** only the data store (`data/daily/`, `data/tickets/`, `data/daily/pcs.parquet`) and "
         "`artifacts/log_events.parquet`; never `data/incoming/`. Prompt 8 builds the new weeks with the same code.", "",
         "## Summary per group", "",
         "| group | inputs | examples with data W35 / W36 / W37 / W38 / W39 / W40 / W41 | coverage | has-data AUC (v5) | "
         "top input v5 (AUC) | top input v4 (AUC) |", "|---|---:|---|---|---:|---|---|"]
    for g in ORDER:
        r = reps.get(g)
        if not r:
            continue
        sh = " / ".join(f"{r['examples_with_data_per_week'].get(w, {}).get('share', 0):.0%}" for w in EX_WEEKS)
        t = r["top_inputs_train"]
        top = lambda v: f"{t[v][0]['input'].split('__', 1)[1]} ({t[v][0]['auc']:.2f})" if t[v] else "-"   # noqa: E731
        L.append(f"| {g} | {r['inputs']} | {sh} | {'**unstable**' if unstable(r) else 'stable'} | "
                 f"{t.get('v5_has_data_auc') if t.get('v5_has_data_auc') is not None else '-'} | {top('v5')} | {top('v4')} |")
    L += ["", "AUC = ROC-AUC of the input for device-health vs healthy examples, training weeks only, examples with data "
          "(0.5 = no difference; below 0.5 = lower values for device health). Has-data AUC near 0.5 means having data "
          "does not itself separate the classes.", ""]
    for g in ORDER:
        r = reps.get(g)
        if not r:
            continue
        cols = [c for c in pq.read_schema(sorted((C.DATA / "features" / g).glob("*.parquet"))[0]).names
                if c not in ("host", "ref_date", "week", "role")]
        src = r.get("source_coverage_per_week") or {}
        nested = src and "pcs" not in next(iter(src.values()))
        L += [f"## {g}", "", f"Source: {r.get('source', '-')}. Summaries: {r.get('summaries', '-')}. "
              f"Share of input values missing: {r['share_missing_all_inputs']}; examples without data: "
              f"{r['share_examples_without_data']:.0%}. Coverage: {'**unstable** - use only with the has-data flag' if unstable(r) else 'stable'}.", ""]
        if src:
            parts = src.items() if nested else [("source", src)]
            for name, s in parts:
                L.append(f"PCs / PC-days per week ({name}): " + ", ".join(
                    f"{w[-3:]} {s[w]['pcs']:,} / {s[w]['pc_days']:,}" for w in WEEKS if w in s))
            L.append("")
        L.append("Examples with data per week: " + ", ".join(
            f"{w[-3:]} {v['with_data']:,}/{v['examples']:,}" for w, v in r["examples_with_data_per_week"].items()))
        t = r["top_inputs_train"]
        L += ["", "Top 5 inputs (training weeks, examples with data):", "",
              "| rank | v5 labels | AUC | v4 labels | AUC |", "|---:|---|---:|---|---:|"]
        for i in range(5):
            a = t["v5"][i] if i < len(t["v5"]) else None
            b = t["v4"][i] if i < len(t["v4"]) else None
            L.append(f"| {i + 1} | {a['input'] if a else '-'} | {a['auc'] if a else ''} | {b['input'] if b else '-'} | "
                     f"{b['auc'] if b else ''} |")
        extra = {k: v for k, v in r.items() if k in ("templates_total", "templates_kept", "templates_dropped_not_every_week",
                                                     "bios_versions_with_known_release_date", "model_rate",
                                                     "counts_filled_on_covered_days")}
        if extra:
            L += [""] + [f"- {k}: {v}" for k, v in extra.items()]
        L += ["", f"**Inputs ({len(cols)}):** " + ", ".join(f"`{c}`" for c in cols), ""]
    L += ["## Core inputs (unchanged)", "",
          f"**{len(C.FEATURE_COLS)} telemetry inputs** (15 daily readings x 9 summaries): " +
          ", ".join(f"`{c}`" for c in C.FEATURE_COLS), "",
          f"**Profile codes** (v5_dataset): " + ", ".join(f"`{c}`" for c in C.PROFILE_COLS), ""]
    L += V53_BLOCK
    L += ["## Checks and notes", ""]
    if core:
        L += [f"- **Core readings across the two pulls:** {core['pc_days_in_both_pulls']:,} core PC-days are in both "
              f"the September and the October pull; {core['pc_days_in_both_with_different_readings']:,} (0.36%) have a "
              f"different reading, and the store uses the October value everywhere, so no week mixes the two pulls' "
              f"meanings. Weekly medians of all 15 readings on a fixed panel of {core['panel_pcs']:,} PCs show no step "
              f"at the W37 -> W38 switch (flagged: {core['flagged'] or 'none'}). `cpu_queue` is missing for most PCs in "
              f"W31-W32 (median not defined), which falls inside the windows of W35 examples."]
    L += ["- **v5 rebuild (23 Oct):** every group covers W35-W43 (training, locked test, live check). Performance "
          "categories are left out of the model (the source reaches full coverage only from W39). System events and "
          "driver errors log only on days with events: a day with core telemetry but no event row counts as 0. Wi-Fi, "
          "DHCP and disk hygiene exist for about 12k of 15.3k PCs in every week: use them with their has-data flag. "
          "Columns present only in the backfill (MAC address, DHCP server, the device table's IP) are not used.",
          "- **Event logs (group 3):** the September pull holds every level and channel (Information, Kernel-PnP "
          "Device Management), the October pull only System Critical / Error / Warning and Storage-ClassPnP Error. v5 "
          "counts event types (source + event ID, the S1 template families, plus the event_details categories) from the "
          "store, in the levels and channels present in every week, keeping only types seen in every week W31-W43; the "
          "S1 templates of artifacts/log_events.parquet end on 9 Oct and are not used for v5.",
          "- **Network adapter events:** the System event feed is curated (~21 event types); it holds no network-adapter "
          "or DHCP-client events, so group 2 uses the adapter and DHCP tables only (adapter / speed changes, distinct "
          "addresses and servers, self-assigned 169.254 addresses as failed DHCP requests).",
          "- **September-only columns:** BIOS release date, logged-in user and the device's own IP exist only in the "
          "September pull (W31-W37, ~12k PCs). BIOS age uses a BIOS-version -> release-date lookup learnt from those "
          "rows and applied to every week; the site uses the DHCP address (every week); distinct users stay "
          "September-only (unstable).",
          "- **Installed apps:** the 3 unique September installed-app files are already merged into "
          "`data/daily/extra/installed_application_daily_detail` (build_data_store keeps their unique rows), so each "
          "PC's history has no gap up to 9 Oct; installed apps for 8-21 Oct arrive in Prompt 5e-2 and Prompt 8 builds "
          "the new weeks.",
          "- **Model ticket rate (group 6):** for an example in week w, the smoothed device-health share of its PC "
          "model among the training examples of the weeks before w - the training weeks of the fold that validates w; "
          "missing for W35; the locked and fresh tests use W35-W39. It never sees the week it is scored on.",
          "- **Personal columns:** only derived counts and codes are stored (no names, user IDs or addresses).",
          "- **Why most groups are unstable:** the extra Orion tables cover a fixed set of ~14k PCs in every week (the "
          "October pull; restricting to it changes nothing), but examples of W35-W37 are 86% covered and those of "
          "W38-W39 only 34-38%: the covered set matches the PCs in the examples up to W37, so PCs first ticketed later "
          "mostly lack these tables. Coverage also differs by label (battery table, training: 60% of device-health "
          "examples, 56% of other-ticket negatives, 75% of clean negatives). Use these groups only with their has-data "
          "flag and compare models only on covered PCs and weeks; Prompt 8's new pull may change this."]
    if links:
        L += [f"- **Ticket links from PC names in the text (not applied):** {links['unlinked_naming_exactly_one_pc']:,} "
              f"of {links['unlinked_now']:,} unlinked tickets name exactly one usable PC in their title or description "
              f"(+{links['unlinked_naming_exactly_one_pc'] / links['linked_now']:.0%} on today's "
              f"{links['linked_now']:,} links); per week "
              + ", ".join(f"{w[-3:]} {n}" for w, n in sorted(links['unlinked_naming_one_pc_per_week'].items()))
              + f". Precision on 50 random already-linked tickets that name one PC: "
              f"{links['precision_sample']['named_pc_is_linked_pc']}/50 named the linked PC "
              f"({links['precision_all_linked_with_one_name']:.1%} over all {links['linked_with_one_name']:,}); unlinked "
              "tickets may differ (no ground truth for them)."]
    (ROOT / "docs" / "FEATURES.md").write_text("\n".join(L) + "\n")
    print(f"docs/FEATURES.md: {len(L)} lines")


if __name__ == "__main__":
    main()
