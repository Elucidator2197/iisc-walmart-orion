"""Static dashboard of the Orion Early Warning list in the agreed design (docs/dashboard_design/Main, PC, Fleet, Results): HTML pages for one validation or test week, no server, no network, no library.

    PYTHONPATH=src python -m dashboard.build --week W36             # reports/dashboard/W36/, masked
    PYTHONPATH=src python -m dashboard.build --week W36 --unmasked   # adds the short salted PC key (never names, serials or users)

Open reports/dashboard/W36/Main.html in a browser (double click). Pages: Main (this week's alerts), PC (one PC; PC_<rank>.html for the top PCs), Fleet (fleet health), Results (how well it works).
The layout, colours and wording are those of the four design files; the styles below are copied from them. Differences: the fonts come from the system (Inter if installed; the design loads it from a font
server, which a no-network page must not do); the "Alert" status column shows what happened in the validation week (a ticket followed or not) because "Fixed early / Read / Sent" need a live system.

Masking is ON by default: a PC is "PC <rank>", hardware models are "Model A, B, ...", no PC key, no name, serial or user appears in any file; operating-system names are never shown (a team whose name
contains one is shown as "Desktop platform team"). The build ends with a scan of every written file for a PC key and removes the pages if one is found in a masked build.

Inputs (aggregates and salted keys only):
  --cache      results/dashboard (lists.parquet, saturdays.parquet, labels.json): the list of the week, with reasons, fix and team suggestions. Step 23-D points this at the test weeks.
  --numbers    reports/reconcile_v1 (step 21-R: every number of the Results page, list_outcomes.csv for the "what happened" column)
  --figures    reports/figures_data/val (gain curve, warning days, funnel, baselines)
  --description docs/build_log/DATA_DESCRIPTION_V1.md and FUNNEL_AND_HOURS.csv (the Fleet page; only training and validation weeks are used)
"""
from __future__ import annotations

import argparse
import html
import json
import re
import shutil
import sys
import textwrap
from pathlib import Path
from typing import Dict, List, Optional

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
ISSUES = ["Slow", "Freezing", "Crash", "Boot / power", "Disk space", "Driver reinstall", "Wi-Fi", "Battery"]
ISSUE_ORDER_DESIGN = [0, 5, 4, 1, 3, 2, 6, 7]                       # the order of the chips in the design
FULL = ["Slow / unresponsive", "Freezing / hanging", "Crash / blue screen / restart", "Boot / power", "Disk space / storage", "Driver reinstall", "Wi-Fi", "Battery / charger"]
FULL_SHOWN = [("Crash / unexpected restart" if f.startswith("Crash / blue screen") else f) for f in FULL]       # FULL is the key of the data files; this is the label that is written on a page or in the CSV
PAGES = [("Main", "This week's alerts"), ("PC", "One PC"), ("Fleet", "Fleet health"), ("Results", "How well it works")]
KEY_RE = re.compile(r"pc_[0-9a-f]{12}")
OS_RE = re.compile(r"\b(windows|macos|mac os|linux|android|ios|chromeos)\b", re.I)
MIN_FREE_GB = 5.0
N_PC_PAGES = 40
PAGE_ROWS = 10
FIRST_WEEK = 22                                                      # the thesis counts weeks from the first training week: week 1 = W22 (W36 = week 15)
EXAMPLE_FIXES = {"FT31", "FT08", "FT13", "FT04", "FT10", "FT25", "FT09", "FT19", "FT15", "FT30", "FT34", "FT16", "FT14"}       # fix types that describe a fix for an issue: the PC page example must have one as its first likely fix
FIX_NAMES = {
    "FT02": "Notes in Spanish (local fixes)",
    "FT03": "Application access or licence fixed",
    "FT04": "Stuck task ended and browser cache cleared",
    "FT05": "Service clean-up with user guidance",
    "FT06": "Problem resolved (general note)",
    "FT08": "Keyboard, battery or boot checked",
    "FT09": "Device configuration setting corrected",
    "FT10": "Storage increased or disk space freed",
    "FT11": "Mouse or peripheral fixed",
    "FT12": "Duplicate ticket or recovery confirmed over chat",
    "FT13": "Power button reset or charger checked",
    "FT14": "Reconnected by following the sign-in steps",
    "FT15": "Language pack reinstalled",
    "FT16": "Unneeded files cleaned up",
    "FT18": "Web setting reset",
    "FT19": "Camera driver fixed for meetings",
    "FT20": "Client app relaunched or updated",
    "FT21": "Charger follow-up with the user",
    "FT22": "Office app licence or storage fixed",
    "FT23": "Headset or microphone fixed",
    "FT24": "Account lock or password reset",
    "FT25": "Live-caption or language feature reinstalled",
    "FT26": "Display or cable reconnected",
    "FT27": "Recovery key used to start the PC",
    "FT28": "Mail or meeting app licence fixed",
    "FT29": "Printer fixed",
    "FT30": "Profile or proxy policy reset",
    "FT31": "Faulty charger or cable replaced",
    "FT32": "Device fixed and working",
    "FT33": "Notes in Spanish (monitor or drive)",
    "FT34": "Unresponsive task closed",
    "FT35": "Learning-module guidance",
    "FT36": "Disk optimisation and clean-up",
    "FT37": "Slow internal tool, signed in again",
    "FT38": "Temporary fix by the team",
    "FT39": "Notes in Spanish (short notes)",
    "FT40": "Configuration changed and PC restarted",
    "FT41": "Browser proxy prompt fixed",
    "FT43": "Path setting fixed",
    "FT45": "PC replaced",
    "FT46": "Settings backed up and reset",
}       # shown on the PC page instead of the code; a code without a name is shown as "Fix type FTnn"
PREFERRED_ISSUES = {3, 4, 7}                                          # Boot / power, Disk space, Battery: their readings move most clearly
VALIDATION_WEEKS = range(32, 37)                                     # W32-W36 = weeks 11-15

# ---- styles copied from the design files
C_TEXT, C_MUTE, C_NAVY, C_BLUE, C_LINE = "#0F172A", "#475569", "#0B2545", "#1D4ED8", "#E2E8F0"
ROOT_STYLE = "font-family: Inter, system-ui, sans-serif; color: #0F172A; background: #F5F8FC; min-height: 100vh"
HEADER = "background: #FFFFFF; border-bottom: 1px solid #E2E8F0; padding: 0 32px; display: flex; flex-wrap: wrap; align-items: center; gap: 28px; min-height: 64px"
MAIN = "max-width: 1376px; margin: 0 auto; padding: 28px 32px 48px; display: flex; flex-direction: column; gap: 24px"
CARD = "background: #FFFFFF; border: 1px solid #E2E8F0; border-radius: 12px; padding: 18px 20px; display: flex; flex-direction: column; gap: 12px"
H1 = "margin: 0; font-size: 26px; font-weight: 700; color: #0B2545"
H2 = "margin: 0; font-size: 16px; font-weight: 600; color: #0F172A"
SUB = "margin: 4px 0 0; font-size: 13px; color: #475569"
BANNER = "margin: 0; font-size: 12px; color: #475569; background: #EFF4FF; border: 1px solid #DBE7FE; padding: 6px 10px; border-radius: 8px"
TH = "padding: 12px 8px; font-weight: 600"
THR = "text-align: left; color: #475569; font-size: 12px; text-transform: uppercase; letter-spacing: 0.04em; background: #F8FAFD"
PILL = "display: inline-block; padding: 4px 10px; border-radius: 999px; font-size: 12px; font-weight: 600; background: #DBE7FE; color: #1E40AF; white-space: nowrap"
CHIP = "display: inline-block; padding: 3px 9px; border-radius: 999px; font-size: 12px; font-weight: 500; background: #F1F5F9; color: #475569; white-space: nowrap"
STATUS = {"good": ("#E7F6EC", "#15803D"), "info": ("#EFF4FF", "#1E40AF"), "none": ("#F1F5F9", "#475569")}
FAMILY = "Inter, system-ui, sans-serif"


def log(m: str) -> None:
    print(m, flush=True)


def esc(x) -> str:
    return html.escape(str(x), quote=True)


def clean(text: str) -> str:
    """No operating-system name on screen."""
    t = OS_RE.sub("", str(text))
    return re.sub(r"\s{2,}", " ", t).replace(" :", ":").strip()


def team_name(name: str) -> str:
    return "Desktop platform team" if OS_RE.search(str(name)) else str(name).strip()


def nearest50(x: float) -> float:
    return round(float(x) / 50.0) * 50.0


def pct(x: float, nd: int = 0) -> str:
    return f"{x:.{nd}f}%"


def chance(p: float) -> str:
    p = float(p) * 100
    return f"{p:.0f}%" if p >= 10 else f"{p:.1f}%" if p >= 1 else f"{p:.2f}%"


def letters(n: int) -> str:
    s = ""
    n += 1
    while n:
        n, r = divmod(n - 1, 26)
        s = chr(65 + r) + s
    return s


# ------------------------------------------------------------------------------------------------ plain words for the reasons (no product, vendor or team name is ever shown)
VENDORS: Dict[str, str] = {}                      # vendor name -> letter (filled from the lists; the name itself is never written)
ISSUE_WORDS = {"Slow / unresponsive": "Slow", "Freezing / hanging": "Freezing", "Crash / blue screen / restart": "Crash", "Boot / power": "Boot", "Disk space / storage": "Disk",
               "Driver reinstall": "Driver", "Wi-Fi": "Wi-Fi", "Battery / charger": "Battery"}
STAT_RE = [("average over the days of the window", "avg"), ("highest day", "max"), ("lowest day", "min"), ("last day with a value", "last"), ("first day with a value", "first"),
           ("day-to-day spread (standard deviation)", "spread"), ("straight-line change per day", "slope"), ("number of days with a value", "ndays"),
           ("largest build-up of days worse than the PC's own median", "buildup"), ("last value minus first value", "delta")]
EVENT_NOUNS = ("events", "entries", "errors", "crashes")


def num(v) -> str:
    v = float(v)
    if abs(v) >= 1000:
        return f"{v:,.0f}"
    if abs(v) >= 100:
        return f"{v:.0f}"
    return f"{v:.3g}"


def days_text(d: float) -> str:
    return "about a year" if 330 <= d <= 400 else f"{num(d)} days"


def vendor_letter(name: str) -> str:
    return f"Maker {letters(VENDORS[name])}" if name in VENDORS else "a maker"


def noun_plain(n: str):
    """(plain noun, unit) of the reading named before the statistic."""
    n = n.strip()
    fixed = {"events, all kinds": ("problem events", ""), "programs with a CPU reading": ("program CPU use", "%"), "programs with a memory reading": ("program memory use", ""), "programs with a crash reading": ("program crashes", ""),
             "GPU load, average (highest card)": ("GPU load of the busiest card", "%"), "GPU load, peak (mean card)": ("GPU peak load", "%"), "GPU samples, total": ("GPU samples", ""), "disk used": ("disk used", "%"),
             "disk free": ("free disk space", " GB"), "disk errors": ("disk errors", ""), "driver error, other code": ("driver errors (other codes)", ""), "uptime": ("days since restart", " days"),
             "network adapters": ("network adapters", ""), "wired interfaces (DHCP)": ("wired network interfaces", ""), "Orion performance score": ("Orion performance score", ""), "battery health": ("battery health", "%"),
             "memory use": ("memory use", "%"), "log entries: Critical": ("critical log entries", "")}
    if n in fixed:
        return fixed[n]
    m = re.match(r"events: (.+)$", n)
    if m:
        return f"{m.group(1)} events", ""
    m = re.match(r"event (\d+)$", n)
    if m:
        return f"event {m.group(1)}", ""
    m = re.match(r"driver error (\d+)$", n)
    if m:
        return f"driver errors (code {m.group(1)})", ""
    m = re.match(r"adapters made by (.+)$", n)
    if m:
        return f"network adapters from {vendor_letter(m.group(1).strip())}", ""
    return n[0].lower() + n[1:] if n else n, ""


def split_stat(meaning: str):
    for phrase, key in STAT_RE:
        i = meaning.find(": " + phrase)
        if i > 0 and meaning[i + 2:].startswith(phrase):
            return meaning[:i], key
    return meaning, None


def plain(meaning, v, fl, yn):
    """(head, value, tail, separator): 'Last ticket' '34 days ago' 'most PCs: about a year'. Same wording rules for every input."""
    t = str(meaning)
    share = f"on {100 * fl:.0f}% of PCs" if yn else ""
    yes = (v >= 0.5) if yn else None
    m = re.match(r"driver no\. (\d+)", t)
    if m:
        return f"Driver {m.group(1)}", "on this PC" if yes else "not on this PC", share, ": "
    m = re.match(r"application no\. (\d+)", t)
    if m:
        return f"App {m.group(1)}", "on this PC" if yes else "not on this PC", share, ": "
    m = re.match(r"days since last ticket: (.+)$", t)
    if m:
        what = "any issue" if m.group(1) == "any issue" else ISSUE_WORDS.get(m.group(1), m.group(1))
        head = "Last ticket" if what == "any issue" else f"Last {what} ticket"
        return head, ("none in the past year" if v >= 365 else f"{num(v)} days ago"), f"most PCs: {days_text(fl)}", " " if v < 365 else ": "
    m = re.match(r"last ticket was: (.+)$", t)
    if m:
        return f"Last ticket was about {ISSUE_WORDS.get(m.group(1), m.group(1))}", "yes" if yes else "no", f"{100 * fl:.0f}% of PCs", ": "
    if t == "days since first seen":
        return "First seen", f"{num(v)} days ago", f"most PCs: {days_text(fl)}", " "
    m = re.match(r"chassis type: (.+)$", t)
    if m:
        return f"Chassis is a {m.group(1)}", "yes" if yes else "no", f"{100 * fl:.0f}% of PCs", ": "
    m = re.match(r"maker: (.+)$", t)
    if m:
        return f"Made by {vendor_letter(m.group(1).strip())}", "yes" if yes else "no", f"{100 * fl:.0f}% of PCs", ": "
    if t == "store PC":
        return "Store PC", "yes" if yes else "no", f"{100 * fl:.0f}% of PCs", ": "
    if t == "the PC has a battery reading in the window":
        return "Has a battery reading", "yes" if yes else "no", f"{100 * fl:.0f}% of PCs", ": "
    if t in ("applications: names changed", "drivers: names changed"):
        return ("Apps" if t.startswith("applications") else "Drivers") + " changed on the PC", num(v), f"most PCs: {num(fl)}", ": "
    if t == "memory size":
        return "Memory size", f"{num(v)} GB", f"most PCs: {num(fl)} GB", ": "
    noun, stat = split_stat(t)
    n, unit = noun_plain(noun)
    U = lambda x: f"{num(x)}{unit}"
    evt = n.endswith(EVENT_NOUNS) or n.startswith("event ")
    if v != v:
        return n[0].upper() + n[1:] + {"avg": ", daily average", "last": " on the last day", "first": " on the first day"}.get(stat, ""), "no value", f"most PCs: {U(fl)}", ": "
    if stat == "ndays":
        return f"Days with {n} on record", num(v), f"most PCs: {num(fl)}", ": "
    if stat == "min" and evt:
        head = f"Fewest {n} on any day"
    elif stat == "max" and evt:
        head = f"Most {n} on any day"
    elif stat == "max" and noun == "disk used":
        head = "Disk used on its fullest day"
    else:
        head = {"avg": f"{n[0].upper() + n[1:]} per day, on average" if evt else f"{n[0].upper() + n[1:]}, daily average", "max": f"{n[0].upper() + n[1:]} on its highest day", "min": f"{n[0].upper() + n[1:]} on its lowest day",
                "last": f"{n[0].upper() + n[1:]} on the last day", "first": f"{n[0].upper() + n[1:]} on the first day", "spread": f"{n[0].upper() + n[1:]}, day-to-day swing", "slope": f"{n[0].upper() + n[1:]}, change per day",
                "buildup": f"{n[0].upper() + n[1:]}: longest run worse than the PC's usual", "delta": f"{n[0].upper() + n[1:]}: change over the window", None: n[0].upper() + n[1:]}[stat]
    if yn:
        return head, "yes" if yes else "no", f"{100 * fl:.0f}% of PCs", ": "
    if stat == "buildup":
        return head, num(v), f"most PCs: {num(fl)}", ": "
    return head, U(v), f"most PCs: {U(fl)}", ": "


def plain_sentence(meaning, v, fl, yn) -> str:
    head, val, tail, sep = plain(meaning, v, fl, yn)
    return clean(f"{head}{sep}{val}" + (f" ({tail})" if tail else ""))


def reading_title(meaning: str) -> str:
    noun, _ = split_stat(str(meaning))
    n, unit = noun_plain(noun)
    u = " (%)" if unit == "%" else " (GB)" if unit.strip() == "GB" else ""
    return clean(f"{n[0].upper() + n[1:]} each day{u}")



# ------------------------------------------------------------------------------------------------ shared page parts
def page(active: str, title: str, week_label: str, body: str, extra_head: str = "") -> str:
    nav = "".join(
        f'<a href="{f}.html" style="color: {"#1D4ED8" if f == active else "#475569"}; font-weight: {600 if f == active else 500}; border-bottom: 2px solid {"#1D4ED8" if f == active else "transparent"}; '
        f'padding: 0 4px; min-height: 64px; display: flex; align-items: center; text-decoration: none; font-size: 14px">{esc(t)}</a>' for f, t in PAGES)
    return (f'<!doctype html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n<title>{esc(title)}</title>\n<meta name="viewport" content="width=device-width, initial-scale=1">\n{extra_head}</head>\n<body>\n'
            '<style>\nbody{margin:0;background:#F5F8FC}\na{color:#1D4ED8}a:hover{color:#1E40AF}\n</style>\n'
            f'<div style="{ROOT_STYLE}">\n<header style="{HEADER}">\n'
            '  <div style="display: flex; align-items: center; gap: 10px; font-weight: 700; font-size: 17px; color: #0B2545">\n'
            '    <span style="width: 30px; height: 30px; border-radius: 8px; background: #1D4ED8; display: flex; align-items: center; justify-content: center">\n'
            '      <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="#FFFFFF" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M3 12h4l3-7 4 14 3-7h4"/></svg>\n'
            '    </span>\n    Orion Early Warning\n  </div>\n'
            f'  <nav aria-label="Pages" style="display: flex; flex-wrap: wrap; gap: 24px; flex: 1 1 auto">\n{nav}\n  </nav>\n'
            '  <label style="display: flex; align-items: center; gap: 8px; font-size: 13px; color: #475569">Week\n'
            f'    <select style="font: inherit; color: #0F172A; background: #FFFFFF; border: 1px solid #CBD5E1; border-radius: 8px; padding: 9px 12px; min-height: 40px"><option>{esc(week_label)}</option></select>\n  </label>\n</header>\n'
            f'<main style="{MAIN}">\n{body}\n</main>\n</div>\n</body>\n</html>\n')


def title_row(h1: str, lead: str, banner: str) -> str:
    return ('<div style="display: flex; flex-wrap: wrap; align-items: flex-end; justify-content: space-between; gap: 12px">\n  <div>\n'
            f'    <h1 style="{H1}">{esc(h1)}</h1>\n    <p style="margin: 6px 0 0; color: #475569; font-size: 15px; max-width: 820px">{esc(lead)}</p>\n  </div>\n  <p style="{BANNER}">{esc(banner)}</p>\n</div>')


def tile(label: str, big: str, small: str, primary: bool = False) -> str:
    bg, bd, lc, vc, sc = ("#1D4ED8", "#1D4ED8", "#DCE6FF", "#FFFFFF", "#DCE6FF") if primary else ("#FFFFFF", "#E2E8F0", "#475569", "#0B2545", "#475569")
    return (f'  <div style="background: {bg}; border: 1px solid {bd}; border-radius: 12px; padding: 18px 20px; display: flex; flex-direction: column; gap: 6px">\n'
            f'    <span style="font-size: 13px; color: {lc}; font-weight: 500">{esc(label)}</span>\n'
            f'    <span style="font-size: 30px; font-weight: 700; color: {vc}; font-variant-numeric: tabular-nums; letter-spacing: -0.01em">{esc(big)}</span>\n'
            f'    <span style="font-size: 12px; color: {sc}">{esc(small)}</span>\n  </div>')


def tiles(items: List[str]) -> str:
    return '<section aria-label="Key numbers" style="display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 16px">\n' + "\n".join(items) + "\n</section>"


def bar_row(label: str, width: float, value: str, cols: str = "112px minmax(0, 1fr) 128px", bold: bool = False, color: str = "#1D4ED8", align_right: bool = True) -> str:
    w = 600 if bold else 400
    return (f'<div style="display: grid; grid-template-columns: {cols}; align-items: center; gap: 12px; font-size: 13px">\n  <span style="font-weight: {w}">{esc(label)}</span>\n'
            f'  <div style="height: 10px; background: #EFF4FF; border-radius: 5px"><div style="width: {max(0, min(100, width)):.1f}%; height: 10px; background: {color}; border-radius: 5px"></div></div>\n'
            f'  <span style="font-variant-numeric: tabular-nums; {"text-align: right; " if align_right else ""}color: #0F172A; font-weight: {w}">{esc(value)}</span>\n</div>')


def card(aria: str, head: str, sub: str, inner: str, extra: str = "") -> str:
    return (f'<section aria-label="{esc(aria)}" style="{CARD}{extra}">\n  <div><h2 style="{H2}">{esc(head)}</h2>' + (f'<p style="{SUB}">{esc(sub)}</p>' if sub else "") + f'</div>\n{inner}\n</section>')


def chips(names: List[str]) -> str:
    return '<div style="display: flex; flex-wrap: wrap; gap: 8px">' + " ".join(f'<span style="{CHIP}">{esc(n)}</span>' for n in names) + " </div>"


# ------------------------------------------------------------------------------------------------ data
class Data:
    def __init__(self, a):
        self.cache, self.num, self.fig = Path(a.cache), Path(a.numbers), Path(a.figures)
        self.labels = json.loads((self.cache / "labels.json").read_text())
        self.sat = pd.read_parquet(self.cache / "saturdays.parquet")
        week = int(a.week.lstrip("Ww"))
        self.week = week
        self.week_no = week - FIRST_WEEK + 1                           # the week number shown on the pages; no calendar date is shown anywhere
        self.day = pd.Timestamp(self.labels["saturdays"][self.labels["weeks"].index(week)])
        allL = pd.read_parquet(self.cache / "lists.parquet")
        for nm in pd.concat([allL[f"r{k}_meaning"] for k in (1, 2, 3)]).dropna().unique():
            m = re.match(r"(?:maker: |adapters made by )(.+?)(?::|$)", nm)
            if m:
                VENDORS.setdefault(m.group(1).strip(), 0)
        for i, v in enumerate(sorted(VENDORS)):
            VENDORS[v] = i
        self.L = allL[allL["day"] == self.day].sort_values("rank").reset_index(drop=True)
        self.L["old_rank"] = self.L["rank"]
        # PCs tied at the same calibrated chance are ordered by their raw (uncalibrated) score, saved by explain_v1; the 1% / 5% membership of the saved list is kept (ties are only reordered inside the same list)
        why = pd.read_parquet(self.cache.parent / "explain_v1" / "why_direct.parquet", columns=["source", "day", "pc_key", "issue", "raw_probability"], filters=[("source", "==", "alert"), ("day", "==", self.day)])
        self.L = self.L.merge(why[["pc_key", "issue", "raw_probability"]], on=["pc_key", "issue"], how="left")
        assert self.L["raw_probability"].notna().all(), "raw score missing for a list row"
        o = np.lexsort((self.L["old_rank"].to_numpy(), -self.L["raw_probability"].to_numpy(), -self.L["score"].to_numpy(), ~self.L["in_W"].to_numpy()))
        self.L = self.L.iloc[o].reset_index(drop=True)
        self.L["rank"] = np.arange(1, len(self.L) + 1)
        self.scored = int(self.sat[self.sat["day"] == self.day]["scored_pcs"].iloc[0])
        self.n1, self.n5 = int(self.L["in_W"].sum()), len(self.L)
        self.fixes = [d["name"] for d in self.labels["fix_labels"]]
        kt = pd.read_parquet(ROOT / "results" / "kg_v1" / "tickets" / "tickets.parquet", columns=["assignment_group", "resolved", "any_target"])
        kt = kt[kt["any_target"] & (pd.to_datetime(kt["resolved"]) < pd.Timestamp("2026-09-07"))]
        cnt = kt["assignment_group"].value_counts()
        order_ = sorted(self.labels["teams"], key=lambda t: (-int(cnt.get(t, 0)), t))      # one fixed letter per assignment group: A = the group with most resolved tickets
        letter = {t: letters(i) for i, t in enumerate(order_)}
        self.teams = [f"Team {letter[t]}" for t in self.labels["teams"]]
        g = lambda n: pd.read_csv(self.num / f"{n}.csv")
        self.lists, self.naming, self.by_issue, self.rule, self.cmp = g("lists"), g("naming"), g("lists_by_issue_1pct"), g("rule_lists"), g("direct_vs_mixed")
        self.year, self.e2e, self.given, self.cal, self.bases = g("per_year"), g("end_to_end"), g("label_given_issue"), g("calibration_top_decile"), g("reconcile_bases")
        self.out = g("list_outcomes")
        self.tot = json.loads((self.num / "totals.json").read_text())
        self.weeks_cov = self.tot["weeks_covered"]

    def lrow(self, model: str, share: float):
        return self.lists[(self.lists["model"] == model) & (self.lists["pct_pcs"] == share)].iloc[0]

    def nrow(self, method: str, group: str = "all"):
        return self.naming[(self.naming["method"] == method) & (self.naming["group"] == group)].iloc[0]

    def week_outcomes(self) -> Dict[int, dict]:
        o = self.out[self.out["week"] == self.week].sort_values(["list_position", "day_after_saturday"])
        res: Dict[int, dict] = {}
        for r in o.itertuples():
            cur = res.get(r.list_position)
            hit = bool(r.issue_in_top3)
            if cur is None or (hit and not cur["hit"]):
                res[r.list_position] = {"hit": hit, "day": int(r.day_after_saturday), "hours": None if pd.isna(r.hours) else float(r.hours), "issue": int(r.first_issue)}
        return res


def status_of(o: Optional[dict]) -> tuple:
    if o is None:
        return "none", "No ticket"
    return ("good", "Ticket followed") if o["hit"] else ("info", "Other issue")


def status_pill(kind: str, text: str) -> str:
    bg, fg = STATUS[kind]
    return f'<span style="display: inline-block; padding: 3px 9px; border-radius: 999px; font-size: 12px; font-weight: 600; background: {bg}; color: {fg}; white-space: nowrap">{esc(text)}</span>'


# ------------------------------------------------------------------------------------------------ Main
def reason_text(r, k: int = 1) -> str:
    if pd.isna(r[f"r{k}_meaning"]):
        return ""
    return plain_sentence(r[f"r{k}_meaning"], r[f"r{k}_value"], r[f"r{k}_fleet"], bool(r[f"r{k}_is_yes_no"]))


def build_main(D: Data, models: Dict[str, str], status: Dict[int, tuple], week_label: str, has_page: int) -> str:
    L = D.L
    d1, d5 = D.lrow("direct", 1.0), D.lrow("direct", 5.0)
    nm = D.nrow("direct")
    yr = D.year[D.year["pct_pcs"] == 1.0].iloc[0]
    tl = tiles([
        tile("Alerts this week", f"{D.n1:,}", f"top 1% of {D.scored:,} PCs scored on the Saturday of week {D.week_no}", True),
        tile("Tickets caught ahead", f"~{d1.tickets_predicted / D.weeks_cov:.0f}", "a week, at the validation rate"),
        tile("Ticket hours caught", f"~{d1.hours_predicted / D.weeks_cov:,.0f} h", f"a week, about {nearest50(yr.hours_per_year_52_weeks):,.0f} h a year"),
        tile("Median warning", f"{d1.median_days_warning:g} days", "before the user raises the ticket"),
        tile("Right issue named", pct(nm.top3_pct), "in the alert's top three")])
    # list data for the page script
    reasons, rid = [], {}
    rows = []
    for r in L.itertuples(index=False):
        rr = L.iloc[len(rows)]
        t = reason_text(rr, 1)
        if t not in rid:
            rid[t] = len(reasons); reasons.append(t)
        kind, _ = status.get(int(rr["rank"]), ("none", ""))
        fx = [int(rr[f"fx_b3_{j}"]) for j in (1, 2, 3)]
        tm = int(rr["tm_b3_1"])
        ch = {"Notebook": 0, "Desktop": 1}.get(rr["chassis"], 2)
        rows.append([int(rr["rank"]), int(rr["issue"]), round(float(rr["score"]), 4), rid[t], fx[0], tm, ch, models[rr["model"]], ["none", "info", "good"].index(kind)])
    chassis_names = ["Notebook", "Desktop", "Other"]
    jdata = json.dumps({"rows": rows, "reasons": reasons, "fix": D.fixes, "teams": D.teams, "issues": ISSUES, "chassis": chassis_names, "n1": D.n1, "npc": has_page}, separators=(",", ":"))
    top = L.iloc[0]
    iss = int(top["issue"])
    msgs = {0: ("Your PC is likely to slow down in the next few days.", "PCs in this state often become slow or unresponsive. A restart and a look at the programs that start with the PC usually helps."),
            1: ("Your PC may freeze or hang in the next few days.", "PCs in this state often stop responding for a while. A restart and closing heavy programs usually helps."),
            2: ("Your PC may restart or crash in the next few days.", "PCs in this state often crash an application or restart on their own. Updating the crashing program usually helps."),
            3: ("Your PC may fail to start or power on properly soon.", "PCs in this state often have trouble starting. Check the power connection and restart."),
            4: ("Your PC is close to running out of disk space.", "PCs in this state often slow down or stop saving files within a few days. A disk cleanup usually fixes it in a few minutes."),
            5: ("A driver on your PC may need to be reinstalled.", "PCs in this state often show driver errors before a device stops working. A driver reinstall usually fixes it."),
            6: ("Your PC may lose its Wi-Fi connection in the next few days.", "PCs in this state often drop the connection. Updating the network driver usually helps."),
            7: ("Your PC battery may soon need attention.", "PCs in this state often lose battery capacity quickly. A battery check usually settles it.")}
    mt, mb = msgs[iss]
    side = (
        f'<section aria-label="Alert preview" style="{CARD}">\n  <div>\n    <h2 style="{H2}">What the user receives</h2>\n    <p style="{SUB}">Alert for PC {int(top["rank"])}, sent Saturday (example wording)</p>\n  </div>\n'
        '  <div style="border: 1px solid #DBE7FE; background: #EFF4FF; border-radius: 10px; padding: 14px 16px; display: flex; flex-direction: column; gap: 8px">\n'
        '    <span style="font-size: 12px; font-weight: 600; color: #1E40AF; text-transform: uppercase; letter-spacing: 0.04em">PC health alert</span>\n'
        f'    <p style="margin: 0; font-size: 14px; font-weight: 600; color: #0B2545">{esc(mt)}</p>\n    <p style="margin: 0; font-size: 13px; color: #334155">{esc(mb)}</p>\n'
        '    <div style="display: flex; flex-wrap: wrap; gap: 8px; padding-top: 4px">\n'
        '      <a href="PC_1.html" style="background: #1D4ED8; color: #FFFFFF; font-size: 13px; font-weight: 600; padding: 10px 14px; border-radius: 8px; text-decoration: none; min-height: 44px; display: inline-flex; align-items: center; box-sizing: border-box">Show me how</a>\n'
        '      <a href="PC_1.html" style="background: #FFFFFF; color: #1E40AF; border: 1px solid #93B4F5; font-size: 13px; font-weight: 600; padding: 10px 14px; border-radius: 8px; text-decoration: none; min-height: 44px; display: inline-flex; align-items: center; box-sizing: border-box">See why</a>\n'
        '    </div>\n  </div>\n  <p style="margin: 0; font-size: 12px; color: #475569">If a ticket is raised anyway, the likely fix and team are already attached to it.</p>\n</section>\n'
        + card("Issues covered", "Issues the alerts cover", "Each PC gets a chance for each issue; the alert names the highest", chips([ISSUES[i] for i in ISSUE_ORDER_DESIGN])) + "\n"
        f'<section aria-label="How the list is made" style="{CARD.replace("gap: 12px", "gap: 10px")}">\n  <h2 style="{H2}">How this list is made</h2>\n'
        '  <ol style="margin: 0; padding-left: 18px; font-size: 13px; color: #334155; display: flex; flex-direction: column; gap: 6px">\n'
        '    <li>Readings from the days before Saturday are summarised per PC.</li>\n    <li>One model per issue gives a calibrated chance of a ticket.</li>\n'
        '    <li>The knowledge graph adds the likely fix and team.</li>\n    <li>The riskiest PCs are alerted with the fix attached.</li>\n  </ol>\n</section>')
    head_btn = ('<div role="group" aria-label="List size" style="display: flex; gap: 4px; background: #F1F5F9; padding: 4px; border-radius: 10px">\n'
                f'  <button id="b1" style="font: inherit; font-size: 13px; font-weight: 600; border: 0; border-radius: 8px; padding: 10px 14px; min-height: 40px; background: #FFFFFF; color: #1E40AF; box-shadow: 0 1px 2px rgba(15,23,42,.12); cursor: pointer">Top 1% · {D.n1:,} PCs</button>\n'
                f'  <button id="b5" style="font: inherit; font-size: 13px; font-weight: 500; border: 0; border-radius: 8px; padding: 10px 14px; min-height: 40px; background: transparent; color: #475569; cursor: pointer">Top 5% · {D.n5:,} PCs</button>\n</div>')
    opts = '<option value="-1">All eight issues</option>' + "".join(f'<option value="{i}">{esc(ISSUES[i])}</option>' for i in ISSUE_ORDER_DESIGN)
    ths = "".join(f'<th style="padding: 12px {"20px" if i in (0, 8) else "8px"}; font-weight: 600">{t}</th>' for i, t in enumerate(["#", "PC", "Likely issue", "Chance", "Main reason", "Likely fix", "Team if needed", "What happened", '<span style="position: absolute; left: -9999px">Open</span>']))
    ties = int((D.L["score"] >= 0.9999).sum())
    tie_note = (f'  <p style="margin: 0; padding: 10px 20px 14px; font-size: 12px; color: #475569; border-top: 1px solid #E2E8F0">The first {ties:,} PCs share a calibrated chance of 100% (the top step of the Driver reinstall calibration); their order inside the tie follows the raw (uncalibrated) score, which still separates them; the calibrated chance is shown as it is.</p>\n') if ties else ""
    table = (f'<section aria-label="Alert list" style="background: #FFFFFF; border: 1px solid #E2E8F0; border-radius: 12px; flex: 999 1 780px; min-width: 0">\n'
             '  <div style="display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 12px; padding: 16px 20px; border-bottom: 1px solid #E2E8F0">\n'
             f'    <div>\n      <h2 style="{H2}">Alert list</h2>\n      <p style="{SUB}">Ranked by each PC\'s highest chance of a ticket in the next 7 days</p>\n    </div>\n'
             f'    <div style="display: flex; flex-wrap: wrap; align-items: center; gap: 12px">\n      {head_btn}\n'
             f'      <label style="display: flex; align-items: center; gap: 8px; font-size: 13px; color: #475569">Issue\n        <select id="fi" style="font: inherit; color: #0F172A; border: 1px solid #CBD5E1; border-radius: 8px; padding: 9px 10px; min-height: 40px; background: #FFFFFF">{opts}</select>\n      </label>\n    </div>\n  </div>\n'
             f'  <div style="overflow-x: auto">\n    <table style="width: 100%; border-collapse: collapse; font-size: 14px; min-width: 900px">\n      <thead>\n        <tr style="{THR}">{ths}</tr>\n      </thead>\n      <tbody id="tb"></tbody>\n    </table>\n  </div>\n'
             '  <div style="display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; gap: 12px; padding: 12px 20px; border-top: 1px solid #E2E8F0; font-size: 13px; color: #475569">\n'
             '    <span id="sh"></span>\n    <span style="display: inline-flex; gap: 16px; align-items: center">'
             '<a href="#" id="pv" style="font-weight: 600; text-decoration: none; display: inline-flex; min-height: 44px; align-items: center">← Previous</a>'
             '<a href="#" id="nx" style="font-weight: 600; text-decoration: none; display: inline-flex; min-height: 44px; align-items: center">Next →</a>'
             f'<a href="alerts_week{D.week_no}.csv" style="font-weight: 600; text-decoration: none; display: inline-flex; min-height: 44px; align-items: center">Download list (CSV)</a></span>\n  </div>\n' + tie_note + '</section>')
    script = ("<script>\nvar D=" + jdata + ";\nvar PAGE=" + str(PAGE_ROWS) + ",lim=D.n1,iss=-1,pg=0;\n"
              "var PILL='" + PILL + "';\nvar ST=[['#F1F5F9','#475569','No ticket'],['#EFF4FF','#1E40AF','Other issue'],['#E7F6EC','#15803D','Ticket followed']];\n"
              "function esc(s){return String(s).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;')}\n"
              "function ml(i){var s='',n=i+1;while(n){var r=(n-1)%26;s=String.fromCharCode(65+r)+s;n=Math.floor((n-1)/26)}return s}\n"
              "function pc(p){return p<0.1?(p*100).toFixed(p<0.01?2:1)+'%':(p*100).toFixed(0)+'%'}\n"
              "function render(){var rs=D.rows.filter(function(r){return r[0]<=lim&&(iss<0||r[1]===iss)});var mx=1;var n=rs.length,pages=Math.max(1,Math.ceil(n/PAGE));if(pg>=pages)pg=pages-1;if(pg<0)pg=0;var a=pg*PAGE,b=Math.min(n,a+PAGE);var h='';\n"
              " for(var i=a;i<b;i++){var r=rs[i],st=ST[r[8]],w=Math.min(100,r[2]*100/0.4*0.9+4);\n"
              "  h+='<tr style=\"border-top: 1px solid #E2E8F0\"><td style=\"padding: 14px 20px; color: #475569; font-variant-numeric: tabular-nums\">'+r[0]+'</td>'\n"
              "  +'<td style=\"padding: 14px 8px\"><div style=\"font-weight: 600; font-variant-numeric: tabular-nums\">PC '+r[0]+'</div><div style=\"font-size: 12px; color: #475569; white-space: nowrap\">'+D.chassis[r[6]]+' · Model '+ml(r[7])+'</div></td>'\n"
              "  +'<td style=\"padding: 14px 8px\"><span style=\"'+PILL+'\">'+esc(D.issues[r[1]])+'</span></td>'\n"
              "  +'<td style=\"padding: 14px 8px\"><div style=\"display: flex; align-items: center; gap: 8px\"><div style=\"width: 72px; height: 6px; background: #EFF4FF; border-radius: 3px\"><div style=\"width: '+Math.min(100,Math.max(3,r[2]*100/0.4))+'%; height: 6px; background: #1D4ED8; border-radius: 3px\"></div></div><span style=\"font-variant-numeric: tabular-nums; font-weight: 600\">'+pc(r[2])+'</span></div></td>'\n"
              "  +'<td style=\"padding: 14px 8px; color: #334155\">'+esc(D.reasons[r[3]])+'</td>'\n"
              "  +'<td style=\"padding: 14px 8px; color: #334155\">Fix type '+esc(D.fix[r[4]])+'</td>'\n"
              "  +'<td style=\"padding: 14px 8px; color: #334155\">'+esc(D.teams[r[5]])+'</td>'\n"
              "  +'<td style=\"padding: 14px 8px\"><span style=\"display: inline-block; padding: 3px 9px; border-radius: 999px; font-size: 12px; font-weight: 600; background: '+st[0]+'; color: '+st[1]+'; white-space: nowrap\">'+st[2]+'</span></td>'\n"
              "  +'<td style=\"padding: 14px 20px\">'+(r[0]<=D.npc?'<a href=\"PC_'+r[0]+'.html\" style=\"font-weight: 600; text-decoration: none; white-space: nowrap; display: inline-flex; min-height: 44px; align-items: center\">Open</a>':'')+'</td></tr>';}\n"
              " document.getElementById('tb').innerHTML=h;document.getElementById('sh').textContent='Showing '+(n?a+1:0).toLocaleString()+'-'+b.toLocaleString()+' of '+n.toLocaleString()+' PCs';\n"
              " document.getElementById('pv').style.visibility=pg>0?'visible':'hidden';document.getElementById('nx').style.visibility=pg<pages-1?'visible':'hidden';}\n"
              "function btn(on,off){on.style.background='#FFFFFF';on.style.color='#1E40AF';on.style.fontWeight=600;on.style.boxShadow='0 1px 2px rgba(15,23,42,.12)';off.style.background='transparent';off.style.color='#475569';off.style.fontWeight=500;off.style.boxShadow='none'}\n"
              "var b1=document.getElementById('b1'),b5=document.getElementById('b5');\n"
              "b1.onclick=function(){lim=D.n1;pg=0;btn(b1,b5);render()};b5.onclick=function(){lim=1e9;pg=0;btn(b5,b1);render()};\n"
              "document.getElementById('fi').onchange=function(){iss=parseInt(this.value);pg=0;render()};\n"
              "document.getElementById('pv').onclick=function(e){e.preventDefault();pg--;render()};document.getElementById('nx').onclick=function(e){e.preventDefault();pg++;render()};\nrender();\n</script>")
    body = (title_row("Who to alert this week", "Every Saturday each PC gets a chance of a support ticket in the next 7 days for eight issues. The PCs most at risk get an alert with the likely fix, before the user has to raise a ticket.",
                      f"Alert count and rows: week {D.week_no}; other tiles: weekly averages over the validation weeks") + "\n" + tl +
            f'\n<div style="display: flex; flex-wrap: wrap; gap: 24px; align-items: flex-start">\n{table}\n<aside style="flex: 1 1 320px; min-width: 0; display: flex; flex-direction: column; gap: 16px">\n{side}\n</aside>\n</div>\n{script}')
    return page("Main", "This week's alerts", week_label, body)


# ------------------------------------------------------------------------------------------------ PC
def clear_change(v: np.ndarray) -> bool:
    """A daily reading shows a clear change over its 43 days when (a) it has a step: at least 5 days in a row at 2x its own 43-day median or more (median above 0), or (b) it has a steady rise: at least 10 days in a row
    that never fall from one day to the next and rise by at least a quarter of the 43-day range (the range being at least a tenth of the median level)."""
    f = v[np.isfinite(v)]
    if len(f) < 14:
        return False
    med, rng = float(np.median(f)), float(f.max() - f.min())
    if med > 0:
        run = 0
        for x in np.where(np.isfinite(v), v >= 2 * med, False):
            run = run + 1 if x else 0
            if run >= 5:
                return True
    if rng > 0 and rng >= 0.1 * abs(med):
        start = None
        for i in range(len(v)):
            if not np.isfinite(v[i]):
                start = None
                continue
            if start is None or not np.isfinite(v[i - 1]) or v[i] < v[i - 1]:
                start = i
            if i - start + 1 >= 10 and v[i] - v[start] >= 0.25 * rng:
                return True
    return False


def series_svg(vals: np.ndarray, label: str) -> str:
    W, H, L, R, T, B = 900, 240, 48, 884, 12, 28
    ok = np.isfinite(vals)
    lo, hi = float(np.nanmin(vals)), float(np.nanmax(vals))
    if hi == lo:                                                       # a flat reading: show it against a zero-based axis
        lo, hi = (0.0, 1.0) if lo == 0 else (lo * 0.9, hi * 1.1)
    else:
        pad = (hi - lo) * 0.1
        lo, hi = lo - pad, hi + pad
    X = lambda i: L + i * (R - L) / (len(vals) - 1)
    Y = lambda v: T + (1 - (v - lo) / (hi - lo)) * (H - T - B)
    o = [f'<svg viewBox="0 0 {W} {H}" width="100%" role="img" aria-label="{esc(label)} over the last 43 days" style="display: block; font-family: {FAMILY}">']
    for g in np.linspace(lo, hi, 5):
        o.append(f'<line x1="{L}" x2="{R}" y1="{Y(g):.1f}" y2="{Y(g):.1f}" stroke="#E2E8F0"/><text x="{L - 8}" y="{Y(g) + 4:.1f}" text-anchor="end" font-size="12" fill="#475569">{g:.3g}</text>')
    pts, seg = [], []
    for i, v in enumerate(vals):
        if np.isfinite(v):
            seg.append(f"{X(i):.1f},{Y(v):.1f}")
        elif seg:
            pts.append(seg); seg = []
    if seg:
        pts.append(seg)
    for s in pts:
        o.append(f'<polyline points="{" ".join(s)}" fill="none" stroke="#1D4ED8" stroke-width="2.5" stroke-linejoin="round"/>')
    last = np.flatnonzero(ok)[-1]
    o.append(f'<circle cx="{X(last):.1f}" cy="{Y(vals[last]):.1f}" r="4.5" fill="#1D4ED8"/>')
    o.append(f'<text x="{L}" y="{H - 6}" font-size="11" fill="#475569">43 days ago</text><text x="{R}" y="{H - 6}" text-anchor="end" font-size="11" fill="#475569">Friday</text></svg>')
    return "".join(o)


def build_pc(D: Data, r, models: Dict[str, str], status: tuple, series, week_label: str, n_ticket_days: int) -> str:
    rank, iss = int(r["rank"]), int(r["issue"])
    kind, stext = status
    sub = f'{esc(r["chassis"])} · Model {letters(models[r["model"]])} · reporting on {n_ticket_days} of the last 43 days · {int(r["tickets_90d"])} past ticket{"s" if int(r["tickets_90d"]) != 1 else ""} in 90 days'
    head = (f'<section aria-label="PC summary" style="background: #FFFFFF; border: 1px solid #E2E8F0; border-radius: 12px; padding: 20px 24px; display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 16px">\n'
            f'  <div style="display: flex; flex-direction: column; gap: 6px">\n    <a href="Main.html" style="font-size: 13px; text-decoration: none; font-weight: 600">← Back to alert list</a>\n'
            f'    <h1 style="{H1}">PC {rank}</h1>\n    <p style="margin: 0; font-size: 14px; color: #475569">{sub}</p>\n  </div>\n'
            '  <div style="display: flex; flex-wrap: wrap; gap: 24px; align-items: center">\n'
            f'    <div><div style="font-size: 12px; color: #475569">Likely issue</div><div style="padding-top: 4px"><span style="{PILL}">{esc(ISSUES[iss])}</span></div></div>\n'
            f'    <div><div style="font-size: 12px; color: #475569">Chance next week</div><div style="font-size: 24px; font-weight: 700; color: #1E40AF; font-variant-numeric: tabular-nums">{chance(r["score"])}</div></div>\n'
            f'    <div><div style="font-size: 12px; color: #475569">What happened</div><div style="padding-top: 4px">{status_pill(kind, stext)}</div></div>\n  </div>\n</section>\n'
            f'<p style="{BANNER}">Validation Saturday; PC name masked. Values show how one alert is explained.</p>')
    # reading chart
    if series is not None:
        title_, vals, note_ = series
        chart = card("Reading trend", f"{title_}, last 43 days", note_, series_svg(vals, title_))
    else:
        chart = card("Reading trend", "Readings, last 43 days", "No daily reading is among the main reasons for this alert", f'<p style="margin: 0; font-size: 13px; color: #334155">The main reasons come from the PC\'s ticket history and what is installed on it, so there is no single daily reading to draw.</p>')
    # why
    pushes = np.array([abs(float(r[f"r{k}_push"])) if not pd.isna(r[f"r{k}_push"]) else 0.0 for k in (1, 2, 3)])
    mx = pushes.max() or 1.0
    why = ""
    for i, k in enumerate((1, 2, 3)):
        if pd.isna(r[f"r{k}_meaning"]):
            continue
        head_, val_, tail_, _ = plain(r[f"r{k}_meaning"], r[f"r{k}_value"], r[f"r{k}_fleet"], bool(r[f"r{k}_is_yes_no"]))
        det = val_ + (f" · {tail_}" if tail_ else "")
        why += (f'<div style="display: grid; grid-template-columns: minmax(0, 1fr) 96px; gap: 12px; align-items: center; padding: 10px 0; border-top: {"0" if i == 0 else "1px solid #E2E8F0"}">\n'
                f'  <div><div style="font-size: 13px; font-weight: 600">{esc(clean(head_))}</div><div style="font-size: 12px; color: #475569">{esc(clean(det))}</div></div>\n'
                f'  <div style="height: 8px; background: #EFF4FF; border-radius: 4px"><div style="width: {100 * pushes[i] / mx:.0f}%; height: 8px; background: #1D4ED8; border-radius: 4px"></div></div>\n</div>\n')
    why_card = (f'<section aria-label="Why this PC" style="background: #FFFFFF; border: 1px solid #E2E8F0; border-radius: 12px; padding: 18px 20px; flex: 1 1 320px; min-width: 0">\n  <h2 style="{H2}">Why this PC is on the list</h2>\n'
                f'  <p style="{SUB} margin-bottom: 8px">Inputs that raised its chance the most</p>\n{why}</section>')
    ps = [float(r[f"p{i}"]) for i in range(8)]
    rows = "".join(bar_row(ISSUES[i], min(100, ps[i] / 0.4 * 100), chance(ps[i]), "120px minmax(0, 1fr) 96px", bold=(i == iss)) for i in sorted(range(8), key=lambda i: -ps[i]))
    by_issue = (f'<section aria-label="Chance by issue" style="{CARD.replace("gap: 12px", "gap: 10px")}; flex: 1 1 320px; min-width: 0">\n'
                f'  <div><h2 style="{H2}">Chance of a ticket next week</h2><p style="{SUB}">Calibrated, for each of the eight issues</p></div>\n{rows}\n</section>')
    # fix, team, graph
    fx = [D.fixes[int(r[f"fx_b3_{j}"])] for j in (1, 2, 3)]
    tm = [D.teams[int(r[f"tm_b3_{j}"])] for j in (1, 2, 3)]
    fix_items = ""
    for j, f in enumerate(fx):
        first = j == 0
        fix_items += (f'<div style="display: flex; gap: 12px; align-items: flex-start; padding: 12px 14px; border: 1px solid {"#93B4F5" if first else "#E2E8F0"}; background: {"#EFF4FF" if first else "#FFFFFF"}; border-radius: 10px">\n'
                      f'  <span style="flex: 0 0 auto; width: 24px; height: 24px; border-radius: 999px; background: {"#1D4ED8" if first else "#E2E8F0"}; color: {"#FFFFFF" if first else "#475569"}; font-size: 12px; font-weight: 700; display: flex; align-items: center; justify-content: center">{j + 1}</span>\n'
                      f'  <div><div style="font-size: 14px; font-weight: 600">{esc(FIX_NAMES.get(f, "Fix type " + f))}</div><div style="font-size: 12px; color: #475569">{["first choice", "second", "third"][j]}</div></div>\n</div>\n')
    fix_card = card("Likely fix", "Likely fix", "Top three: this PC's own last fix, else the most common on its hardware model", fix_items)
    team_li = "".join(f'<li style="display: flex; justify-content: space-between; gap: 12px; padding: 8px 0; border-top: {"0" if j == 0 else "1px solid #E2E8F0"}"><span style="font-weight: {600 if j == 0 else 400}">{esc(t)}</span><span style="color: #475569">{["first choice", "second", "third"][j]}</span></li>' for j, t in enumerate(tm))
    team_card = (f'<section aria-label="Likely team" style="background: #FFFFFF; border: 1px solid #E2E8F0; border-radius: 12px; padding: 18px 20px">\n  <h2 style="{H2}">Team if a ticket opens</h2>\n'
                 f'  <ul style="list-style: none; margin: 8px 0 0; padding: 0; font-size: 13px">{team_li}</ul>\n</section>')
    ml = f"Model {letters(models[r['model']])}"
    fl = textwrap.wrap(FIX_NAMES.get(fx[0], fx[0]), 15) or [fx[0]]
    nh = max(42, 14 * len(fl) + 14)
    fix_node = (f'  <rect x="296" y="{105 - nh / 2:g}" width="108" height="{nh}" rx="8" fill="#EFF4FF" stroke="#1D4ED8"/>'
                + "".join(f'<text x="350" y="{105 - 7 * len(fl) + 14 * j + 10:g}" text-anchor="middle" font-size="12" font-weight="600" fill="#1E40AF">{esc(t)}</text>' for j, t in enumerate(fl)))
    graph = card("Graph path", "How the graph found it", "Strongest path from this PC to the fix",
                 '<svg viewBox="0 0 420 210" width="100%" role="img" aria-label="Graph path from this PC to the likely fix" style="display: block; font-family: ' + FAMILY + '">\n'
                 '  <defs><marker id="pa" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse"><path d="M0 0L10 5L0 10z" fill="#94A3B8"/></marker></defs>\n'
                 '  <g fill="none" stroke="#94A3B8" stroke-width="1.3"><path d="M104 105H150" marker-end="url(#pa)"/><path d="M60 84V56" marker-end="url(#pa)"/><path d="M60 126V154" marker-end="url(#pa)"/><path d="M250 105H296" marker-end="url(#pa)"/><path d="M104 40H200V84" marker-end="url(#pa)"/></g>\n'
                 '  <rect x="16" y="84" width="88" height="42" rx="8" fill="#1D4ED8"/><text x="60" y="110" text-anchor="middle" font-size="13" font-weight="600" fill="#FFFFFF">This PC</text>\n'
                 f'  <rect x="16" y="18" width="88" height="38" rx="8" fill="#FFFFFF" stroke="#E2E8F0"/><text x="60" y="42" text-anchor="middle" font-size="12" fill="#0F172A">{esc(ml)}</text>\n'
                 f'  <rect x="16" y="154" width="88" height="38" rx="8" fill="#FFFFFF" stroke="#E2E8F0"/><text x="60" y="178" text-anchor="middle" font-size="12" fill="#0F172A">{esc(ISSUES[iss])}</text>\n'
                 '  <rect x="150" y="84" width="100" height="42" rx="8" fill="#FFFFFF" stroke="#E2E8F0"/><text x="200" y="102" text-anchor="middle" font-size="12" fill="#0F172A">Past tickets</text><text x="200" y="117" text-anchor="middle" font-size="11" fill="#475569">this PC and model</text>\n'
                 + fix_node + '\n</svg>',
                 "; gap: 8px")
    body = (head + '\n<div style="display: flex; flex-wrap: wrap; gap: 24px; align-items: flex-start">\n<div style="flex: 999 1 640px; min-width: 0; display: flex; flex-direction: column; gap: 16px">\n'
            + chart + '\n<div style="display: flex; flex-wrap: wrap; gap: 16px">\n' + why_card + "\n" + by_issue + '\n</div>\n</div>\n<aside style="flex: 1 1 360px; min-width: 0; display: flex; flex-direction: column; gap: 16px">\n'
            + fix_card + "\n" + team_card + "\n" + graph + "\n</aside>\n</div>")
    return page("PC", f"PC {rank}", week_label, body)


# ------------------------------------------------------------------------------------------------ Fleet
def parse_normal_values(md: Path) -> Dict[str, List[str]]:
    out: Dict[str, List[str]] = {}
    if not md.exists():
        return out
    for ln in md.read_text().splitlines():
        if ln.startswith("| ") and ln.count("|") >= 7:
            c = [x.strip() for x in ln.strip("|").split("|")]
            out[c[0]] = c
    return out


def build_fleet(D: Data, week_label: str, desc: Path, funnel: Path) -> str:
    nv = parse_normal_values(desc)
    want = [("CPU use", "CPU use (% of CPU in use)"), ("Memory use", "Memory use (% of memory in use)"), ("Free disk share", "Free disk (% of main disk)"), ("Orion performance score", "Orion performance score (0-100)"),
            ("Uptime", "Uptime (days since last restart)"), ("Application crashes per day", "Application crashes (per day, telemetry)"), ("Driver error rows per day", "Driver error rows (per day)"), ("Battery health", "Battery health (% of design capacity)")]
    hl = {"Free disk share", "Driver error rows per day"}
    trs = ""
    for nice, key in want:
        c = nv.get(key)
        if not c:
            continue
        rel = re.sub(r"\s*\(n=\d+\)", "", c[5])
        rel = "too few tickets to compare" if "n<30" in c[5] else re.sub(r"\s*\(n<30, indicative\)", "", rel)
        for full, sh in zip(FULL, ISSUES):
            rel = rel.replace(full + ":", sh.split(" /")[0] + ":")
        h = nice in hl
        trs += (f'<tr style="border-top: 1px solid #E2E8F0{"; background: #EFF4FF" if h else ""}">\n  <td style="padding: 12px 20px; font-weight: {600 if h else 500}">{esc(nice)}</td>\n  <td style="padding: 12px 8px; font-variant-numeric: tabular-nums">{esc(c[2])}</td>\n'
                f'  <td style="padding: 12px 8px; font-variant-numeric: tabular-nums; color: #475569">{esc(c[3].replace(" to ", "–"))}</td>\n  <td style="padding: 12px 8px; font-variant-numeric: tabular-nums">{esc(c[4])}</td>\n'
                f'  <td style="padding: 12px 20px; font-variant-numeric: tabular-nums; font-weight: {600 if h else 400}; color: {"#1E40AF" if h else "#0F172A"}">{esc(clean(rel))}</td>\n</tr>\n')
    ths = "".join(f'<th style="padding: 12px {"20px" if i in (0, 4) else "8px"}; font-weight: 600">{t}</th>' for i, t in enumerate(["Reading", "Normal", "Range", "Unusual when", "Week before a ticket vs none"]))
    table = (f'<section aria-label="Normal values" style="background: #FFFFFF; border: 1px solid #E2E8F0; border-radius: 12px; flex: 999 1 720px; min-width: 0">\n'
             '  <div style="padding: 16px 20px; border-bottom: 1px solid #E2E8F0">\n'
             f'    <h2 style="{H2}">What normal looks like, and the week before a ticket</h2>\n    <p style="{SUB}">Fixed sample of 50,000 PCs. Highlighted rows show a clear warning sign before the ticket.</p>\n  </div>\n'
             f'  <div style="overflow-x: auto">\n  <table style="width: 100%; border-collapse: collapse; font-size: 14px; min-width: 700px">\n    <thead><tr style="{THR}">{ths}</tr></thead>\n    <tbody>\n{trs}    </tbody>\n  </table>\n  </div>\n</section>')
    # tickets by issue, training and validation weeks only
    f = pd.read_csv(funnel)
    f = f[(f["table"] == "per issue") & (f["basis"] == "once") & f["scope"].isin(["train W22-W31", "validation W32-W36"])]
    g = f.groupby("issue").agg(n=("tickets", "sum"), h=("total_hours", "sum"), w=("with_resolved_time", "sum"))
    g = g[g.index.isin(FULL)]
    names = dict(zip(FULL, ISSUES))
    rows = ""
    g = g.sort_values("n", ascending=False)
    for iss, r in g.iterrows():
        rows += bar_row(names.get(iss, iss), 100 * r.n / g.n.max(), f"{int(r.n):,} · {r.h / r.w:.0f} h", "112px minmax(0, 1fr) 110px")
    by = card("Tickets by issue", "Tickets by issue, training and validation weeks", "Tickets of the eight issues (weeks 1-15) · mean hours per ticket", rows, "; gap: 10px")
    fam = []
    try:
        import yaml
        fam = [clean(v["label"]) for v in yaml.safe_load((ROOT / "configs" / "mixed_families.yaml").read_text())["families"].values()]
    except Exception:
        pass
    fam_chips = chips(fam[:5] + [f"and {len(fam) - 5} more"]) if len(fam) > 5 else chips(fam)
    fam_card = card("Families", f"{'Twelve' if len(fam) == 12 else len(fam)} reading families watched", "Each family is compared with the PC's own usual and its model", fam_chips, "; gap: 10px")
    sub = nv  # noqa
    t = []
    desc_text = desc.read_text() if desc.exists() else ""
    def find(pat):
        m = re.search(pat, desc_text)
        return m.group(1) if m else None
    rep = find(r"mean (\d+\.?\d*)%, lowest day")
    tl = tiles([
        tile("PCs reporting on a day", f"{float(rep):.0f}%" if rep else "n/a", "of the PC-days of the 50,000-PC sample"),
        tile("Under 10% free disk", find(r"free disk under 10%[^|]*\|[^|]*\|\s*([\d.]+%)") or "n/a", "of PCs in a typical week"),
        tile("Unexpected restart", find(r"unexpected restart \(event 41\)[^|]*\|[^|]*\|\s*([\d.]+%)") or "n/a", "of PCs in a typical week"),
        tile("Application crash", find(r"PCs with an application crash[^|]*\|[^|]*\|\s*([\d.]+%)") or "n/a", "of PCs in a typical week"),
        tile("Driver error", find(r"PCs with a driver error[^|]*\|[^|]*\|\s*([\d.]+%)") or "n/a", "of PCs in a typical week")])
    body = (title_row("Fleet health", "How the PCs look in a typical week, which readings are unusual, and which of them move before a ticket.", "From the data description of the study period") + "\n" + tl +
            f'\n<div style="display: flex; flex-wrap: wrap; gap: 24px; align-items: flex-start">\n{table}\n<aside style="flex: 1 1 360px; min-width: 0; display: flex; flex-direction: column; gap: 16px">\n{by}\n{fam_card}\n</aside>\n</div>')
    return page("Fleet", "Fleet health", week_label, body)


# ------------------------------------------------------------------------------------------------ Results
def build_results(D: Data, week_label: str) -> str:
    nm = D.nrow("direct")
    d = {s: D.lrow("direct", s) for s in (0.1, 0.25, 1.0, 5.0)}
    m = {s: D.lrow("mixed", s) for s in (0.1, 0.25, 1.0, 5.0)}
    gv = D.given
    b3f, b3t = gv[(gv.method == "B3") & (gv.target == "fix")].iloc[0], gv[(gv.method == "B3") & (gv.target == "team")].iloc[0]
    b1f, b1t = gv[(gv.method == "B1") & (gv.target == "fix")].iloc[0], gv[(gv.method == "B1") & (gv.target == "team")].iloc[0]
    tri = pd.read_csv(ROOT / "reports" / "improve_v2" / "i1_validation_hit_rates.csv")
    tri = tri[(tri.model == "stack_lgbm") & tri.tickets.str.startswith("8 issues")]
    tri_t, tri_f = tri[tri.target == "team"].iloc[0], tri[tri.target == "fix"].iloc[0]
    rk_final = pd.read_csv(ROOT / "reports" / "kg_final" / "table_4_8_ranker_at_alert_time.csv")       # the final history-only graph (ranker of GraphH): team first 56.9%; top 3 fix 55.1%, team 74.9%
    rk_t = rk_final[(rk_final["target"] == "right team") & (rk_final["method"] == "LTRH")].iloc[0]
    tl = tiles([
        tile("Right issue in top 3", pct(nm.top3_pct), f"{int(nm.top3_tickets):,} of {int(nm.tickets):,} tickets", True),
        tile("Tickets predicted, 1% list", pct(d[1.0].pct_of_base, 1), f"{int(d[1.0].tickets_predicted)} of {int(nm.tickets):,} · {d[1.0].pct_of_base / 1.0:.0f}× random"),
        tile("Median warning", f"{d[1.0].median_days_warning:g} days", "before the ticket is raised"),
        tile("Right fix in top 3", pct(b3f.pct), "own last fix, else the model's most common"),
        tile("Right team first, at triage", pct(100 * tri_t.hit_at_1, 1), f"from {100 * rk_t.hit_at_1:.1f}% with the alert-time ranker")])
    mx = d[5.0].pct_of_base
    sizes = ""
    for s, lab in ((0.1, "Top 0.1%"), (0.25, "Top 0.25%"), (1.0, "Top 1%"), (5.0, "Top 5%")):
        r = d[s]
        w = 600 if s == 1.0 else 400
        sizes += (f'<div style="display: grid; grid-template-columns: 84px minmax(0, 1fr) 170px; align-items: center; gap: 12px; font-size: 13px">\n  <span style="font-weight: {w}">{lab}</span>\n'
                  f'  <div style="height: 14px; background: #EFF4FF; border-radius: 4px"><div style="width: {100 * r.pct_of_base / mx:.0f}%; height: 14px; background: {"#1D4ED8" if s == 1.0 else "#93B4F5"}; border-radius: 4px"></div></div>\n'
                  f'  <span style="font-variant-numeric: tabular-nums; font-weight: {w}">{r.pct_of_base:.1f}% · {int(r.tickets_predicted)} · {r.pct_of_base / s:.0f}×</span>\n</div>\n')
    c1 = card("List size", "Tickets predicted ahead, by list size", "Share of all tickets · count · times better than a random list", sizes)
    nr = D.naming[(D.naming.method == "direct") & D.naming.group.isin(FULL)].copy()
    nr["order"] = nr["top3_pct"]
    iss_rows = ""
    short = dict(zip(FULL, ISSUES))
    for r in nr.sort_values("order", ascending=False).itertuples():
        iss_rows += bar_row(short[r.group], r.top3_pct, f"{r.top3_pct:.0f}% · {int(r.top3_tickets)} of {int(r.tickets)}")
    c2 = card("By issue", "Right issue in the top three, by issue", "Readings show the fault building up mainly for Disk and Driver", iss_rows, "; gap: 10px")
    stages = [("Most common fix (B1)", b1f.pct, b1t.pct, False), ("Own last fix, else model (B3)", b3f.pct, b3t.pct, False), ("Triage, opening text", 100 * tri_f.hit_at_3, 100 * tri_t.hit_at_3, False)]
    ft = ""
    for name, fx, tmv, _ in stages:
        ft += (f'<div style="display: flex; flex-direction: column; gap: 6px; padding: 8px 0">\n  <span style="font-size: 13px; font-weight: 600">{esc(name)}</span>\n'
               f'  <div style="display: grid; grid-template-columns: 44px minmax(0, 1fr) 52px; gap: 10px; align-items: center; font-size: 12px; color: #475569"><span>Fix</span><div style="height: 10px; background: #EFF4FF; border-radius: 5px"><div style="width: {fx:.1f}%; height: 10px; background: #1D4ED8; border-radius: 5px"></div></div><span style="font-variant-numeric: tabular-nums; color: #0F172A; font-weight: 600">{fx:.1f}%</span></div>\n'
               f'  <div style="display: grid; grid-template-columns: 44px minmax(0, 1fr) 52px; gap: 10px; align-items: center; font-size: 12px; color: #475569"><span>Team</span><div style="height: 10px; background: #EFF4FF; border-radius: 5px"><div style="width: {tmv:.1f}%; height: 10px; background: #93B4F5; border-radius: 5px"></div></div><span style="font-variant-numeric: tabular-nums; color: #0F172A; font-weight: 600">{tmv:.1f}%</span></div>\n</div>\n')
    c3 = card("Fix and team", "Right fix and team in the top three", "Given the right issue in the PC's top three; each stage adds to the one before", ft, "; gap: 4px")
    cm = D.cmp.set_index(["measure", "unit"])

    def cmp_row(label, meas, dv, mv):
        return (f'<tr style="border-top: 1px solid #E2E8F0"><td style="padding: 10px 0">{esc(label)}</td><td style="padding: 10px 8px; font-variant-numeric: tabular-nums; font-weight: 700; color: #1E40AF; text-align: right">{dv:,.0f}</td>'
                f'<td style="padding: 10px 0; font-variant-numeric: tabular-nums; text-align: right; color: #475569">{mv:,.0f}</td></tr>')
    cr = ""
    for lab, key in (("Right issue in top 3", "right issue in top 3"), ("Predicted on the 1% list", "predicted, 1% list"), ("Predicted on the 5% list", "predicted, 5% list")):
        x = cm.loc[(key, "tickets")]
        cr += cmp_row(lab, key, x.direct, x.mixed)
    x = cm.loc[("predicted, 1% list", "hours")]
    cr += cmp_row("Hours predicted, 1% list", "", x.direct, x.mixed)
    x = cm.loc[("predicted, 5% list", "hours")]
    cr += cmp_row("Hours predicted, 5% list", "", x.direct, x.mixed)
    c4 = (f'<section aria-label="Direct against mixed" style="{CARD.replace("gap: 12px", "gap: 8px")}">\n  <div><h2 style="{H2}">Direct against mixed design</h2><p style="{SUB}">Tickets, validation weeks</p></div>\n'
          '  <table style="width: 100%; border-collapse: collapse; font-size: 14px">\n    <thead><tr style="color: #475569; font-size: 12px; text-transform: uppercase; letter-spacing: 0.04em"><th style="text-align: left; padding: 6px 0; font-weight: 600">Measure</th><th style="text-align: right; padding: 6px 8px; font-weight: 600">Direct</th><th style="text-align: right; padding: 6px 0; font-weight: 600">Mixed</th></tr></thead>\n'
          f'    <tbody>{cr}</tbody>\n  </table>\n</section>')
    yr = D.year.set_index("pct_pcs")
    yl = ""
    for j, (s, lab) in enumerate(((0.25, "Top 0.25%"), (1.0, "Top 1%"), (5.0, "Top 5%"))):
        bold = s == 1.0
        yl += (f'<div style="display: flex; justify-content: space-between; padding: 10px 0; border-top: {"0" if j == 0 else "1px solid #E2E8F0"}; font-size: 14px"><span style="font-weight: {600 if bold else 400}">{lab}</span>'
               f'<span style="font-variant-numeric: tabular-nums; font-weight: 700; color: {"#1E40AF" if bold else "#0B2545"}">{nearest50(yr.loc[s, "hours_per_year_52_weeks"]):,.0f} h</span></div>')
    c5 = (f'<section aria-label="Hours" style="{CARD.replace("gap: 12px", "gap: 8px")}; grid-column: span 2">\n  <div><h2 style="{H2}">Support hours predicted ahead, per year</h2><p style="{SUB}">If the validation rate holds for 52 weeks</p></div>\n  {yl}\n</section>')
    body = (title_row("How well it works", "Measured on five validation weeks that no model was trained on. The test weeks are scored once, with the frozen design.", "Validation weeks · tickets of the eight issues") + "\n" + tl +
            f'\n<div style="display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 16px">\n{c1}\n{c2}\n{c3}\n{c4}\n{c5}\n</div>\n'
            f'<p style="{BANNER}">One definition for every number: base = scorable tickets of the 8 issues (the PC was scored that Saturday); a ticket is predicted when its PC was on that Saturday\'s list, one of the ticket\'s issues was in the PC\'s top 3, and the ticket opened in the 7 days after the list day. '
            f'Base {int(nm.tickets):,} tickets, {nm.hours:,.0f} hours. Times random = share of tickets predicted divided by share of PCs alerted. Triage and the earlier-step figures use tickets with a known team (1,305) or a known fix type (970).</p>')
    return page("Results", "How well it works", week_label, body)


# ------------------------------------------------------------------------------------------------ main
def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--week", required=True)
    ap.add_argument("--cache", default=str(ROOT / "results" / "dashboard"))
    ap.add_argument("--numbers", default=str(ROOT / "reports" / "reconcile_v1"))
    ap.add_argument("--figures", default=str(ROOT / "reports" / "figures_data" / "val"))
    ap.add_argument("--description", default=str(ROOT / "docs" / "build_log" / "DATA_DESCRIPTION_V1.md"))
    ap.add_argument("--funnel", default=str(ROOT / "docs" / "build_log" / "FUNNEL_AND_HOURS.csv"))
    ap.add_argument("--out", default=str(ROOT / "reports" / "dashboard"))
    ap.add_argument("--unmasked", action="store_true")
    a = ap.parse_args(argv)
    masked = not a.unmasked
    free = shutil.disk_usage(ROOT).free / 1e9
    if free < MIN_FREE_GB:
        log(f"STOP: free disk {free:.1f} GB under {MIN_FREE_GB:g} GB")
        return 2
    D = Data(a)
    week = f"W{D.week}"
    week_label = f"{'Validation week' if D.week in VALIDATION_WEEKS else 'Week'} {D.week_no} · alerts for the next 7 days"
    out = Path(a.out) / week
    out.mkdir(parents=True, exist_ok=True)
    freq = D.L["model"].value_counts()
    models = {m: i for i, m in enumerate(freq.index)}
    oc = D.week_outcomes()
    status = {int(rk): status_of(oc.get(int(ok))) for rk, ok in zip(D.L["rank"], D.L["old_rank"])}
    followed = next((k for k in sorted(status) if status[k][0] == "good"), 1)       # fallback: the highest-ranked PC whose ticket followed
    first_fix = {int(k): D.fixes[int(f)] for k, f in zip(D.L["rank"], D.L["fx_b3_1"])}
    follow1 = D.L[D.L["rank"].map(lambda k: status[int(k)][0] == "good" and first_fix[int(k)] in EXAMPLE_FIXES)]       # 5% list rows whose ticket followed and whose first likely fix is on the list (candidates for the PC page)
    # daily readings of the top PCs (one light read of the daily tables; only if the series can be loaded)
    series: Dict[int, tuple] = {}
    changing: Dict[int, tuple] = {}
    ndays: Dict[int, int] = {}
    try:
        import duckdb
        from ew.direct_daily import features as F
        plan = F.Plan(gap=1)
        con = duckdb.connect()
        con.execute("SET memory_limit='2GB'; SET threads=1")
        top = pd.concat([D.L.head(N_PC_PAGES), follow1]).drop_duplicates("rank").reset_index(drop=True)
        A = F.load_arrays(con, plan, top["pc_key"].to_numpy(dtype=object), D.day - pd.Timedelta(days=43), D.day - pd.Timedelta(days=1))
        FALLBACK = {0: ("telemetry", "perf_score", "Orion performance score each day"), 4: ("telemetry", "disk_pct", "Disk used each day (%)"), 5: ("drverr", "de_error_rows", "Driver error rows each day")}
        for i, r in top.iterrows():
            k = next((k for k in (1, 2, 3) if r[f"r{k}_input"] in plan.src), None)
            if k is not None:
                sn, col, _ = plan.src[r[f"r{k}_input"]]
                v = A[sn][i, :, plan.cols[sn].index(col)]
                if np.isfinite(v).any():
                    series[int(r["rank"])] = (reading_title(r[f"r{k}_meaning"]), v, "The reading behind the alert, one value a day (a gap is a day with no reading)")
            elif int(r["issue"]) in FALLBACK and FALLBACK[int(r["issue"])][0] in A and FALLBACK[int(r["issue"])][1] in plan.cols[FALLBACK[int(r["issue"])][0]]:
                sn, col, title = FALLBACK[int(r["issue"])]
                v = A[sn][i, :, plan.cols[sn].index(col)]
                if np.isfinite(v).any():
                    series[int(r["rank"])] = (title, v, "The reading most tied to this issue (it is not among this alert's three main reasons); one value a day, a gap is a day with no reading")
            ndays[int(r["rank"])] = int(np.isfinite(A["telemetry"][i, :, 0]).sum()) if "telemetry" in A else 0
            if int(r["rank"]) in set(follow1["rank"]):          # a daily reading among the three reasons that shows a clear change
                for k2 in (1, 2, 3):
                    if r[f"r{k2}_input"] in plan.src:
                        sn2, col2, _ = plan.src[r[f"r{k2}_input"]]
                        v2 = A[sn2][i, :, plan.cols[sn2].index(col2)]
                        if clear_change(v2):
                            changing.setdefault(int(r["rank"]), (reading_title(r[f"r{k2}_meaning"]), v2, "The reading behind the alert, one value a day (a gap is a day with no reading)"))
                            break
        hit = [int(k) for k in follow1["rank"] if int(k) in changing]
        iss_of = dict(zip(D.L["rank"].astype(int), D.L["issue"].astype(int)))
        pref = [k for k in hit if iss_of[k] in PREFERRED_ISSUES]       # Disk space, Battery, Boot / power first; otherwise the highest-ranked PC that passes
        if hit:
            followed = min(pref) if pref else min(hit)
            series[followed] = changing[followed]
            above = D.L[D.L["rank"] < followed]
            ak = [int(k) for k in above["rank"]]
            n_tk = sum(1 for k in ak if status[k][0] == "good")
            n_fx = sum(1 for k in ak if status[k][0] == "good" and first_fix[k] in EXAMPLE_FIXES)
            n_ch = sum(1 for k in ak if k in changing)
            lst = "1%" if bool(D.L.loc[D.L["rank"] == followed, "in_W"].iloc[0]) else "5%"
            log(f"PC page: rank {followed} on the {lst} list ({ISSUES[iss_of[followed]]}); {len(ak)} higher-ranked PCs skipped: {len(ak) - n_tk} no ticket followed, {n_tk - n_fx} followed but first fix outside the list, {n_fx - n_ch} right fix but no clear daily reading, {n_ch} passing but not a preferred issue; passing PCs on the 5% list: {len(hit)}, of them preferred issue: {len(pref)}")
    except Exception as e:                                             # the pages still build without the daily readings
        log(f"daily readings not loaded ({type(e).__name__}: {e}); PC pages show no trend")
    pages = {"Main": build_main(D, models, status, week_label, N_PC_PAGES), "Fleet": build_fleet(D, week_label, Path(a.description), Path(a.funnel)), "Results": build_results(D, week_label)}
    for _, r in pd.concat([D.L.head(N_PC_PAGES), D.L[D.L["rank"] == followed]]).drop_duplicates("rank").iterrows():
        k = int(r["rank"])
        pages[f"PC_{k}"] = build_pc(D, r, models, status[k], series.get(k), week_label, ndays.get(k, 0))
    pages["PC"] = pages[f"PC_{followed}"]
    for n, h in pages.items():
        (out / f"{n}.html").write_text(h)
    # masked CSV of the 5% list
    csv = pd.DataFrame({"list_position": D.L["rank"], "top_1pct": D.L["in_W"], "likely_issue": [FULL_SHOWN[i] for i in D.L["issue"]], "chance": D.L["score"].round(5), "likely_fix_type": [D.fixes[int(i)] for i in D.L["fx_b3_1"]],
                        "team_first_choice": [D.teams[int(i)] for i in D.L["tm_b3_1"]], "what_happened": [status[int(r)][1] for r in D.L["rank"]]})
    if not masked:
        csv.insert(1, "pc_key_short", D.L["pc_key"].str[3:11])
    for old in out.glob("alerts_W*.csv"):                              # the file name used to carry the W-number
        old.unlink()
    csv.to_csv(out / f"alerts_week{D.week_no}.csv", index=False)
    bad = [p.name for p in out.rglob("*") if p.is_file() and masked and KEY_RE.search(p.read_text(errors="ignore"))]
    osn = [p.name for p in out.rglob("*") if p.is_file() and p.suffix in (".html", ".csv") and OS_RE.search(p.read_text(errors="ignore").replace("operating-system", ""))]
    if bad or osn:
        for p in out.rglob("*.html"):
            p.unlink()
        log(f"STOP: PC key in {bad}; operating-system name in {osn}; pages removed")
        return 1
    size = sum(p.stat().st_size for p in out.rglob("*") if p.is_file()) / 1e6
    log(f"{week} ({D.day.date()}): {D.n5:,} list rows, {D.n1:,} on the 1% list; {'masked' if masked else 'UNMASKED'}; {len(pages)} pages, {len(series)} with a trend, {size:.1f} MB -> {out}/Main.html")
    return 0


if __name__ == "__main__":
    sys.exit(main())
