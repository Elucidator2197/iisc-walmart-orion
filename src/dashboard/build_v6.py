"""Step 25-A: dashboard v6, the four pages as printed in the thesis (Section 4.10). New file; build.py ... build_v5.py, the 24-L scripts and the 23-T page are not edited.

    PYTHONPATH=src nice -n 19 .venv/bin/python -m dashboard.build_v6 [--out reports/p_25a/dashboard_v6]

Delivery (as v5): static HTML pages, no server. Open reports/p_25a/dashboard_v6/Main_v6.html in a browser (the pages find each other by relative links and read alerts_data.js / pc_data.js beside them).
    Main_v6.html   This week's alerts   (image 4.7 a and b)      PC_v6.html       One PC                (images 4.8 a and b)
    Fleet_v6.html  Fleet health         (image 4.9)              Results_v6.html  How well it works     (image 4.10)
Address: Main_v6.html#week=15&rows=1971 opens validation week 15 at rows 1,971-1,980; the selector offers validation weeks 11-15.

What is copied from where (the thesis images were made by 24-L, docs/build_log/DASH_24L_scripts/):
    CSS, tile / card / chip / bar markup, the chart, the graph, the tables      <- l4_render.py (copied; the 24-L page text is changed only where the thesis changed it, see P_25A.md)
    page data of the list rows (reason text, "Reading:" line, mask maps)         <- l2_data.py (copied, made to run for the five validation weeks)
    display rule for fix suggestions                                             <- l1_rule.py output, read from reports/dash_24l/item1_fix_rule_per_issue.csv (saved)
    action names of the fix types, standard steps, example-PC rule               <- DASH_24D_scripts/d_common.py, d1_pick.py (copied)
    Figure 3.15 / 4.5 numbers                                                    <- the saved files that l4_render.py read (reports/normals_23t, reports/dash_24l/_facts_l3.json, reports/e2e_24e, reports/reconcile_v1)
Nothing is fitted, scored or pulled. Week 15 uses the saved ranker scores (results/kgh_v1/alerts_w15). The ranker was scored on week 15 only: for weeks 11-14 the fix and team columns come from the saved
baseline columns of results/dashboard/lists.parquet (fx_b3_*, tm_b3_*, three choices) and say "baseline's #N" instead of "ranker's #N".
No result number is typed in this file: every number on the pages is read from a saved file when the pages are built (layout constants are named in LAYOUT below).
"""
from __future__ import annotations

import argparse
import html as htmllib
import json
import math
import re
import shutil
import sys
from pathlib import Path
from types import SimpleNamespace
from typing import Dict, List, Optional

import numpy as np
import pandas as pd

from dashboard import build as B
from dashboard import build_v5 as V5

ROOT = B.ROOT
OUT_DEFAULT = ROOT / "reports" / "p_25a" / "dashboard_v6"
RES = ROOT / "results" / "kgh_v1" / "alerts_w15"
D24 = ROOT / "reports" / "dash_24d"
L24 = ROOT / "reports" / "dash_24l"
WEEKS_SHOWN = list(range(B.VALIDATION_WEEKS.start, B.VALIDATION_WEEKS.stop))            # ISO-style week ids 32..36 = validation weeks 11..15
SHOWN_NO = {iso: iso - B.FIRST_WEEK + 1 for iso in WEEKS_SHOWN}
LAST_SHOWN = max(SHOWN_NO.values())
LAYOUT = {"page_px_narrow": 960, "page_px_wide": 1300, "rows_per_page": B.PAGE_ROWS, "kept_list_pct": 1.0, "list_sizes_pct": (0.1, 0.25, 1.0, 5.0), "weeks_per_year": 52, "highlight_fraction_of_range": 0.25,
          "chance_bar_axis_min": 0.04, "share_bar_axis": 0.5, "window_days": 7, "chart_days": 43}
NOTE_ONLY = ["FT02", "FT33", "FT39", "FT06", "FT38", "FT32", "FT35", "FT12", "FT21"]
LETTERS = [c for c in "BCDEFGHIJKLMNOPQRSTUVWYZ"]

# ------------------------------------------------------------------------------------------------ labels and steps (copied from 24-D d_common.py, lines 31-90)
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
# wording of the example alert message, one pair per issue (Disk space, Driver reinstall and Slow are the 24-L wording; the other five are written in the same style)
MESSAGE = {
    "Slow": ("Your PC may be getting slow.", "PCs in this state often become unresponsive before a ticket is raised."),
    "Freezing": ("Your PC may start freezing.", "PCs in this state often hang or stop responding before a ticket is raised."),
    "Crash": ("Your PC may crash or restart without warning.", "PCs in this state often crash or restart unexpectedly before a ticket is raised."),
    "Boot / power": ("Your PC may have trouble starting up.", "PCs in this state often fail to boot or lose power before a ticket is raised."),
    "Disk space": ("The disk on your PC may be running out of space.", "PCs in this state often slow down or fail to update before a ticket is raised."),
    "Driver reinstall": ("A driver on your PC may need to be reinstalled.", "PCs in this state often show driver errors before a device stops working."),
    "Wi-Fi": ("Your PC's Wi-Fi connection may be unreliable.", "PCs in this state often drop the connection before a ticket is raised."),
    "Battery": ("The battery of your PC may be wearing out.", "PCs in this state often stop holding a charge before a ticket is raised."),
}
BANNED = re.compile(r"\b(language|english|spanish|portuguese|french|german|chinese|japanese|korean|hindi)\b", re.I)


def esc(x) -> str:
    return htmllib.escape(str(x), quote=True)


def log(m: str) -> None:
    print(m, flush=True)


# ------------------------------------------------------------------------------------------------ number words (24-L l2_data.py / l4_render.py: two significant figures)
def sig2(v) -> str:
    v = float(v)
    if v == 0:
        return "0"
    d = 1 - int(math.floor(math.log10(abs(v))))
    r = round(v, d)
    if abs(r) >= 100:
        return f"{int(round(r)):,}"
    s = f"{r:.{max(d, 0)}f}"
    return s.rstrip("0").rstrip(".") if "." in s else s


def pct2(x: float) -> str:                                      # x in percent
    return "<0.01%" if x < 0.01 else sig2(x) + "%"


def chance2(p) -> str:                                          # p a probability
    return pct2(100 * float(p))


B.num = sig2
B.days_text = lambda d: f"{int(round(d))} days"
B.FIX_NAMES.update(V5.GENERIC_NAMES)
B.FIX_NAMES.update(ACTION)


# ------------------------------------------------------------------------------------------------ the CSS and page shell (24-L l4_render.py CSS, copied; the .top / .pager / .col rules are new)
CSS = """
:root{--bg:#F5F8FC;--card:#fff;--line:#E2E8F0;--ink:#0F172A;--mut:#475569;--blue:#1D4ED8;--pale:#EFF4FF;--soft:#DBE7FE;--deep:#1E40AF;--green:#15803D;--greenbg:#E7F6EC;--grey:#F1F5F9}
@media (prefers-color-scheme: dark){:root:not([data-theme="light"]){--bg:#0B1220;--card:#111A2E;--line:#25324B;--ink:#E6EDF7;--mut:#A9B6CC;--blue:#7AA2FF;--pale:#16223D;--soft:#1B2B52;--deep:#A9C2FF;--green:#6EE7A0;--greenbg:#12301F;--grey:#1A2438}}
*{box-sizing:border-box}html{font-size:15px}
body{margin:0;background:var(--bg);color:var(--ink);font:15px/1.35 Inter,system-ui,-apple-system,"Segoe UI",sans-serif;-webkit-font-smoothing:antialiased}
.wrap{padding:16px;display:flex;flex-direction:column;gap:14px}
.card{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:16px 18px}
h1{margin:0;font-size:28px;line-height:1.15}h2{margin:0;font-size:19px;line-height:1.2}
.sub{margin:3px 0 0;color:var(--mut);font-size:15px}
.tiles{display:grid;gap:12px}
.tile{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:14px 16px;display:flex;flex-direction:column;gap:3px}
.tile.p{background:var(--blue);border-color:var(--blue);color:#fff}.tile.p .l,.tile.p .s{color:#E4ECFF}
.tile .l{color:var(--mut);font-weight:600}.tile .b{font-size:27px;font-weight:700;letter-spacing:-.01em;font-variant-numeric:tabular-nums;line-height:1.1}.tile .s{color:var(--mut)}
table{border-collapse:collapse;width:100%}th{text-align:left;font-weight:700;color:var(--mut);background:var(--grey);padding:9px 8px;vertical-align:bottom;font-size:15px}
td{padding:6px 8px;vertical-align:top;border-top:1px solid var(--line);font-size:15px}
.pill{display:inline-block;padding:2px 9px;border-radius:999px;font-weight:600;background:var(--soft);color:var(--deep);font-size:15px;line-height:1.3}
.st{display:inline-block;padding:2px 9px;border-radius:999px;font-weight:600;background:var(--grey);color:var(--mut);font-size:15px;line-height:1.3}.st.good{background:var(--greenbg);color:var(--green)}
.mut{color:var(--mut)}.num{font-variant-numeric:tabular-nums}
.bar{height:12px;background:var(--pale);border-radius:5px;overflow:hidden}.bar i{display:block;height:12px;background:var(--blue);border-radius:5px}.bar.l i{background:#93B4F5}
.row{display:grid;align-items:center;gap:10px}
.step{display:flex;gap:12px;align-items:flex-start;padding:9px 12px;border:1px solid var(--line);border-radius:10px;background:var(--card)}
.step.f{border-color:#93B4F5;background:var(--pale)}
.n{flex:0 0 auto;width:26px;height:26px;border-radius:999px;background:var(--line);color:var(--mut);font-weight:700;display:flex;align-items:center;justify-content:center}.step.f .n{background:var(--blue);color:#fff}
.alertbox{background:var(--pale);border:1px solid var(--soft);border-radius:12px;padding:14px 16px}
.btn{display:inline-block;padding:7px 14px;border-radius:8px;font-weight:600;background:var(--blue);color:#fff;margin-right:8px}.btn.o{background:var(--card);color:var(--blue);border:1px solid #93B4F5}
.top{height:56px;background:var(--card);border-bottom:1px solid var(--line);display:flex;align-items:center;gap:20px;padding:0 16px}
.top .brand{font-weight:700;font-size:19px;white-space:nowrap}
.top nav{display:flex;gap:4px;flex:1 1 auto}
.top nav a{color:var(--mut);text-decoration:none;font-weight:600;padding:7px 10px;border-radius:8px;white-space:nowrap}
.top nav a.on{background:var(--soft);color:var(--deep)}
.top label{display:flex;align-items:center;gap:8px;color:var(--mut);font-weight:600;white-space:nowrap}
.top select{font:inherit;font-weight:600;color:var(--ink);background:var(--card);border:1px solid var(--line);border-radius:8px;padding:5px 8px}
.col{margin:0 auto}
.pager{height:36px;display:flex;align-items:center;justify-content:space-between;padding:0 16px;color:var(--mut)}
.pager button{font:inherit;font-weight:600;color:var(--blue);background:var(--card);border:1px solid #93B4F5;border-radius:8px;padding:3px 12px;cursor:pointer}
.pager button:disabled{color:var(--mut);border-color:var(--line);cursor:default}
"""

TABS = [("Main_v6.html", "This week's alerts"), ("PC_v6.html", "One PC"), ("Fleet_v6.html", "Fleet health"), ("Results_v6.html", "How well it works")]
SHELL_JS = """
(function(){
  var P=new URLSearchParams(location.hash.slice(1)), sel=document.getElementById('wk');
  window.orionHash=function(){return new URLSearchParams(location.hash.slice(1))};
  window.orionWeek=function(){var w=parseInt(orionHash().get('week'),10);var ok=Array.prototype.map.call(sel.options,function(o){return parseInt(o.value,10)});return ok.indexOf(w)>=0?w:parseInt(sel.getAttribute('data-default'),10)};
  function snap(){var r=document.querySelectorAll('.wrap');r.forEach(function(e){e.style.minHeight=''});r.forEach(function(e){e.style.minHeight=Math.ceil(e.getBoundingClientRect().height)+'px'})}
  function links(){var w=orionWeek();sel.value=String(w);document.querySelectorAll('.top nav a').forEach(function(a){a.href=a.getAttribute('data-page')+'#week='+w});snap()}
  window.orionLinks=links;
  sel.addEventListener('change',function(){location.hash='week='+sel.value;});
})();
"""


def top_bar(active: str, weeks: List[int], default: int) -> str:
    nav = "".join(f'<a href="{p}" data-page="{p}"{" class=on" if p == active else ""}>{esc(t)}</a>' for p, t in TABS)
    opts = "".join(f'<option value="{w}"{" selected" if w == default else ""}>Week {w}</option>' for w in weeks)
    return (f'<header class="top"><span class="brand">Orion Early Warning</span><nav>{nav}</nav>'
            f'<label>Validation week <select id="wk" data-default="{default}">{opts}</select></label></header>')


def page(active: str, title: str, width: int, body: str, weeks: List[int], default: int, scripts: str = "", head_js: str = "") -> str:
    return (f'<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width={width}"><title>{esc(title)}</title><style>{CSS}</style></head>'
            f'<body>{top_bar(active, weeks, default)}<main class="col" style="width:{width}px">{body}</main>{head_js}<script>{SHELL_JS}</script>{scripts}</body></html>')


def tile(label, big, sub, primary=False) -> str:
    return f'<div class="tile{" p" if primary else ""}"><span class="l">{label}</span><span class="b">{big}</span><span class="s">{sub}</span></div>'


def pill(t) -> str:
    return f'<span class="pill">{esc(t)}</span>'


def region(rid: str, inner: str, width: int) -> str:
    return f'<div class="wrap" id="{rid}" style="width:{width}px">{inner}</div>'


# ------------------------------------------------------------------------------------------------ saved inputs shared by all pages
class Ctx:
    """Saved results read once: the week-15 ranker scores, the display rule, the registry, the masks."""

    def __init__(self):
        from ew.core import paths
        from ew.direct_daily import features as F
        from ew.kg import settings as KS
        self.F, self.KS, self.paths = F, KS, paths
        self.plan = F.Plan(gap=1)
        self.A = pd.read_parquet(RES / "alerts_w15_all_ltrh.parquet")
        self.S = np.load(RES / "alerts_w15_all_fix_scores.npy")
        cj = json.loads((RES / "alerts_w15_all_classes.json").read_text())
        self.cls, self.team_classes = cj["fixtype"], cj["team"]
        self.real = set(self.cls) - set(NOTE_ONLY)
        self.kidx = pd.Series(np.arange(len(self.A)), index=pd.MultiIndex.from_frame(self.A[["pc_key", "issue"]]))
        rule = pd.read_csv(L24 / "item1_fix_rule_per_issue.csv")
        self.shown = {int(i): set(g.loc[g["passes"], "code"]) for i, g in rule.groupby("issue_index")}
        self.t_hist = pd.read_parquet(KS.root() / "tickets" / "tickets.parquet", columns=["opened", "any_target"])
        self.first_ticket = self.t_hist.loc[self.t_hist["any_target"], "opened"].min()
        self.registry = pd.read_parquet(paths.get_fleet_store() / "pcs.parquet", columns=["pc_key", "model", "chassis_type"]).drop_duplicates("pc_key").set_index("pc_key")
        self.top_model = pd.read_csv(ROOT / "reports" / "examiner_21q" / "q8_top_models_driver.csv")["model"].iloc[0]
        self.label = lambda c: B.FIX_NAMES.get(c, c)

    def daily(self, name) -> bool:
        return name in self.plan.src


def mask_models(ctx: Ctx, lists: Dict[int, pd.DataFrame]) -> Dict[str, str]:
    """Hardware-model letters. The five models on the thesis images keep the 24-L letters (B-E by the number of week-15 alerts, A and X skipped; hardware model X = the model with most Driver reinstall tickets);
    every other model on the five lists gets the next letters in order of its alerts over the five weeks (ties by the registry's own order of appearance), so that a model keeps one letter on every page."""
    L = lists[WEEKS_SHOWN[-1]]
    pick = json.loads((D24 / "_pick.json").read_text())
    needed = set(L["model"].iloc[1970:1980]) | {L["model"].iloc[pick["row"]]}
    cnt = L["model"].value_counts()
    mask = {ctx.top_model: "Hardware model X"}
    thesis = [m for m in cnt.index if m != ctx.top_model and m in needed]
    for m, ch in zip(thesis, LETTERS):
        mask[m] = f"Model {ch}"
    allc = pd.concat([lists[w]["model"] for w in WEEKS_SHOWN]).value_counts()
    rest = [m for m in allc.index if m not in mask]
    seq = LETTERS[len(thesis):] + [B.letters(i) for i in range(26, 26 + len(rest))]
    for m, ch in zip(rest, seq):
        mask[m] = f"Model {ch}"
    assert len(set(mask.values())) == len(mask) and "Model A" not in mask.values() and "Model X" not in mask.values()
    return mask


# ------------------------------------------------------------------------------------------------ one week of list rows (24-L l2_data.py row_dict, generalised)
class Interner:
    def __init__(self):
        self.items, self.ix = [], {}

    def __call__(self, s) -> int:
        if s is None:
            return -1
        if s not in self.ix:
            self.ix[s] = len(self.items)
            self.items.append(s)
        return self.ix[s]


def week_frame(iso: int, args: SimpleNamespace):
    D = B.Data(SimpleNamespace(cache=args.cache, numbers=args.numbers, figures=args.figures, week=f"W{iso}"))
    oc = D.week_outcomes()
    status = {int(rk): B.status_of(oc.get(int(ok))) for rk, ok in zip(D.L["rank"], D.L["old_rank"])}
    L = D.L[D.L["in_W"]].reset_index(drop=True)
    assert (L["rank"].to_numpy() == np.arange(1, len(L) + 1)).all()
    return D, L, status


def reason_parts(ctx: Ctx, n_hist: int, r, k: int):
    meaning, v, fl, yn = r[f"r{k}_meaning"], r[f"r{k}_value"], r[f"r{k}_fleet"], bool(r[f"r{k}_is_yes_no"])
    t = str(meaning)
    m = re.match(r"driver no\. (\d+)", t)
    if m:
        return "Installed driver", f"Driver {m.group(1)} {'present' if v >= 0.5 else 'missing'}", f"on {pct2(100 * fl)[:-1]}% of PCs"
    m = re.match(r"application no\. (\d+)", t)
    if m:
        return "Installed software", f"App {m.group(1)} {'present' if v >= 0.5 else 'missing'}", f"on {pct2(100 * fl)[:-1]}% of PCs"
    m = re.match(r"days since last ticket: (.+)$", t)
    if m:
        what = "any issue" if m.group(1) == "any issue" else B.ISSUE_WORDS.get(m.group(1), m.group(1))
        head = "Last ticket" if what == "any issue" else f"Last {what} ticket"
        val = f"none in the last {n_hist} days" if v >= 365 else f"{int(round(v))} days ago"
        tail = f"most PCs: no ticket in the last {n_hist} days" if fl >= 330 else f"most PCs: {int(round(fl))} days"
        return head, val, tail
    h, v_, tl, sep = B.plain(meaning, v, fl, yn)
    return B.clean(h), B.clean(v_), B.clean(tl)


def reason_line(ctx: Ctx, n_hist: int, r, k: int) -> str:
    h, v_, tl = reason_parts(ctx, n_hist, r, k)
    if h in ("Installed driver", "Installed software"):
        return f"{h}: {v_}" + (f" ({tl})" if tl else "")
    sep = " " if (h.startswith("Last ") and h.endswith("ticket") and "ago" in v_) else ": "
    return f"{h}{sep}{v_}" + (f" ({tl})" if tl else "")


def shown_fix(ctx: Ctx, codes_in_order, issue: int, n: int = 10, limit: int = 1):
    """The display rule (24-L item 1): the first types in the order, within the top n, that are real fixes and pass the rule for the issue."""
    out = []
    for j, c in enumerate(codes_in_order[:n]):
        if c in ctx.real and c in ctx.shown[int(issue)]:
            out.append((c, j + 1))
            if len(out) == limit:
                break
    return out


class WeekRows:
    """Everything one validation week shows on pages 1 and 2 that comes from its list."""

    def __init__(self, ctx: Ctx, iso: int, frame, mask: Dict[str, str], chassis_of: Dict[str, str]):
        self.iso, self.no = iso, SHOWN_NO[iso]
        self.D, self.L, self.status = frame
        D, L = self.D, self.L
        self.ranker = (self.no == LAST_SHOWN)                                  # saved ranker scores exist for the last validation week only
        self.src_word = "ranker's" if self.ranker else "baseline's"
        self.n_hist = int(round((D.day - ctx.first_ticket) / pd.Timedelta(days=1)))
        t_ix = {t: i for i, t in enumerate(D.labels["teams"])}
        fl_names = [d["name"] for d in D.labels["fix_labels"]]
        if self.ranker:
            self.ai = ctx.kidx.reindex(pd.MultiIndex.from_frame(L[["pc_key", "issue"]])).to_numpy().astype(int)
            self.order = np.argsort(-ctx.S[self.ai], axis=1, kind="stable")
            self.codes = [[ctx.cls[o] for o in row[:10]] for row in self.order]
            self.teams = [[D.teams[t_ix[ctx.A.iloc[a][f"team{j}"]]] for j in (1, 2, 3)] for a in self.ai]
        else:
            self.codes = [[fl_names[int(r[f"fx_b3_{j}"])] for j in (1, 2, 3) if int(r[f"fx_b3_{j}"]) >= 0] for _, r in L.iterrows()]
            self.teams = [[D.teams[int(r[f"tm_b3_{j}"])] for j in (1, 2, 3) if int(r[f"tm_b3_{j}"]) >= 0] for _, r in L.iterrows()]
        self.first_fix = [(shown_fix(ctx, c, i) or [(None, None)])[0] for c, i in zip(self.codes, L["issue"])]
        self.mask, self.chassis_of = mask, chassis_of

    def fix_txt(self, code, place) -> str:
        return f"{B.FIX_NAMES.get(code, code)} ({self.src_word} #{place})" if code else "No matching past fix; see the standard steps"

    def row(self, ctx: Ctx, i: int) -> dict:
        r = self.L.iloc[i]
        code, place = self.first_fix[i]
        sec = None
        if not ctx.daily(r["r1_input"]):
            for k in (2, 3):
                if pd.notna(r[f"r{k}_meaning"]) and ctx.daily(r[f"r{k}_input"]):
                    sec = reason_line(ctx, self.n_hist, r, k)
                    break
        mdl = r["model"]
        st = self.status[int(r["rank"])]
        return {"rank": int(r["rank"]), "issue_index": int(r["issue"]), "issue": B.ISSUES[int(r["issue"])], "issue_full": B.FULL_SHOWN[int(r["issue"])], "chassis": self.chassis_of[mdl], "model_mask": self.mask[mdl],
                "chance_txt": chance2(r["score"]), "reason": reason_line(ctx, self.n_hist, r, 1), "reading": sec, "fix_code": code, "fix_place": place, "fix_txt": self.fix_txt(code, place), "team": self.teams[i][0],
                "status": st[1], "status_kind": st[0]}


# ------------------------------------------------------------------------------------------------ the example PC (24-D d1_pick.py primary reading, run for each week; 24-L l2_data.py for the chart series)
def pick_example(ctx: Ctx, W: WeekRows, P: pd.DataFrame):
    """First alert of the week's 1% list (list order) whose PC (a) had no ticket of the same issue opened or resolved in the 14 days before the Saturday, (b) has a daily reading among its three main reasons
    with a clear change over the 43 days (build.clear_change), and (c) had a ticket of the alerted issue opened on day 1-7 after the Saturday."""
    import duckdb
    L, day, plan, F = W.L, W.D.day, ctx.plan, ctx.F
    Pw = P[P["any_target"] & P["pc"].isin(set(L["pc_key"]))]
    by_pc = {k: g for k, g in Pw.groupby("pc")}

    def tix(pc, issue):
        g = by_pc.get(pc)
        return None if g is None else g[g[f"t{issue}"].astype(bool)]

    def prior(pc, issue):
        t = tix(pc, issue)
        if t is None or not len(t):
            return False
        a, b = day - pd.Timedelta(days=14), day
        return bool(((t["opened"] >= a) & (t["opened"] < b)).any() or ((t["resolved"] >= a) & (t["resolved"] < b)).any())

    def followed(pc, issue):
        t = tix(pc, issue)
        if t is None or not len(t):
            return False
        o = t["opened"].dt.normalize()
        return bool(((o >= day + pd.Timedelta(days=1)) & (o <= day + pd.Timedelta(days=7))).any())
    pcs, iss = L["pc_key"].to_numpy(dtype=object), L["issue"].to_numpy(int)
    A_ = np.array([prior(p, i) for p, i in zip(pcs, iss)])
    C_ = np.array([followed(p, i) for p, i in zip(pcs, iss)])
    cand = np.flatnonzero((~A_) & C_)
    con = duckdb.connect()
    con.execute("SET memory_limit='2GB'; SET threads=1")
    stats = {"alerts": int(len(L)), "fail_a_same_issue_ticket_14d": int(A_.sum()), "pass_a": int((~A_).sum()), "pass_c_ticket_followed": int(C_.sum()), "pass_a_and_c": int(len(cand))}
    step = 50
    for a0 in range(0, len(cand), step):
        idx = cand[a0:a0 + step]
        chunk = L.iloc[idx].reset_index(drop=True)
        Arr = F.load_arrays(con, plan, chunk["pc_key"].to_numpy(dtype=object), day - pd.Timedelta(days=LAYOUT["chart_days"]), day - pd.Timedelta(days=1))
        for j, ri in enumerate(idx):
            rr = chunk.iloc[j]
            for k in [k for k in (1, 2, 3) if rr[f"r{k}_input"] in plan.src]:
                sn, col, _ = plan.src[rr[f"r{k}_input"]]
                v = Arr[sn][j, :, plan.cols[sn].index(col)].astype(float)
                if B.clear_change(v):
                    rep = np.isfinite(Arr["telemetry"][j, :, 0])
                    stats["above_pick_pass_a_and_c_but_no_clear_change"] = int(np.searchsorted(cand, ri))
                    return int(ri), k, np.where(rep, v, np.nan), rep, stats
    return None, None, None, None, stats


def nice_axis(mx: float):
    """Top and step of the chart axis: the smallest step among 1, 2, 2.5, 5 times a power of ten that gives at most five intervals."""
    if not mx or mx <= 0:
        return 1.0, 0.25
    for e in range(-4, 8):
        for m in (1, 2, 2.5, 5):
            s = m * 10.0 ** e
            if math.ceil(mx / s - 1e-9) <= 5:
                return s * math.ceil(mx / s - 1e-9), s
    return mx, mx


def example_pc(ctx: Ctx, W: WeekRows, P: pd.DataFrame):
    ri, k, series, rep, stats = pick_example(ctx, W, P)
    if ri is None:
        return None, stats
    r = W.L.iloc[ri]
    i_issue = int(r["issue"])
    fixes = shown_fix(ctx, W.codes[ri], i_issue, 10, 3)
    pushes = np.array([abs(float(r[f"r{kk}_push"])) if pd.notna(r[f"r{kk}_push"]) else 0.0 for kk in (1, 2, 3)])
    mx = pushes.max() or 1.0
    why = []
    for j, kk in enumerate((1, 2, 3)):
        if pd.isna(r[f"r{kk}_meaning"]):
            continue
        h, v_, tl = reason_parts(ctx, W.n_hist, r, kk)
        why.append({"head": h, "detail": v_ + (f" · {tl}" if tl else ""), "bar": float(pushes[j] / mx)})
    pc = {"rank": int(r["rank"]), "issue": B.ISSUES[i_issue], "issue_full": B.FULL_SHOWN[i_issue], "chance_txt": chance2(r["score"]), "status": W.status[int(r["rank"])][1], "chassis": W.chassis_of[r["model"]],
          "model_mask": W.mask[r["model"]], "days_with_reading": int(rep.sum()), "n_days": int(len(rep)), "tickets_90d": int(r["tickets_90d"]), "series": [None if not np.isfinite(x) else float(x) for x in series],
          "reporting_mask": [bool(x) for x in rep], "chart_title": B.reading_title(r[f"r{k}_meaning"]), "peak": float(np.nanmax(series)), "why": why,
          "issue_chance_raw": {B.ISSUES[i]: float(r[f"p{i}"]) for i in range(8)}, "fixes": [{"label": ctx.label(c), "place": p} for c, p in fixes], "teams": W.teams[ri][:3], "steps": STEPS[B.FULL_SHOWN[i_issue]],
          "src_word": W.src_word}
    return pc, {**stats, "list_rank": int(r["rank"]), "reason_position": k}


# ------------------------------------------------------------------------------------------------ page 2 markup (24-L fig314a / graph_svg / fig314b, copied; the data comes in as pc)
def chart_svg(pc: dict) -> str:
    vals = np.array([np.nan if v is None else v for v in pc["series"]], float)
    rep = np.array(pc["reporting_mask"])
    W, H, L, R, T, Bt = 890, 300, 44, 878, 14, 52
    top, step = nice_axis(float(np.nanmax(vals)))
    X = lambda i: L + i * (R - L) / (len(vals) - 1)
    Y = lambda v: T + (1 - v / top) * (H - T - Bt)
    o = [f'<svg viewBox="0 0 {W} {H}" width="100%" role="img" aria-label="{esc(pc["chart_title"])} over the last {pc["n_days"]} days" style="display:block;font-family:inherit">']
    g = 0.0
    while g <= top + 1e-9:
        o.append(f'<line x1="{L}" x2="{R}" y1="{Y(g):.1f}" y2="{Y(g):.1f}" stroke="#E2E8F0"/><text x="{L - 8}" y="{Y(g) + 5:.1f}" text-anchor="end" font-size="15" fill="#475569">{sig2(g)}</text>')
        g += step
    segs, seg = [], []
    for i, v in enumerate(vals):
        if np.isfinite(v):
            seg.append(i)
        elif seg:
            segs.append(seg)
            seg = []
    if seg:
        segs.append(seg)
    for s in segs:
        if len(s) > 1:
            o.append(f'<polyline points="{" ".join(f"{X(i):.1f},{Y(vals[i]):.1f}" for i in s)}" fill="none" stroke="#1D4ED8" stroke-width="2.5" stroke-linejoin="round"/>')
    for i in np.flatnonzero(np.isfinite(vals)):
        o.append(f'<circle cx="{X(i):.1f}" cy="{Y(vals[i]):.1f}" r="3" fill="#1D4ED8"/>')
    for i in np.flatnonzero(~rep):
        o.append(f'<line x1="{X(i):.1f}" x2="{X(i):.1f}" y1="{T}" y2="{H - Bt}" stroke="#CBD5E1" stroke-dasharray="3 4"/>')
    pk = int(np.nanargmax(vals))
    ax = min(max(X(pk), L + 45), R - 45)
    o.append(f'<circle cx="{X(pk):.1f}" cy="{Y(vals[pk]):.1f}" r="6" fill="#fff" stroke="#B91C1C" stroke-width="2.2"/><text x="{ax:.1f}" y="{max(Y(vals[pk]) - 12, 16):.1f}" text-anchor="middle" font-size="15" font-weight="700" fill="#B91C1C">peak {sig2(vals[pk])}</text>')
    o.append(f'<text x="{L}" y="{H - 28}" font-size="15" fill="#475569">{pc["n_days"]} days ago</text><text x="{R}" y="{H - 28}" text-anchor="end" font-size="15" fill="#475569">Friday</text>')
    o.append(f'<line x1="{L}" x2="{L + 22}" y1="{H - 8}" y2="{H - 8}" stroke="#1D4ED8" stroke-width="2.5"/><circle cx="{L + 11}" cy="{H - 8}" r="3" fill="#1D4ED8"/><text x="{L + 30}" y="{H - 3}" font-size="15" fill="#475569">a day with a reading</text>')
    o.append(f'<line x1="{L + 230}" x2="{L + 230}" y1="{H - 17}" y2="{H}" stroke="#94A3B8" stroke-dasharray="3 3"/><text x="{L + 240}" y="{H - 3}" font-size="15" fill="#475569">a day with no reading (the line is broken)</text></svg>')
    return "".join(o)


def region_48a(pc: dict) -> str:
    head = (f'<section class="card" style="display:flex;justify-content:space-between;gap:12px;align-items:center"><div><h1>Example PC</h1><p class="sub">{esc(pc["chassis"])} · {esc(pc["model_mask"])} · reporting on {pc["days_with_reading"]} of the last {pc["n_days"]} days · {pc["tickets_90d"]} past tickets in 90 days</p></div>'
            f'<div style="display:flex;gap:16px;align-items:center"><div><div class="mut">Likely issue</div><span style="white-space:nowrap">{pill(pc["issue"])}</span></div><div><div class="mut">Chance (ranking score)</div><div style="font-size:26px;font-weight:700;color:var(--blue)">{pc["chance_txt"]}</div></div>'
            f'<div><div class="mut">What happened</div><span class="st good" style="white-space:nowrap">{esc(pc["status"])}</span></div></div></section>')
    chart = f'<section class="card"><h2>{esc(pc["chart_title"])}, last {pc["n_days"]} days</h2><p class="sub">The reading behind the alert, one value a day; the red ring marks the highest day</p><div style="margin-top:8px">{chart_svg(pc)}</div></section>'
    why = "".join(f'<div style="padding:9px 0;border-top:{"0" if i == 0 else "1px solid var(--line)"}"><div style="font-weight:700">{esc(w["head"])}</div><div class="mut">{esc(w["detail"])}</div><div class="bar" style="margin-top:5px"><i style="width:{100 * w["bar"]:.0f}%"></i></div></div>' for i, w in enumerate(pc["why"]))
    why_c = f'<section class="card"><h2>Why this PC is on the list</h2><p class="sub" style="margin-bottom:4px">Inputs that raised its chance the most</p>{why}</section>'
    ch = pc["issue_chance_raw"]
    order = sorted(ch, key=lambda k: -ch[k])
    axis = max(LAYOUT["chance_bar_axis_min"], max(ch.values()))
    rows_ = "".join(f'<div class="row" style="grid-template-columns:118px 1fr 62px;padding:4px 0"><span{" style=font-weight:700" if k == pc["issue"] else ""}>{esc(k)}</span><div class="bar"><i style="width:{min(100, ch[k] / axis * 100):.1f}%"></i></div><span class="num" style="text-align:right{";font-weight:700" if k == pc["issue"] else ""}">{pct2(100 * ch[k])}</span></div>' for k in order)
    ch_c = f'<section class="card"><h2>Chance (ranking score), by issue</h2><p class="sub" style="margin-bottom:6px">Calibrated, for each of the eight issues</p>{rows_}</section>'
    return head + chart + f'<div style="display:grid;grid-template-columns:1fr 1fr;gap:14px">{why_c}{ch_c}</div>'


def graph_svg(pc: dict) -> str:
    f1 = pc["fixes"][0]["label"] if pc["fixes"] else "No matching past fix"

    def wrap(t, n):
        out, cur = [], ""
        for w in t.split():
            if len(cur) + len(w) + 1 > n and cur:
                out.append(cur)
                cur = w
            else:
                cur = (cur + " " + w).strip()
        return out + [cur]
    fl = wrap(f1, 20)
    nh = max(54, 21 * len(fl) + 14)
    o = ['<svg viewBox="0 0 890 290" width="100%" role="img" aria-label="Graph path from this PC to the likely fix" style="display:block;font-family:inherit"><defs><marker id="pa" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0 0L10 5L0 10z" fill="#64748B"/></marker></defs>',
         '<g fill="none" stroke="#64748B" stroke-width="1.8"><path d="M150 145H290" marker-end="url(#pa)"/><path d="M80 118V70" marker-end="url(#pa)"/><path d="M80 172V220" marker-end="url(#pa)"/><path d="M510 145H600" marker-end="url(#pa)"/><path d="M168 42H400V114" marker-end="url(#pa)"/></g>',
         '<rect x="10" y="118" width="140" height="54" rx="9" fill="#1D4ED8"/><text x="80" y="151" text-anchor="middle" font-size="16" font-weight="700" fill="#fff">This PC</text>',
         f'<rect x="10" y="14" width="158" height="56" rx="9" fill="none" stroke="#94A3B8"/><text x="89" y="48" text-anchor="middle" font-size="15" fill="currentColor">{esc(pc["model_mask"])}</text>',
         f'<rect x="10" y="220" width="158" height="56" rx="9" fill="none" stroke="#94A3B8"/><text x="89" y="254" text-anchor="middle" font-size="15" fill="currentColor">{esc(pc["issue"])}</text>',
         '<rect x="290" y="114" width="220" height="62" rx="9" fill="none" stroke="#94A3B8"/><text x="400" y="141" text-anchor="middle" font-size="15" font-weight="600" fill="currentColor">Past tickets</text><text x="400" y="162" text-anchor="middle" font-size="15" fill="#64748B">this PC and model</text>',
         f'<rect x="600" y="{145 - nh / 2:g}" width="286" height="{nh}" rx="9" fill="#EFF4FF" stroke="#1D4ED8"/>' + "".join(f'<text x="743" y="{145 - 10.5 * (len(fl) - 1) + 21 * j + 5:g}" text-anchor="middle" font-size="15" font-weight="600" fill="#1E40AF">{esc(t)}</text>' for j, t in enumerate(fl)), '</svg>']
    return "".join(o)


def region_48b(pc: dict) -> str:
    steps = "".join(f'<div class="step" style="margin-top:8px"><span class="n">{i}</span><div>{esc(s)}</div></div>' for i, s in enumerate(pc["steps"], 1))
    steps_c = f'<section class="card"><h2>Standard steps</h2><p class="sub">For the alert\'s top issue: {esc(pc["issue_full"])}</p>{steps}</section>'
    ords = ["first choice", "second", "third"]
    fx = "".join(f'<div class="step{" f" if j == 0 else ""}" style="margin-top:8px"><span class="n">{j + 1}</span><div><b>{esc(f["label"])} ({pc["src_word"]} #{f["place"]})</b><div class="mut">{ords[j]}</div></div></div>' for j, f in enumerate(pc["fixes"]))
    if not pc["fixes"]:
        fx = '<div class="step" style="margin-top:8px"><div>No matching past fix; see the standard steps</div></div>'
    fx_c = f'<section class="card"><h2>Likely fix from past tickets</h2><p class="sub">Fixes from the {pc["src_word"]} top 10 that fit this issue, in the {pc["src_word"]} order</p>{fx}</section>'
    tm = "".join(f'<div style="display:flex;justify-content:space-between;padding:8px 0;border-top:{"0" if j == 0 else "1px solid var(--line)"}"><span style="font-weight:{700 if j == 0 else 400}">{esc(t)}</span><span class="mut">{ords[j]}</span></div>' for j, t in enumerate(pc["teams"]))
    tm_c = f'<section class="card"><h2>Team if a ticket opens</h2><div style="margin-top:6px">{tm}</div></section>'
    gr_c = f'<section class="card"><h2>How the graph found it</h2><p class="sub">Strongest path from this PC to the first fix</p><div style="margin-top:8px">{graph_svg(pc)}</div></section>'
    return f'<div style="display:grid;grid-template-columns:1fr 1fr;gap:14px;align-items:start"><div style="display:flex;flex-direction:column;gap:14px">{steps_c}</div><div style="display:flex;flex-direction:column;gap:14px">{fx_c}{tm_c}</div></div>' + gr_c


# ------------------------------------------------------------------------------------------------ page 1: constant tiles (24-L fig313) and the paged list
class Saved:
    """The validation-week figures of pages 1, 3 and 4, read from the saved files that 24-L read."""

    def __init__(self):
        e2e = ROOT / "reports" / "e2e_24e"
        V = pd.read_parquet(e2e / "_work" / "val_tickets.parquet")
        self.S = V[V["scor"]]
        self.n_sc = len(self.S)
        self.F = self.S[[f"t{i}" for i in range(8)]].to_numpy()
        self.first_counts = np.bincount(self.S["first"].to_numpy().astype(int), minlength=8)
        self.top3 = [int(i) for i in np.argsort(-self.first_counts, kind="stable")[:3]]               # the three most common issues (by first issue of the scorable tickets)
        self.right3 = int(self.S["h3"].sum())
        self.const3 = int(self.F[:, self.top3].any(1).sum())
        self.PY = pd.read_csv(ROOT / "reports" / "reconcile_v1" / "per_year.csv").set_index("pct_pcs")
        self.weeks_cov = float(self.PY["weeks_covered"].iloc[0])
        self.CH = pd.read_csv(e2e / "chain_validation.csv")
        self.dvm = pd.read_csv(ROOT / "reports" / "reconcile_v1" / "direct_vs_mixed.csv")
        lst = pd.read_csv(ROOT / "reports" / "reconcile_v1" / "lists.csv")
        self.median_days = float(lst[(lst["model"] == "direct") & (lst["pct_pcs"] == LAYOUT["kept_list_pct"])]["median_days_warning"].iloc[0])
        self.F3 = json.loads((L24 / "_facts_l3.json").read_text())

    def chain(self, pfx, share, who=None):
        r = self.CH[(self.CH["list_pct"] == share) & self.CH["measure"].str.startswith(pfx)]
        if who:
            r = r[r["method"] == who]
        assert len(r) == 1
        return int(r["count"].iloc[0]), int(r["of"].iloc[0]), float(r["hours"].iloc[0])


def tiles_47a(sv: Saved, shown: list) -> str:
    kept = LAYOUT["kept_list_pct"]
    pred = sv.chain("c predicted", kept)
    per_week, hours_week = pred[0] / sv.weeks_cov, pred[2] / sv.weeks_cov
    items = [("Tickets predicted ahead", f"About {sig2(round(per_week))}", "a week, at the validation rate", False), ("Ticket hours of predicted tickets", f"About {sig2(hours_week)} h", "a week; upper bound", False),
             ("Median warning", f"{int(sv.median_days)} days", "before the ticket is raised", False),
             ("Right issue in top 3", f"{sig2(100 * sv.right3 / sv.n_sc)}%", f"of all {sv.n_sc:,} scorable tickets, against {sig2(100 * sv.const3 / sv.n_sc)}% for always naming the three most common issues", True)]
    for lab, big, sub, _ in items:
        shown.append({"page": "4.7(a) tiles", "item": lab, "shown": f"{big} | {sub}"})
    return f'<div class="tiles" style="grid-template-columns:repeat(4,1fr)">{"".join(tile(*i[:3], i[3]) for i in items)}</div>'


ROW_COLS = ["#", "PC", "Likely issue", "Chance (ranking score)", "Main reason", "Likely fix from past tickets", "Likely team", "What happened"]
ROW_WIDTHS = [46, 112, 84, 80, 206, 204, 62, 96]


def card_47a() -> str:
    colg = "".join(f'<col style="width:{w}px">' for w in ROW_WIDTHS)
    ths = "".join(f"<th>{c}</th>" for c in ROW_COLS)
    return (f'<section class="card" style="padding:14px 10px"><div style="padding:0 8px 8px"><h2>Alert list</h2><p class="sub" id="listsub"></p></div>'
            f'<table style="table-layout:fixed"><colgroup>{colg}</colgroup><thead><tr>{ths}</tr></thead><tbody id="rows"></tbody></table></section>')


def card_47b() -> str:
    return ('<section class="card"><h2>Example alert message</h2><p class="sub" id="msgsub"></p>'
            '<div class="alertbox" style="margin-top:12px"><div style="font-weight:700;letter-spacing:.05em;color:var(--deep)">PC HEALTH ALERT</div>'
            '<div style="font-size:19px;font-weight:700;margin:4px 0 6px" id="msg1"></div><div id="msg2"></div>'
            '<div style="margin-top:8px"><b>Suggested step:</b> <span id="msgstep"></span></div><div style="margin-top:12px"><span class="btn">Show me how</span><span class="btn o">See why</span></div></div>'
            '<p class="sub" style="margin-top:10px">If a ticket is raised anyway, the likely fix and team are already attached to it.</p></section>')


MAIN_JS = r"""
(function(){
  var D=window.ORION_DATA, S=D.S, PER=D.rows_per_page, tb=document.getElementById('rows');
  var fmt=function(n){return Number(n).toLocaleString('en-US')};
  var esc=function(t){return String(t).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;')};
  var s=function(i){return esc(S[i])};
  function rowHtml(r){
    var rd=r[6]>=0?'<div style="margin-top:4px" class="mut">Reading: '+s(r[6])+'</div>':'';
    return '<tr><td class="num mut" style="padding-left:4px">'+fmt(r[0])+'</td><td><b>PC '+fmt(r[0])+'</b><div class="mut">'+s(r[1])+' · '+s(r[2])+'</div></td><td><span class="pill">'+s(r[3])+'</span></td>'
      +'<td class="num"><b>'+s(r[4])+'</b></td><td>'+s(r[5])+rd+'</td><td>'+s(r[7])+'</td><td>'+s(r[8])+'</td><td><span class="st'+(r[10]?' good':'')+'">'+s(r[9])+'</span></td></tr>';
  }
  function render(){
    var w=orionWeek(), wk=D.weeks[String(w)], n=wk.rows.length, h=orionHash();
    var start=parseInt(h.get('rows'),10); if(!(start>=1)) start=1; if(start>n) start=n;
    start=Math.floor((start-1)/PER)*PER+1;                                  // a page always starts at a multiple of the page size, plus one
    var end=Math.min(start+PER-1,n), rows=wk.rows.slice(start-1,end);
    tb.innerHTML=rows.map(rowHtml).join('');
    document.getElementById('listsub').textContent='Top '+D.list_pct+'% list of validation week '+w+' ('+fmt(n)+' PCs), rows '+fmt(start)+'–'+fmt(end)+', ranked by the chance of a ticket in the next 7 days';
    document.getElementById('rng').textContent='Rows '+fmt(start)+'–'+fmt(end)+' of '+fmt(n);
    var prev=document.getElementById('prev'), next=document.getElementById('next');
    prev.disabled=start<=1; next.disabled=end>=n;
    prev.onclick=function(){go(w,start-PER)}; next.onclick=function(){go(w,start+PER)};
    var r=rows[0], m=D.message[r[11]];
    document.getElementById('msgsub').textContent='Alert for PC '+fmt(r[0])+' (example wording)';
    document.getElementById('msg1').textContent=m[0]; document.getElementById('msg2').textContent=m[1];
    document.getElementById('msgstep').textContent=r[12]>=0?S[r[12]]+'.':'Follow the standard steps for this issue.';
    orionLinks();
  }
  function go(w,start){location.hash='week='+w+'&rows='+start}
  window.addEventListener('hashchange',render);
  render();
})();
"""


def build_main(sv: Saved, weeks: Dict[int, "WeekRows"], ctx: Ctx, out: Path, shown: list) -> None:
    it = Interner()
    data = {}
    for iso, W in weeks.items():
        rows = []
        for i in range(len(W.L)):
            x = W.row(ctx, i)
            step = B.FIX_NAMES.get(x["fix_code"], x["fix_code"]) if x["fix_code"] else None
            rows.append([x["rank"], it(x["chassis"]), it(x["model_mask"]), it(x["issue"]), it(x["chance_txt"]), it(x["reason"]), it(x["reading"]), it(x["fix_txt"]), it(x["team"]), it(x["status"]),
                         1 if x["status_kind"] == "good" else 0, x["issue_index"], it(step)])
            if W.no == LAST_SHOWN and 1971 <= x["rank"] <= 1980:
                shown.append({"page": "4.7(a) rows", "item": f"row {x['rank']}", "shown": x})
        data[str(SHOWN_NO[iso])] = {"rows": rows}
    msg = {str(i): list(MESSAGE[B.ISSUES[i]]) for i in range(8)}
    payload = {"weeks": data, "S": it.items, "rows_per_page": LAYOUT["rows_per_page"], "list_pct": f"{LAYOUT['kept_list_pct']:g}", "message": msg, "default_week": LAST_SHOWN}
    (out / "alerts_data.js").write_text("window.ORION_DATA=" + json.dumps(payload, ensure_ascii=False, separators=(",", ":")) + ";", encoding="utf-8")
    w = LAYOUT["page_px_narrow"]
    pager = '<div class="pager" id="pager"><button id="prev">Previous</button><span id="rng"></span><button id="next">Next</button></div>'
    body = (region("r-4-7a", tiles_47a(sv, shown) + card_47a(), w) + pager + region("r-4-7b", card_47b(), w))
    html = page("Main_v6.html", "This week's alerts", w, body, sorted(SHOWN_NO.values()), LAST_SHOWN, scripts=f'<script src="alerts_data.js" charset="utf-8"></script><script>{MAIN_JS}</script>')
    (out / "Main_v6.html").write_text(html, encoding="utf-8")


PC_JS = r"""
(function(){
  var P=window.ORION_PC;
  function render(){
    var w=orionWeek(), p=P[String(w)];
    document.getElementById('r-4-8a').innerHTML=p.a; document.getElementById('r-4-8b').innerHTML=p.b; orionLinks();
  }
  window.addEventListener('hashchange',render); render();
})();
"""


def build_pc_page(pcs: Dict[int, dict], out: Path, shown: list) -> None:
    data = {}
    for no, pc in pcs.items():
        if pc is None:
            na = '<section class="card"><h2>Example PC</h2><p class="sub">No alert of this week passes the example rule.</p></section>'
            data[str(no)] = {"a": na, "b": ""}
        else:
            data[str(no)] = {"a": region_48a(pc), "b": region_48b(pc)}
    (out / "pc_data.js").write_text("window.ORION_PC=" + json.dumps(data, ensure_ascii=False, separators=(",", ":")) + ";", encoding="utf-8")
    w = LAYOUT["page_px_narrow"]
    body = f'<div class="wrap" id="r-4-8a" style="width:{w}px"></div><div class="wrap" id="r-4-8b" style="width:{w}px"></div>'
    html = page("PC_v6.html", "One PC", w, body, sorted(pcs), LAST_SHOWN, scripts=f'<script src="pc_data.js" charset="utf-8"></script><script>{PC_JS}</script>')
    (out / "PC_v6.html").write_text(html, encoding="utf-8")
    pc = pcs[LAST_SHOWN]
    shown.extend([{"page": "4.8(a) header", "item": "line", "shown": f'{pc["chassis"]} · {pc["model_mask"]} · reporting on {pc["days_with_reading"]} of the last {pc["n_days"]} days · {pc["tickets_90d"]} past tickets in 90 days'},
                  {"page": "4.8(a) header", "item": "Likely issue", "shown": pc["issue"]}, {"page": "4.8(a) header", "item": "Chance (ranking score)", "shown": pc["chance_txt"]}, {"page": "4.8(a) header", "item": "What happened", "shown": pc["status"]},
                  {"page": "4.8(a) chart", "item": "peak", "shown": sig2(pc["peak"])}, {"page": "4.8(a) chart", "item": "days with no reading", "shown": str(pc["n_days"] - pc["days_with_reading"])}])
    shown.extend({"page": "4.8(a) why", "item": f"input {j + 1}", "shown": f'{x["head"]} | {x["detail"]}'} for j, x in enumerate(pc["why"]))
    shown.extend({"page": "4.8(a) chance by issue", "item": k, "shown": pct2(100 * v)} for k, v in pc["issue_chance_raw"].items())
    shown.extend({"page": "4.8(b) fixes", "item": f"fix {j + 1}", "shown": f'{f["label"]} ({pc["src_word"]} #{f["place"]})'} for j, f in enumerate(pc["fixes"]))
    shown.extend({"page": "4.8(b) teams", "item": f"team {j + 1}", "shown": t} for j, t in enumerate(pc["teams"]))
    shown.extend({"page": "4.8(b) steps", "item": f"step {j + 1}", "shown": s} for j, s in enumerate(pc["steps"]))


# ------------------------------------------------------------------------------------------------ page 3 (24-L fig315 with the thesis subtitle) and page 4 (24-L fig45 with the thesis note and last column)
def build_fleet_page(sv: Saved, out: Path, shown: list) -> None:
    N = ROOT / "reports" / "normals_23t"
    T = pd.read_csv(N / "table_3_5_normals_run1.csv").set_index("reading")
    SHOW = [("CPU use", "%"), ("Memory use", "%"), ("Free disk share", "%"), ("Orion performance score", ""), ("Uptime", " days"), ("Application crashes per day", ""), ("Driver error rows per day", ""), ("Battery health", "%")]
    short = {"Slow / unresponsive": "Slow", "Freezing / hanging": "Freezing", "Crash / blue screen / restart": "Crash", "Boot / power": "Boot", "Disk space / storage": "Disk space", "Driver reinstall": "Driver reinstall", "Wi-Fi": "Wi-Fi", "Battery / charger": "Battery"}
    trs = ""
    frac = LAYOUT["highlight_fraction_of_range"]
    for key, u in SHOW:
        r = T.loc[key]
        iqr = r.p75 - r.p25
        ok = r.n_before >= 30
        hl = bool(ok and abs(r.before_median - r.no_ticket_median) >= frac * iqr)
        rel = f"{short[r.related_issue]}: {sig2(r.before_median)}{u} vs {sig2(r.no_ticket_median)}{u}" if ok else "too few tickets to compare"
        un = ("above " if r.worse == "higher" else "below ") + sig2(r.unusual) + u
        shown.append({"page": "4.9 readings", "item": key, "shown": f"{sig2(r.normal)}{u} | {sig2(r.p25)}–{sig2(r.p75)}{u} | {un} | {rel} | highlighted={hl}"})
        trs += (f'<tr style="{"background:var(--pale)" if hl else ""}"><td style="font-weight:{700 if hl else 500}">{esc(key)}</td><td class="num">{sig2(r.normal)}{u}</td><td class="num mut">{sig2(r.p25)}–{sig2(r.p75)}{u}</td><td class="num">{un}</td>'
                f'<td class="num" style="font-weight:{700 if hl else 400};color:{"var(--deep)" if hl else "inherit"}">{esc(rel)}</td></tr>')
    ths = "".join(f"<th>{t}</th>" for t in ["Reading", "Normal", "Range", "Unusual when", "Week before a ticket vs none"])
    worst = int(round(100 - float(T["unusual_pct"].max())))
    mid = lambda: "the middle PC"
    sub = (f"Each value is a reading's mean over the {LAYOUT['window_days']} days before a Saturday: normal = {mid()}, range = the middle half of PCs, unusual = the worst {worst}%. "
           f"Highlighted rows: the median before a ticket differs from the no-ticket median by at least a quarter of the range.")
    left = (f'<section class="card" style="padding:14px 10px;flex:1 1 auto;min-width:0"><div style="padding:0 8px 8px"><h2>Normal values of the main readings (a subset of Table 3.5)</h2><p class="sub">{esc(sub)}</p></div>'
            f'<table><thead><tr>{ths}</tr></thead><tbody>{trs}</tbody></table></section>')
    fi = sv.F3["fig315"]
    shares = fi["first_issue_counts"]
    n_sc = sv.n_sc
    assert fi["scorable"] == n_sc
    bars = "".join(f'<div class="row" style="grid-template-columns:140px 1fr 50px;padding:7px 0"><span>{esc(short.get({"Crash / unexpected restart": "Crash / blue screen / restart"}.get(k, k), k))}</span><div class="bar" style="height:14px"><i style="height:14px;width:{100 * v / n_sc / LAYOUT["share_bar_axis"]:.1f}%"></i></div><span class="num" style="text-align:right">{sig2(100 * v / n_sc)}%</span></div>'
                   for k, v in sorted(shares.items(), key=lambda kv: -kv[1]))
    for k, v in sorted(shares.items(), key=lambda kv: -kv[1]):
        shown.append({"page": "4.9 tickets by first issue", "item": short.get({"Crash / unexpected restart": "Crash / blue screen / restart"}.get(k, k), k), "shown": sig2(100 * v / n_sc) + "%"})
    by = f'<section class="card" style="flex:0 0 440px"><h2>Tickets by first issue</h2><p class="sub" style="margin-bottom:6px">Share of {n_sc:,} scorable validation tickets</p>{bars}</section>'

    def hw(label, n, d, item):
        sh = 100 * n / d
        shown.append({"page": "4.9 hardware model X", "item": item, "shown": f"{sig2(sh)}% ({n:,} of {d:,})"})
        return (f'<div><div style="display:flex;justify-content:space-between;gap:8px"><span>{label}</span><b class="num">{sig2(sh)}%</b></div><div class="bar" style="margin:5px 0 3px"><i style="width:{max(sh, 0.6):.1f}%"></i></div><div class="mut num">{n:,} of {d:,}</div></div>')
    hwc = (f'<section class="card"><h2>Hardware model X</h2><p class="sub" style="margin-bottom:10px">The model with the most Driver reinstall tickets; validation weeks</p><div style="display:grid;grid-template-columns:repeat(3,1fr);gap:28px">'
           + hw("Share of scored PCs", fi["X_pcs"], fi["scored_pcs"], "scored PCs") + hw(f"Share of the {n_sc:,} scorable tickets", fi["X_scorable"], n_sc, "scorable tickets")
           + hw(f"Share of the {fi['driver_first']:,} scorable Driver reinstall tickets (by first issue)", fi["X_driver_first"], fi["driver_first"], "Driver reinstall tickets") + '</div></section>')
    w = LAYOUT["page_px_wide"]
    body = region("r-4-9", f'<div style="display:flex;gap:14px;align-items:stretch">{left}{by}</div>{hwc}', w)
    (out / "Fleet_v6.html").write_text(page("Fleet_v6.html", "Fleet health", w, body, sorted(SHOWN_NO.values()), LAST_SHOWN, scripts="<script>orionLinks();window.addEventListener('hashchange',orionLinks)</script>"), encoding="utf-8")


def build_results_page(sv: Saved, out: Path, shown: list) -> None:
    f0 = lambda x: f"{x:,.0f}"
    n_sc = sv.n_sc
    base_h = float(sv.S["hours"].fillna(0).sum())
    kept, big = LAYOUT["kept_list_pct"], LAYOUT["list_sizes_pct"][-1]
    Vv = {s: dict(pred=sv.chain("c predicted", s), fix=sv.chain("e1 right fix in top 3", s, "ranker"), team=sv.chain("f1 right team in top 3", s, "ranker")) for s in (kept, big)}

    def cell(s, key, dark):
        n, of, hr = Vv[s][key]
        return (f'<div class="row" style="grid-template-columns:78px 1fr;gap:8px"><div class="bar{"" if dark else " l"}"><i style="width:{100 * n / n_sc:.1f}%"></i></div><span class="num"><b>{n:,}</b> <span class="mut">· {f0(hr)} h</span></span></div>')
    full = f'<div class="row" style="grid-template-columns:78px 1fr;gap:8px"><div class="bar"><i style="width:100%"></i></div><span class="num"><b>{n_sc:,}</b> <span class="mut">· {f0(base_h)} h</span></span></div>'
    G = "grid-template-columns:130px 1fr 1fr;gap:10px"
    steps = [("Scorable tickets", full, full.replace('class="bar"', 'class="bar l"')), ("Predicted with the right issue", cell(kept, "pred", True), cell(big, "pred", False)),
             ("Also the right fix", cell(kept, "fix", True), cell(big, "fix", False)), ("Also the right team", cell(kept, "team", True), cell(big, "team", False))]
    for lab, key in (("Predicted with the right issue", "pred"), ("Also the right fix", "fix"), ("Also the right team", "team")):
        shown.append({"page": "4.10 chain", "item": lab, "shown": f"{Vv[kept][key][0]:,} · {f0(Vv[kept][key][2])} h | {Vv[big][key][0]:,} · {f0(Vv[big][key][2])} h"})
    shown.append({"page": "4.10 chain", "item": "Scorable tickets", "shown": f"{n_sc:,} · {f0(base_h)} h | {n_sc:,} · {f0(base_h)} h"})
    body = (f'<div class="row mut" style="{G};font-weight:700"><span>Step</span><span>Top {kept:g}% list</span><span>Top {big:g}% list</span></div>'
            + "".join(f'<div class="row" style="{G};padding:8px 0;border-top:1px solid var(--line)"><b>{l}</b>{a}{b}</div>' for l, a, b in steps))
    ch = (f'<section class="card"><h2>From the list to the issue, the fix and the team</h2><p class="sub">Validation weeks · tickets out of {n_sc:,} scorable tickets · hours are an upper bound</p><div style="margin-top:8px">{body}</div>'
          f'<p class="sub" style="margin-top:8px">Hours run from opening to resolution, an upper bound. Fix and team are each counted among the tickets predicted on that list; both are named in the top three.</p></section>')
    dvm = sv.dvm
    sizes = LAYOUT["list_sizes_pct"]
    h_first = float(dvm[(dvm["measure"] == f"predicted, {sizes[0]:g}% list") & (dvm["unit"] == "hours")]["direct"].iloc[0])
    per_year = {sizes[0]: h_first / sv.weeks_cov * LAYOUT["weeks_per_year"], **{s: float(sv.PY.loc[s, "hours_per_year_52_weeks"]) for s in sizes[1:]}}
    r50 = lambda x: round(x / 50) * 50
    py = "".join(f'<div class="row" style="grid-template-columns:1fr auto;padding:8px 0;border-top:{"0" if i == 0 else "1px solid var(--line)"}"><span{" style=font-weight:700" if s == kept else ""}>Top {s:g}%</span><b class="num"{" style=color:var(--blue)" if s == kept else ""}>{f0(r50(per_year[s]))} h</b></div>' for i, s in enumerate(sizes))
    shown.extend({"page": "4.10 per year", "item": f"Top {s:g}%", "shown": f"{f0(r50(per_year[s]))} h"} for s in sizes)
    py_c = f'<section class="card"><h2>Ticket hours predicted ahead, per year</h2><p class="sub">Upper bound at the validation rate (the validation weeks repeated for {LAYOUT["weeks_per_year"]} weeks)</p><div style="margin-top:6px">{py}</div></section>'

    def get(measure, unit):
        r = dvm[(dvm["measure"] == measure) & (dvm["unit"] == unit)].iloc[0]
        return float(r["direct"]), float(r["mixed"]), float(r["difference"]), float(r["diff_lo"]), float(r["diff_hi"])
    fmt_s = lambda s: f"{s:g}"
    spec = [("Right issue in top 3", "right issue in top 3", "tickets")] + [(f"Tickets, {fmt_s(s)}% list", f"predicted, {fmt_s(s)}% list", "tickets") for s in sizes] + [(f"Hours, {fmt_s(s)}% list", f"predicted, {fmt_s(s)}% list", "hours") for s in sizes]
    trs = ""
    for lab, m, u in spec:
        d, mx, diff, lo, hi = get(m, u)
        sig = (lo > 0) or (hi < 0)
        bd, bm = (sig and d > mx), (sig and mx > d)
        cd = f'<b style="color:var(--blue)">{d:,.0f}</b>' if bd else f"{d:,.0f}"
        cm = f'<b style="color:var(--blue)">{mx:,.0f}</b>' if bm else f"{mx:,.0f}"
        verdict = f'significant: {"direct" if d > mx else "mixed"} larger' if sig else "not significant"
        note = verdict if sig else f'<span class="mut">{verdict}</span>'
        shown.append({"page": "4.10 direct against mixed", "item": lab, "shown": f"{d:,.0f} | {mx:,.0f} | {verdict}"})
        trs += f'<tr><td>{lab}</td><td class="num" style="text-align:right">{cd}</td><td class="num" style="text-align:right">{cm}</td><td class="num">{note}</td></tr>'
    dm_c = (f'<section class="card" style="padding:14px 10px"><div style="padding:0 8px 6px"><h2>Direct against mixed design</h2><p class="sub">Tickets and hours predicted ahead, validation weeks. The larger value is in bold only where the paired difference is significant (its interval excludes zero)</p></div>'
            f'<table><thead><tr><th>Measure</th><th style="text-align:right">Direct</th><th style="text-align:right">Mixed</th><th>Significant difference?</th></tr></thead><tbody>{trs}</tbody></table></section>')
    w = LAYOUT["page_px_wide"]
    body = region("r-4-10", f'<div style="display:flex;gap:14px;align-items:flex-start"><div style="flex:0 0 640px;display:flex;flex-direction:column;gap:14px">{ch}{py_c}</div><div style="flex:1 1 auto;min-width:0">{dm_c}</div></div>', w)
    (out / "Results_v6.html").write_text(page("Results_v6.html", "How well it works", w, body, sorted(SHOWN_NO.values()), LAST_SHOWN, scripts="<script>orionLinks();window.addEventListener('hashchange',orionLinks)</script>"), encoding="utf-8")


# ------------------------------------------------------------------------------------------------ main
def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--cache", default=str(ROOT / "results" / "dashboard"))
    ap.add_argument("--numbers", default=str(ROOT / "reports" / "reconcile_v1"))
    ap.add_argument("--figures", default=str(ROOT / "reports" / "figures_data" / "val"))
    ap.add_argument("--out", default=str(OUT_DEFAULT))
    a = ap.parse_args(argv)
    if shutil.disk_usage(ROOT).free / 1e9 < B.MIN_FREE_GB:
        log("STOP: free disk under the floor")
        return 2
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    ctx, sv = Ctx(), Saved()
    log(f"scorable tickets {sv.n_sc}; right issue in top 3 {sv.right3}; three most common first issues {sv.top3}; constant rule {sv.const3}")
    # masks need every week's list; the lists are cheap to read
    frames = {iso: week_frame(iso, a) for iso in WEEKS_SHOWN}
    lists = {iso: f[1] for iso, f in frames.items()}
    mask = mask_models(ctx, lists)
    chassis_of = {m: ctx.registry.loc[ctx.registry["model"] == m, "chassis_type"].value_counts().index[0] for m in mask}
    log(f"hardware models masked: {len(mask)}")
    from ew.dashboard import build_cache as BC
    P, _ = BC.load_population()
    P = P[P["opened"] < pd.Timestamp("2026-09-13")]                          # as 24-D d1_pick.py
    weeks, pcs, shown, info = {}, {}, [], {}
    for iso in WEEKS_SHOWN:
        W = WeekRows(ctx, iso, frames[iso], mask, chassis_of)
        weeks[iso] = W
        pc, st = example_pc(ctx, W, P)
        pcs[W.no] = pc
        info[W.no] = {"alerts": len(W.L), "ranker_scores": W.ranker, "n_history_days": W.n_hist, "example": st}
        log(f"week {W.no}: {len(W.L):,} alerts; example: {st}")
    build_main(sv, weeks, ctx, out, shown)
    build_pc_page(pcs, out, shown)
    build_fleet_page(sv, out, shown)
    build_results_page(sv, out, shown)
    # example PC of week 15 against the saved 24-D pick (same rank, same issue)
    pk = json.loads((D24 / "_pick.json").read_text())
    p15 = pcs[LAST_SHOWN]
    info["week15_example_equals_24D_pick"] = bool(p15 and p15["rank"] == pk["rank"] and p15["issue_full"] == pk["issue"])
    (out / "_build_info.json").write_text(json.dumps(info, indent=1, default=str))
    (out.parent / "_shown_values.json").write_text(json.dumps(shown, indent=1, default=str, ensure_ascii=False))
    # scans: no PC key, no operating-system name, no language word on any page
    bad = []
    for p in out.glob("*"):
        if p.suffix in (".html", ".js"):
            t = p.read_text(encoding="utf-8")
            if B.KEY_RE.search(t) or B.OS_RE.search(t.replace("operating-system", "")) or BANNED.search(re.sub(r"<[^>]+>", " ", t)):
                bad.append(p.name)
    log(f"pages written to {out}; scan (pc key / operating system / language word): {bad or 'clean'}; week-15 example equals the 24-D pick: {info['week15_example_equals_24D_pick']}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
