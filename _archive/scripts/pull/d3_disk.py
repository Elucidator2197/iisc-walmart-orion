#!/usr/bin/env python3
"""Prompt D3: disk position from D3's own files, next to the measured free space.

The macOS swap files (/System/Volumes/VM/swapfile*) live in the same APFS container as the project and grow with memory
pressure. They are not D3 data, but they lower the free space that df / shutil report. So the position is given twice:
  free_live        what the drive reports now (the runner's guard uses this one; it is the cautious number)
  d3_now           free space at the start of D3 (disk_budget.json) minus the gz D3 wrote (Orion + ServiceNow)
  after_store      d3_now minus the store build of the new Orion gz (0.65 parquet GB per gz GB)
  room             gz GB that phase B could still add: (after_store - line) / 1.65, never below 0
"""
import json
import shutil
from pathlib import Path

GB = 1e9
VM = Path("/System/Volumes/VM")


def swap_gb():
    try:
        return sum(p.stat().st_size for p in VM.glob("swapfile*")) / GB
    except OSError:
        return float("nan")


def position(root, run, orion_gz, snow_gz):
    b = json.loads((Path(run) / "disk_budget.json").read_text())
    free_live = shutil.disk_usage(root).free / GB
    d3_now = b["free_now_gb"] - orion_gz - snow_gz
    after_store = d3_now - 0.65 * orion_gz
    line = b["keep_free_after_d3_gb"]
    return {"start": b["free_now_gb"], "free_live": free_live, "swap": swap_gb(), "d3_now": d3_now, "after_store": after_store,
            "line": line, "room": max(0.0, (after_store - line) / 1.65), "cap": b["max_orion_d3_gz_gb"], "snow_budget": b["snow_gz_gb"]}
