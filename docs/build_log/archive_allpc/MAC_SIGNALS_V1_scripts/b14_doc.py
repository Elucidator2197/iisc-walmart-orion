"""B14: writes docs/build_log/MAC_SIGNALS_V1.md from b14_template.md (the text) and b13_tables.all_tables() (every table, built from the files of reports/mac_signals_v1/).
{{NAME}} in the template is replaced by the table of that name; {{FREE_DISK}} and {{SCAN}} come from the command line.
Run from the project root:
  .venv/bin/python -I docs/build_log/MAC_SIGNALS_V1_scripts/b14_doc.py [--free-disk "29 GiB"] [--scan "66 files scanned, 0 hits"]"""

import argparse
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import b13_tables  # noqa: E402

ROOT = HERE.parents[2]
ap = argparse.ArgumentParser()
ap.add_argument("--free-disk", default="(not measured yet)")
ap.add_argument("--scan", default="(not run yet)")
args = ap.parse_args()

text = (HERE / "b14_template.md").read_text(encoding="utf-8")
tables = b13_tables.all_tables()
tables["FREE_DISK"] = args.free_disk
tables["SCAN"] = args.scan
used = set(re.findall(r"\{\{([A-Z0-9_]+)\}\}", text))
missing = used - set(tables)
if missing:
    raise SystemExit(f"placeholders without a value: {sorted(missing)}")
for k in sorted(used):
    text = text.replace("{{" + k + "}}", tables[k])
if "{{" in text or "}}" in text:
    raise SystemExit("a placeholder is left in the text")
out = ROOT / "docs" / "build_log" / "MAC_SIGNALS_V1.md"
out.write_text(text, encoding="utf-8")
unused = sorted(set(tables) - used)
print(f"{out.relative_to(ROOT)}: {len(text.splitlines())} lines, {len(text):,} characters; {len(used)} placeholders filled; tables not used: {unused}")
