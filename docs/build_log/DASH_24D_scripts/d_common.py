"""24-D shared parts: the action labels, the standard steps, the saved week-15 data, the page text checks.

Read-only: saved caches, saved ranker scores and saved labels only; no refit, no pull; validation weeks 11-15 only.
Run from the project folder with PYTHONPATH=src and `.venv/bin/python`.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path
from typing import Dict

import numpy as np
import pandas as pd

ROOT = Path("<project>")
sys.path.insert(0, str(ROOT / "src"))
from dashboard import build as B  # noqa: E402
from dashboard import build_v4 as V4  # noqa: E402
from dashboard import build_v5 as V5  # noqa: E402

OUT = ROOT / "reports" / "dash_24d"
SCRATCH = Path("<tmp>
NOTE_ONLY = ["FT02", "FT33", "FT39", "FT06", "FT38", "FT32", "FT35", "FT12", "FT21"]

# the 13 labels given by the owner (verbatim)
GIVEN = {
    "FT04": "End the stuck task and clear the browser cache",
    "FT08": "Run hardware diagnostics (keyboard, battery, start-up) and update drivers",
    "FT09": "Correct the device registry setting and restart",
    "FT10": "Free up disk space or increase storage",
    "FT13": "Hard reset: hold the power button, then start on a working charger",
    "FT14": "Guide the user through password sign-in and reconnect",
    "FT15": "Reconnect to the network and reinstall the optional feature pack",
    "FT16": "Remove unneeded files and programs to speed up the PC",
    "FT19": "Update or reinstall the camera driver used for video meetings",
    "FT25": "Reinstall the speech and captions accessibility feature, and show the user how to use it",
    "FT30": "Reset the proxy settings, force a policy update and sign in again",
    "FT31": "Test the charger and cable; replace the faulty one",
    "FT34": "Close the unresponsive task and reconnect the session",
}
# written here, in the same style, from the type's top words (reports/fix_types/fix_types_all.csv) and its most common resolution class (reports/kg_v2/fixtypes_labels.csv)
WRITTEN = {
    "FT03": "Fix the access or licence for the chat app or browser",
    "FT05": "Clean up the service and guide the user through the training module",
    "FT11": "Check the mouse and peripheral settings and guide the user",
    "FT18": "Reset the web setting and reopen the page",
    "FT20": "Relaunch or update the client application and guide the user",
    "FT22": "Correct the office-app licence or storage account",
    "FT23": "Check the headset or microphone and update the audio driver",
    "FT24": "Unlock the account and reset the password",
    "FT26": "Reconnect the monitor and cables, then restart",
    "FT27": "Give the recovery key and guide the user through sign-in",
    "FT28": "Add the mail and meeting licence in the office suite",
    "FT29": "Reconnect the printer to the network and fix printing",
    "FT36": "Run the optimisation checker and clean up the disk",
    "FT37": "Sign in again to the internal tool and reinstall it if it still freezes",
    "FT40": "Change the configuration setting and restart the PC",
    "FT41": "Fix the browser proxy prompt",
}
ACTION = {**GIVEN, **WRITTEN}

STEPS = {
    "Battery / charger": ["Run the battery diagnostic.", "Replace the battery if health is below 80%.", "Test the charger and cable and replace the faulty one."],
    "Boot / power": ["Hard reset: hold the power button, then start on a working charger.", "Run start-up repair.", "Update the firmware."],
    "Crash / unexpected restart": ["Find the crashing application in the event log.", "Update or repair it and clear its cache.", "Reinstall it if crashes continue."],
    "Disk space / storage": ["Run disk clean-up (temporary files, caches, old update files).", "Move large user files to cloud storage.", "If still below 15% free, expand or replace the disk."],
    "Driver reinstall": ["Find the failing driver in the error log.", "Roll back or reinstall the approved driver.", "If it recurs on one hardware model, fix that model's driver package."],
    "Freezing / hanging": ["Close the hung task.", "Restart the PC.", "Check memory use and free disk."],
    "Slow / unresponsive": ["Restart if the PC has been up for over a week.", "End heavy processes and remove unneeded start-up programs.", "Free disk space and install pending updates."],
    "Wi-Fi": ["Forget and rejoin the network.", "Reset the network adapter or reinstall its driver.", "Renew the Wi-Fi certificate and sign in again."],
}
BANNED = re.compile(r"\b(language|english|spanish|portuguese|french|german|chinese|japanese|korean|hindi)\b", re.I)
MONTHS = re.compile(r"\b(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.?\s+\d{1,2}\b|\b\d{1,2}\s+(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\b|\b20\d\d\b|\bW\d\d\b|\bISO\b", re.I)
RUNS = re.compile(r"final_v1|kgh_v1|direct_v1|contest|\bLTRH\b|\bB3\b|\.csv\b|\.html\b|\.parquet\b|\.py\b|\.json\b|reports/|results/|docs/|src/|\b23-[A-Z]\b|\b24-[A-Z]\b|\bstep \d", re.I)


def apply_labels() -> None:
    """Action labels for every fix type shown; the note-only reasons and the how-it-works text without a language word (as 23-R)."""
    B.FIX_NAMES.update(V5.GENERIC_NAMES)
    B.FIX_NAMES.update(ACTION)
    V4.NON_FIX.clear()
    V4.NON_FIX.update(V5.NON_FIX_WHY)
    V4.HOW = V4.HOW.replace("Spanish-language notes", "short notes that describe no fix").replace("learning-module notes", "training-course notes")
    assert sorted(V4.NON_FIX) == sorted(NOTE_ONLY)


def visible_text(html: str) -> str:
    t = re.sub(r"<style.*?</style>", " ", html, flags=re.S)
    t = re.sub(r'"rows":\[\[.*?\]\],"reasons"', '"reasons"', t, flags=re.S)         # the page's row data is not shown as such
    t = re.sub(r"<script.*?</script>", " ", t, flags=re.S)
    t = re.sub(r"<[^>]+>", " ", t)
    import html as H
    return re.sub(r"\s+", " ", H.unescape(t))


def check_text(html: str, what: str) -> Dict[str, list]:
    t = visible_text(html)
    res = {"language": BANNED.findall(t), "dates": [m.group(0) for m in MONTHS.finditer(t)], "run_or_path": [m.group(0) for m in RUNS.finditer(t)],
           "pc_key": B.KEY_RE.findall(html), "os": B.OS_RE.findall(t)}
    return {k: v for k, v in res.items() if v}


def load_week15():
    """D (the Main data of week 15 with the validation caches), the models, the status of each list row, the alert tables and the ranker scores. Builds Main_v4.html in the scratch folder."""
    import argparse
    apply_labels()
    captured: Dict[str, object] = {}
    orig = B.build_main

    def capture(D, models, status, week_label, has_page):
        captured.update(D=D, models=models, status=status, week_label=week_label)
        return orig(D, models, status, week_label, has_page)
    B.build_main = capture
    scratch_out = SCRATCH / "v4_tmp"
    rc = V4.main(["--week", "W36", "--cache", str(ROOT / "results" / "dashboard"), "--numbers", str(ROOT / "reports" / "reconcile_v1"),
                  "--figures", str(ROOT / "reports" / "figures_data" / "val"), "--out", str(scratch_out)])
    B.build_main = orig
    assert "D" in captured and rc in (0, 1)
    A = pd.read_parquet(V4.RES / "alerts_w15_all_ltrh.parquet")
    S = np.load(V4.RES / "alerts_w15_all_fix_scores.npy")
    cls = json.loads((V4.RES / "alerts_w15_all_classes.json").read_text())["fixtype"]
    return captured, A, S, cls, scratch_out / "Main_v4.html"
