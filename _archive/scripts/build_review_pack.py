#!/usr/bin/env python3
"""Review pack: one masked markdown file for an external reviewer -> outputs/review_pack/REVIEW_PACK.md.

Gathers the method and results reports (RQ1-RQ3, vector DB, M1 / M3 / M5 / M8, root cause, D10 / D11, fleet on new
weeks) and the limitations L1-L30, then masks hostnames and serials (salted hash keys), incident / problem numbers,
user names and e-mail addresses, BigQuery project and dataset names, and file paths. Finally scans the output for any
leftover identifier and prints the counts (also written to REVIEW_PACK_CHECK.md).
Run: python3 scripts/build_review_pack.py
"""

import re
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "src"))

import pandas as pd  # noqa: E402

from orion_ew.common import anonymise as A  # noqa: E402
from orion_ew.common import config as C  # noqa: E402
from orion_ew.common.config import cfg  # noqa: E402
from orion_ew.common.config import module_paths as _paths, module_settings as _cfg  # noqa: E402

QUERY_PROJECT, SOURCE_DATASET = cfg("bigquery")["QUERY_PROJECT"], cfg("bigquery")["SOURCE_DATASET"]
# The local user name comes from configs/local.yaml (never shared; configs/privacy.yaml never_share).
LOCAL_USER = str(cfg("local")["LOCAL_USER_NAME"])

RES = _paths("scripts.build_review_pack")["RES"]
OUT = ROOT / "outputs" / "review_pack"
SECTIONS = [
    ("RQ1 core: can telemetry predict a device-health ticket? (locked week W37)", "rq1_core.md"),
    ("S1: log templates", "s1_log_templates.md"),
    ("S2 / RQ1: log sequence anomaly detection (with F4)", "s2_log_anomaly.md"),
    ("S3 / RQ2: log + metric fusion (selection and locked weeks)", "s3_fusion.md"),
    ("S3 / RQ2: prospective fusion check on W38-W41 (F5)", "s3_fusion_prospective.md"),
    ("S4 / RQ3: knowledge graph, replication and blast radius", "s4_kg_impact.md"),
    ("S4 / RQ3: top replicating factors and worked why-chains (F7)", "s4_kg_examples.md"),
    ("S5: vector DB retrieval and incident grouping", "grouping.md"),
    ("S5: grouping threshold curve (F8)", "grouping_threshold.md"),
    ("M1: what telemetry adds beyond device type", "m1_beyond_device_type.md"),
    ("M3: linkability control", "m3_linkability.md"),
    ("M5: frozen model on new weeks W38-W41 (with F3)", "m5_frozen_new_weeks.md"),
    ("M8: error analysis", "m8_error_analysis.md"),
    ("Root cause: significance on the locked week", "root_cause.md"),
    ("D10 / D11: virtual machines and other-ticket negatives", "d10_d11_negatives.md"),
    ("F6: fleet numbers on new weeks", "fleet_new_weeks.md"),
]


def identifiers():
    dev = pd.read_parquet(C.DEVICES, columns=["host", "serial_number", "model"])
    inc = pd.read_parquet(C.INCIDENTS, columns=["host", "u_serial_number"])
    digit = re.compile(r"\d")
    # Real hostnames and serials contain a digit; plain words ("unknown", "default") are left alone.
    hosts = {str(h).lower() for h in pd.concat([dev["host"], inc["host"]]).dropna()
             if len(str(h)) >= 5 and digit.search(str(h))}
    serials = {str(s).strip().lower() for s in pd.concat([dev["serial_number"], inc["u_serial_number"]]).dropna()
               if len(str(s).strip()) >= 6 and digit.search(str(s)) and len(set(str(s).strip())) > 2}
    # Product names (hardware models, driver / app names) are not identifiers, even if someone typed one into a
    # ticket's serial field.
    names = pd.concat([dev["model"].dropna().astype(str),
                       pd.read_parquet(C.ARTIFACTS / "device_versions.parquet", columns=["factor"])["factor"]
                       .drop_duplicates().astype(str)])
    product = {t.lower().strip(".-_") for n in names for t in TOKEN.findall(n)}
    return hosts - product, serials - product


TOKEN = _cfg("scripts", "build_review_pack")["TOKEN"]
EMAIL = _cfg("scripts", "build_review_pack")["EMAIL"]   # not app@1.2.3 version strings
PATTERNS = [
    (re.compile(r"\b(?:INC|PRB|RITM|CHG|TASK|SCTASK)\d{5,}\b", re.I), lambda m: A.key(m.group(0), "tkt")),
    (EMAIL, lambda m: "[email]"),
    (re.compile(r"(?i)\b(?:C|D):\\Users\\[^\\\s`|]+"), lambda m: "[user path]"),
    (re.compile(r"/Users/[^\s`|)]+"), lambda m: "[local path]"),
    (re.compile(r"/(?:tmp|var|private|Library|opt)/[^\s`|)]+"), lambda m: "[local path]"),
    (re.compile(r"\bwmt-[a-z0-9-]+\b"), lambda m: "[bq-project]"),
    (re.compile(re.escape(SOURCE_DATASET.split(".")[-1])), lambda m: "[bq-dataset]"),
    (re.compile(re.escape(QUERY_PROJECT)), lambda m: "[bq-project]"),
    (re.compile(r"\b" + re.escape(LOCAL_USER) + r"\b", re.I), lambda m: "[user]"),
    # repo-relative file paths -> file name only
    (re.compile(r"\b(?:[\w.-]+/)+([\w.-]+\.(?:md|csv|json|parquet|py|joblib|npy|jsonl|gz|txt|pkl|sql))\b"),
     lambda m: m.group(1)),
]


def mask(text, hosts, serials):
    for rx, f in PATTERNS:
        text = rx.sub(f, text)

    def tok(m):
        w = m.group(0)
        lw = w.lower().strip(".-_")
        if lw in hosts:
            return A.key(lw)
        if lw in serials:
            return "[serial]"
        return w
    return TOKEN.sub(tok, text)


def leftovers(text, hosts, serials):
    words = {w.lower().strip(".-_") for w in TOKEN.findall(text)}
    return {
        "hostnames": sorted(words & hosts),
        "serial numbers": sorted(words & serials),
        "incident / problem numbers": re.findall(r"\b(?:INC|PRB|RITM|CHG|TASK|SCTASK)\d{5,}\b", text, re.I),
        "e-mail addresses": EMAIL.findall(text),
        "BigQuery names": re.findall(r"wmt-[a-z0-9-]+|data_oasis\w*", text),
        "absolute file paths": re.findall(r"/Users/\S+|/tmp/\S+|[A-Z]:\\\\\S+", text),
        "local user name": re.findall(re.escape(LOCAL_USER), text, re.I),
    }


def demote(md, by=2):
    return re.sub(r"^(#{1,4}) ", lambda m: "#" * min(6, len(m.group(1)) + by) + " ", md, flags=re.M)


def limitations():
    txt = (ROOT / "THESIS_STATUS.md").read_text(encoding="utf-8")
    block = txt.split("## 4. Findings to state as limitations in the thesis", 1)[1].split("\n---", 1)[0]
    rows = [ln for ln in block.splitlines() if re.match(r"^\| L\d+ \|", ln)]
    return "| # | Finding | Where shown |\n|---|---|---|\n" + "\n".join(rows)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    hosts, serials = identifiers()
    parts = ["# Orion Early Warning: review pack", "",
             f"*Prepared {datetime.now():%Y-%m-%d} for an external reviewer. Device-health ServiceNow tickets predicted "
             "from Orion device telemetry (Walmart M.Tech thesis). Device IDs are salted hashes; ticket numbers, "
             "serials, user names, cloud project / dataset names and file paths are masked.*", "",
             "## Protocol in brief", "",
             "- Weeks: W35 (24-30 Aug 2026) and W36 (31 Aug-6 Sep) choose every setting (train on one, test on the "
             "other, both ways); W37 (7-13 Sep) is locked and reported once; labels stop on 13 Sep.",
             "- Adoption rule: a change is adopted only with >= +0.02 mean gain on the primary metric and a win on "
             "both selection weeks.",
             "- Every number has a 95% CI (stratified bootstrap, Wilson for proportions, DeLong for paired AUCs) and "
             "a baseline. W38-W41 (14 Sep-10 Oct) are prospective checks only; the frozen 13 Sep model is the clean "
             "out-of-time test, current-model numbers on those weeks are post-hoc (see M5).",
             "- Population: Orion-monitored PCs; virtual machines excluded; target = device-health ticket vs every "
             "other device (other-ticket devices and healthy controls).", "",
             "## Contents", "", *[f"{i}. {t}" for i, (t, _) in enumerate(SECTIONS, 1)],
             f"{len(SECTIONS) + 1}. Limitations L1-L30", ""]
    missing = []
    for i, (title, f) in enumerate(SECTIONS, 1):
        p = RES / f
        if not p.exists():
            missing.append(f)
            continue
        body = p.read_text(encoding="utf-8")
        body = re.sub(r"\A# [^\n]*\n", "", body)   # the section title replaces the report's own H1
        parts += ["---", "", f"## {i}. {title}", "", demote(body.strip(), 1), ""]
    parts += ["---", "", f"## {len(SECTIONS) + 1}. Limitations L1-L30", "", limitations(), ""]
    text = mask("\n".join(parts), hosts, serials)
    (OUT / "REVIEW_PACK.md").write_text(text, encoding="utf-8")
    left = leftovers(text, hosts, serials)
    check = ["# Review pack identifier check", "", f"*{datetime.now():%Y-%m-%d %H:%M}: scan of REVIEW_PACK.md "
             f"({len(text):,} characters) against {len(hosts):,} known hostnames and {len(serials):,} serials, plus "
             "patterns for ticket numbers, e-mails, BigQuery names, absolute paths and the local user name.*", "",
             "| identifier type | leftovers | examples (hashed) |", "|---|---:|---|",
             *[f"| {k} | {len(v)} | {', '.join(A.key(x, 'chk') for x in v[:5]) if v else '-'} |"
               for k, v in left.items()], "",
             f"Missing reports: {', '.join(missing) if missing else 'none'}.", ""]
    from orion_ew.common import privacy as P    # personal-column values, IP / MAC addresses (configs/privacy.yaml)
    scan = P.scan_text(text)
    check += ["## Privacy scan (scripts/privacy_scan.py rules)", "", "| kind | count |", "|---|---:|",
              *[f"| {k} | {v} |" for k, v in scan.items()], ""]
    (OUT / "REVIEW_PACK_CHECK.md").write_text("\n".join(check), encoding="utf-8")
    print("\n".join(check))


if __name__ == "__main__":
    main()
