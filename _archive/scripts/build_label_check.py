#!/usr/bin/env python3
"""Blind label check of the v5 rules (decides v4 vs v5 and which v5 rules stay). Builds the sheets only.

  python3 scripts/build_label_check.py [--out runs/<date>_label_check]

Sample, from W35-W39 tickets only (all tickets, not only usable PCs), seed 42:
  * 30 random tickets from each v5 rule that adds device health (all of a rule if it has fewer); a rule with at most
    16 tickets on usable PCs gets all of those, the rest of its 30 drawn at random from its other tickets;
  * tickets v5 removes: 30 random store-device removals and every routine-request removal (all of a rule if it has
    fewer than its target);
  * 20 random physical-damage tickets;
  * controls: 15 random tickets both versions call device health, 15 both call not device health.
Writes to --out:
  label_sheet.xlsx     shuffled, one row per ticket: row, hashed ID, title, description, fix section, work notes (all
                       masked as in the review pack) + empty device_health / category / notes columns (drop-downs);
  second_rater.xlsx    50 of the same tickets, re-shuffled, same empty columns;
  label_key.csv        row -> hashed ID, group, usable_pc (yes / no), v4 label, v5 label (the sheets never reference it);
  second_rater_key.csv second-rater row -> hashed ID -> label_sheet row;
  LABEL_GUIDE.md, GOLD_PROTOCOL_amendment_DRAFT.md (draft; outputs/labelling/GOLD_PROTOCOL.md is not touched).
The sheets never show a rule, a label version, the week or the PC. Score with scripts/score_label_check.py.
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
from orion_ew.common import anonymise as A  # noqa: E402
from orion_ew.common import config as C  # noqa: E402
from orion_ew.common import privacy as PV  # noqa: E402
from orion_ew.common.textmask import masker  # noqa: E402
from orion_ew.labels import labels as L  # noqa: E402
from orion_ew.labels import labels_v5 as V  # noqa: E402

DEV = list(C.cfg("splits")["v5"]["final_training_weeks"])
SEED = 42                 # sampling
SHUFFLE_SEED = 43         # row order (re-shuffled 2026-10-15 when the sample was adjusted)
N_ADD, N_DAMAGE, N_CONTROL, N_SECOND = 30, 20, 15, 50
N_REMOVE = {"not the PC: store device": 30, "replacement: routine request": 10 ** 6}    # 10**6 = every ticket
USABLE_ALL_MAX = 16       # an adding rule with at most this many usable-PC tickets includes all of them
MAX_CHARS = 1500                       # per text cell (description, fix section, work notes)
DEVICE_HEALTH = ["yes", "no", "unsure"]
CATEGORIES = ["disk or storage", "crash or freeze", "boot or power", "slow performance", "other hardware fault",
              "PC's own network adapter", "physical damage", "peripheral", "network infrastructure or access",
              "request or set-up", "software or account", "other"]
COLS = ["number", "short_description", "description", "close_notes", "work_notes", "pc_key_v5"]


def load():
    """W35-W39 tickets with their text and both label versions (data/tickets/labels)."""
    from orion_ew.data import store as ST
    usable = ST.usable_pcs_v5(("main",))
    t, lab = [], []
    for w in DEV:
        x = pd.read_parquet(C.TICKETS_STORE / f"{w}.parquet", columns=COLS)
        for c in COLS:
            x[c] = x[c].fillna("").astype(str)
        t.append(x)
        lab.append(pd.read_parquet(C.TICKETS_STORE / "labels" / f"{w}.parquet"))
    t = pd.concat(t, ignore_index=True)
    lab = pd.concat(lab, ignore_index=True)
    v4 = lab[lab["label_version"] == "v4"].set_index("number")
    v5 = lab[lab["label_version"] == "v5"].set_index("number")
    t["v4_dh"] = t["number"].map(v4["is_device_health"]).astype(bool)
    t["v4_type"] = t["number"].map(v4["issue_type"])
    t["v5_dh"] = t["number"].map(v5["is_device_health"]).astype(bool)
    t["v5_type"] = t["number"].map(v5["issue_type"])
    t["rule"] = t["number"].map(v5["label_rule"]).fillna("")
    t["damage"] = t["number"].map(v5["physical_damage"]).astype(bool)
    t["usable_pc"] = t["pc_key_v5"].isin(usable)
    return t.drop(columns="pc_key_v5")


def groups(t):
    """[(group, mask, n, take_all_usable)] in the order of the protocol."""
    g = [(f"adds: {r}", t["rule"] == r, N_ADD, int(((t["rule"] == r) & t["usable_pc"]).sum()) <= USABLE_ALL_MAX)
         for r in V.ADDS]
    g += [(f"removes: {r}", t["rule"] == r, N_REMOVE[r], False) for r in V.REMOVES]
    g += [("physical damage", t["damage"], N_DAMAGE, False),
          ("control: both device health", (t["rule"] == "") & t["v4_dh"] & t["v5_dh"], N_CONTROL, False),
          ("control: both not device health", (t["rule"] == "") & ~t["v4_dh"] & ~t["v5_dh"], N_CONTROL, False)]
    return g


def cut(s):
    s = re.sub(r"\s+", " ", s).strip()
    return s if len(s) <= MAX_CHARS else s[:MAX_CHARS].rsplit(" ", 1)[0] + " [...]"


def build_rows(t, mask):
    rng = np.random.default_rng(SHUFFLE_SEED)
    rows, sizes = [], {}
    for name, sel, n, all_usable in groups(t):
        pool = t[sel].sample(frac=1, random_state=SEED)
        if all_usable:                                            # every usable-PC ticket first, then the others
            pool = pd.concat([pool[pool["usable_pc"]], pool[~pool["usable_pc"]]])
        took = 0
        for _, r in pool.iterrows():
            cells = {"title": mask(cut(r["short_description"])), "description": mask(cut(r["description"])),
                     "fix_section": mask(cut(L.fix_section(r["close_notes"][:1500]))),
                     "work_notes": mask(cut(r["work_notes"]))}
            if sum(PV.scan_text(" ".join(cells.values())).values()):
                continue                                          # anything that still looks like an identifier: skip
            rows.append({"id": A.key(r["number"], "inc"), **cells, "group": name,
                         "usable_pc": "yes" if r["usable_pc"] else "no",
                         "v4": f"{'device health' if r['v4_dh'] else 'not device health'} ({r['v4_type']})",
                         "v5": f"{'device health' if r['v5_dh'] else 'not device health'} ({r['v5_type']})"
                               + (" [physical damage]" if r["damage"] else "")})
            took += 1
            if took == n:
                break
        got = pd.DataFrame(rows[-took:]) if took else pd.DataFrame(columns=["usable_pc"])
        sizes[name] = {"population": int(sel.sum()), "population_usable_pc": int((sel & t["usable_pc"]).sum()),
                       "sampled": took, "sampled_usable_pc": int((got["usable_pc"] == "yes").sum()),
                       "all_usable_pc_included": bool(all_usable)}
    df = pd.DataFrame(rows)
    df = df.drop_duplicates("id").iloc[rng.permutation(len(df.drop_duplicates("id")))].reset_index(drop=True)
    df.insert(0, "row", np.arange(1, len(df) + 1))
    return df, sizes


def write_sheet(df, path):
    """Rater sheet: row, id, title, description, fix_section, work_notes + device_health / category / notes."""
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.worksheet.datavalidation import DataValidation
    wb = Workbook()
    ws = wb.active
    ws.title = "label check"
    head = ["row", "id", "title", "description", "fix_section", "work_notes", "device_health", "category", "notes"]
    widths = [6, 18, 40, 70, 55, 70, 15, 28, 30]
    ws.append(head)
    for r in df.itertuples(index=False):
        ws.append([r.row, r.id, r.title, r.description, r.fix_section, r.work_notes, None, None, None])
    lists = wb.create_sheet("lists")
    for i, v in enumerate(DEVICE_HEALTH, 1):
        lists.cell(row=i, column=1, value=v)
    for i, v in enumerate(CATEGORIES, 1):
        lists.cell(row=i, column=2, value=v)
    lists.sheet_state = "hidden"
    n = len(df) + 1
    for col, ref, title in (("G", f"lists!$A$1:$A${len(DEVICE_HEALTH)}", "device_health"),
                            ("H", f"lists!$B$1:$B${len(CATEGORIES)}", "category")):
        dv = DataValidation(type="list", formula1=f"={ref}", allow_blank=True, showDropDown=False,
                            error=f"Pick a value from the {title} list", errorTitle=title, showErrorMessage=True)
        ws.add_data_validation(dv)
        dv.add(f"{col}2:{col}{n}")
    wrap = Alignment(wrap_text=True, vertical="top")
    for i, w in enumerate(widths, 1):
        ws.column_dimensions[chr(64 + i)].width = w
    for row in ws.iter_rows(min_row=1, max_row=n):
        for c in row:
            c.alignment = wrap
    fill = PatternFill("solid", fgColor="FFF2CC")
    for c in ws[1]:
        c.font = Font(bold=True)
    for col in "GHI":
        for r in range(1, n + 1):
            ws[f"{col}{r}"].fill = fill
    for r in range(2, n + 1):                                     # rough height so wrapped text is visible
        longest = max(len(str(ws.cell(row=r, column=c).value or "")) / max(widths[c - 1], 1) for c in range(3, 7))
        ws.row_dimensions[r].height = min(409, max(30, 15 * (longest + 1)))
    ws.freeze_panes = "C2"
    ws.auto_filter.ref = f"A1:I{n}"
    wb.save(path)


def hand_labels_exist():
    """Filled label cells in outputs/labelling/ (read only)."""
    cols = {"gold_sample.csv": "device_health", "gold_second_rater.csv": "device_health",
            "gold_sample_400.csv": "gold_issue_type", "gold_sample_100_second.csv": "gold_issue_type",
            "misrouted_review_50.csv": "belongs_in_hardware_queue", "engineer_rating_sheet.csv": "useful",
            "m8_error_review.csv": "label_wrong", "group_check_50.csv": "same_issue_as_group"}
    res = {}
    for f, c in cols.items():
        p = C.OUTPUTS / "labelling" / f
        if p.exists():
            v = pd.read_csv(p, encoding="utf-8-sig", dtype=str)[c].fillna("").str.strip()
            res[f] = {"rows": int(len(v)), "filled": int((v != "").sum())}
    return res


GUIDE = """# Label guide (blind label check)

For each row read the title, description, fix section and work notes, then fill three columns. You do not see why a
ticket is in the sheet; judge only what the ticket says.

**device_health**

- **yes** - a fault in the PC itself that needed fixing on the PC: hardware (motherboard, memory, fan, ports), disk or
  storage, battery, its own screen or keyboard (laptop), its own network adapter or Wi-Fi card, drivers or firmware,
  crashes or freezes, does not boot or power on, severe slowness.
- **no** - peripherals (external monitor, dock, printer, mouse, external keyboard, headset, scanner, charger),
  self-checkout, registers' card readers, phones and cameras; network infrastructure or access (VPN, outages, DNS,
  Wi-Fi access points, store network, passwords, permissions); accounts; software requests; refresh, end-of-life,
  new-starter and asset requests.
- **unsure** - the ticket does not say enough to decide. Use it rather than guessing.

**Physical damage** (liquid spill, cracked or broken screen, dropped device) is its own category: pick category
"physical damage" and answer device_health as you see it.

**category** - the one that fits best (drop-down). **notes** - optional, a few words.

Masked text: `▪` hides a name, hostname or other rare word, `#` a number.

## Examples (made up, not real tickets)

| ticket (made up) | device_health | category |
|---|---|---|
| "Laptop shuts down after 10 minutes, fan very loud. Fix: replaced fan." | yes | other hardware fault |
| "Wi-Fi option missing on laptop, adapter not in Device Manager. Fix: reinstalled wireless driver." | yes | PC's own network adapter |
| "Coffee spilled on keyboard, laptop no longer turns on. Fix: replacement laptop issued." | yes or no as you judge | physical damage |
| "Second monitor flickers when docked. Fix: replaced dock cable." | no | peripheral |
| "Cannot connect to VPN from home. Fix: reset VPN token." | no | network infrastructure or access |
| "New starter needs a laptop set up on Monday." | no | request or set-up |
"""


def gold_draft(sizes, hl):
    filled = sum(v["filled"] for v in hl.values())
    len_note = f"| **total** | | **{sum(v['sampled'] for v in sizes.values())}** |\n"
    rows = "\n".join(f"| {k} | {v['population']:,} ({v['population_usable_pc']:,}) | {v['sampled']} "
                     f"({v['sampled_usable_pc']}) |" for k, v in sizes.items())
    return f"""# DRAFT amendment to outputs/labelling/GOLD_PROTOCOL.md (not applied)

Drafted {date.today()}; replaces the draft of `runs/2026-10-15_labels_v5/`. GOLD_PROTOCOL.md is unchanged until this is
approved.

**Hand labels so far:** {'none' if filled == 0 else filled} - every label column under `outputs/labelling/` is blank
({', '.join(f"{k} {v['filled']}/{v['rows']}" for k, v in hl.items())}).

## 8. Amendment: v4 vs v5 is decided by a blind check of the changed tickets (added before any label existed)

**Why only the changed tickets decide.** v5 equals v4 except on the tickets its rules change, so only those tickets
can make the two versions differ. For one group of n tickets that a rule adds as device health, k of them truly
device health, F1 = 2TP / (2TP + FP + FN) becomes 2(TP + k) / (2TP + FP + FN + n): **adding the group raises F1
exactly when its precision k / n is above half the current F1.** Removing a group raises F1 exactly when the share of
truly device-health tickets in it is below half the current F1. F1 is at most 1, so an added group with precision
above 0.50 raises F1 whatever the current F1; a removed group needs its device-health share below F1 / 2. Measuring
each group's precision on its own tickets therefore decides each rule, and a random sample of all tickets (where the
changed tickets are a few percent) would spend most labels on tickets both versions agree on.

**Design** (`scripts/build_label_check.py`, seed 42; W35-W39 tickets only, all tickets, not only usable PCs; W40-W41
never sampled):

| group | population W35-W39 (on usable PCs) | sampled (on usable PCs) |
|---|---:|---:|
{rows}
{len_note}
- Adding rules: 30 random tickets each; a rule with at most 16 tickets on usable PCs (network fault on the PC, work
  notes) includes all of them, the rest of its 30 drawn from its other tickets. Removal rules: 30 random store-device
  removals (with the 0.25 cut-off, 30 tickets allow up to 2 that are really device health; 15 allowed none) and every
  routine-request removal. The decision uses all sampled tickets; precision on usable-PC tickets is reported for the
  record.

- Shuffled; the rater sees the ticket text only (title, description, fix section, work notes; masked), never the
  group, either label version, the week or the PC. A second rater labels 50 of the same tickets, re-shuffled.
- Rater definition: `LABEL_GUIDE.md` (device health = a fault in the PC itself that needed fixing on the PC; physical
  damage is its own category; unsure when the ticket does not say enough).

**Scoring** (`scripts/score_label_check.py`): per group, precision = yes / (yes + no), unsure left out, with a 95%
Wilson interval; controls: agreement with both versions; Cohen's kappa on device_health over the second rater's 50.

**Decision rule (fixed now, before labels):**

1. A rule that **adds** device health stays if the Wilson interval's lower end is above 0.50 (for 30 judged tickets:
   at least 21 yes); a group with fewer than 30 tickets stays if more than half are yes.
2. A rule that **removes** device health stays if the share of truly device-health tickets is low enough to raise F1:
   the Wilson interval's upper end below 0.25 (safe whenever v4's F1 is at least 0.50); for a group under 30 tickets,
   fewer than a quarter yes.
3. **v5 (with the rules that stay) replaces v4 if at least one rule stays; otherwise v4 stays.** Physical damage keeps
   its own flag either way; the check reports how many of its tickets the rater put in that category.
4. If kappa is below 0.6 or the controls agree with both versions on fewer than 80% of judged tickets, the decision is
   still written, with a note that the definition needs a calibration round before it is used.

**The 300-ticket check stays for later.** The stratified 300-ticket sample of sections 3-7 (old vs v4) remains in the
protocol to measure overall label accuracy later; it does not decide the label version.
"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(ROOT / "runs" / f"{date.today():%Y-%m-%d}_label_check"))
    out = Path(ap.parse_args().out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    t = load()
    mask = masker((t["short_description"] + " " + t["description"].str.slice(0, 600)).str.lower())
    df, sizes = build_rows(t, mask)
    write_sheet(df, out / "label_sheet.xlsx")
    df[["row", "id", "group", "usable_pc", "v4", "v5"]].to_csv(out / "label_key.csv", index=False)
    sec = df.sample(n=min(N_SECOND, len(df)), random_state=SHUFFLE_SEED + 1).reset_index(drop=True)
    sec = sec.rename(columns={"row": "label_sheet_row"})
    sec.insert(0, "row", np.arange(1, len(sec) + 1))
    write_sheet(sec, out / "second_rater.xlsx")
    sec[["row", "id", "label_sheet_row"]].to_csv(out / "second_rater_key.csv", index=False)
    (out / "LABEL_GUIDE.md").write_text(GUIDE)
    hl = hand_labels_exist()
    (out / "GOLD_PROTOCOL_amendment_DRAFT.md").write_text(gold_draft(sizes, hl))
    (out / "sample.json").write_text(json.dumps({"seed": SEED, "weeks": DEV, "groups": sizes, "rows": int(len(df)),
                                                  "second_rater_rows": int(len(sec)), "hand_labels": hl}, indent=1))
    print(json.dumps(sizes, indent=1))
    print(f"{len(df)} tickets in label_sheet.xlsx, {len(sec)} in second_rater.xlsx -> {out}")


if __name__ == "__main__":
    main()
