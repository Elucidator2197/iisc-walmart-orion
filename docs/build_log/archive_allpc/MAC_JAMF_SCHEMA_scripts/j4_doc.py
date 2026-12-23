"""J4: writes docs/build_log/MAC_JAMF_SCHEMA.md from j4_template.md (the text) and j4_md.all_values() (every table and number, built from the files of reports/mac_jamf_schema/).
{{NAME}} in the template is replaced by the value of that name; {{FREE_DISK}} and {{SCAN}} come from the command line.
Run from the project root:
  .venv/bin/python -I -B docs/build_log/MAC_JAMF_SCHEMA_scripts/j4_doc.py [--free-disk "29 GiB"] [--scan "66 files scanned, 0 hits"]"""

import argparse
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import j4_md  # noqa: E402

ROOT = HERE.parents[2]
ap = argparse.ArgumentParser()
ap.add_argument("--free-disk", default="(not measured yet)")
ap.add_argument("--scan", default="(not run yet)")
args = ap.parse_args()

text = (HERE / "j4_template.md").read_text(encoding="utf-8")
vals = j4_md.all_values()
vals["FREE_DISK"] = args.free_disk
vals["SCAN"] = args.scan
used = set(re.findall(r"\{\{([A-Z0-9_]+)\}\}", text))
missing = used - set(vals)
if missing:
    raise SystemExit(f"placeholders without a value: {sorted(missing)}")
for k in sorted(used, key=len, reverse=True):
    text = text.replace("{{" + k + "}}", vals[k])
if "{{" in text or "}}" in text:
    raise SystemExit("a placeholder is left in the text")
out = ROOT / "docs" / "build_log" / "MAC_JAMF_SCHEMA.md"
out.write_text(text, encoding="utf-8")
print(f"{out.relative_to(ROOT)}: {len(text.splitlines())} lines, {len(text):,} characters; {len(used)} placeholders filled; values not used: {len(set(vals) - used)}")
