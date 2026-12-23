#!/usr/bin/env python3
"""Prompt 11g step 0a (filing): move the Prompt D3 and D4 pulls from data/incoming into data/raw with
scripts/move_raw_to_store.py's checksummed rename (sha256 before and after, logged in data/raw/_move_log.csv).
Only these folders are filed: d3_* (16 Orion pulls), snow_history_2, snow_repull_D3, D4_tickets. Copies of pulls that
are already filed (retired_pcs/readings, snow_completeness, snow_refresh_2026-10-24, the W43 ext file) and unfiled
non-raw material (fleet_names, fleet_details, manifests) stay in data/incoming."""
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import move_raw_to_store as M  # noqa: E402
import p11g_common as P  # noqa: E402

TOPS = lambda rel: rel.split("/")[1].startswith("d3_") or rel.split("/")[1] in ("snow_history_2", "snow_repull_D3", "D4_tickets")  # noqa: E731


def main():
    tm = P.Timer("11g step 0a filing")
    moves, unknown = M.plan(["incoming"])
    sel = [m for m in moves if TOPS(m[0])]
    left = [u for u in unknown if TOPS(u[0])]
    P.log(f"filing {len(sel)} files; not mappable among the selected folders: {len(left)} {left[:5]}")
    if "--plan" in sys.argv:
        for m in sel[:8]:
            print(m)
        return
    M.run(sel, log=P.log)
    P.add_rows([P.row("11g step 0a filing", "D3 / D4 pulls filed into data/raw (checksummed rename)", f"{len(sel)} files", "", "files", len(sel),
                      "filed; sha256 equal before and after (move_raw_to_store.run stops otherwise)", "data/raw/_move_log.csv", pop="raw files")])
    tm.done({"files": len(sel)})


if __name__ == "__main__":
    main()
