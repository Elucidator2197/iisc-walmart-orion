"""Issue B, round 2: fixes, new readings, four arms. A PC on a Saturday alert day S, which of 8 issues opens a ticket for it in [S, S+7).

New package and new contest (configs/contests/frame_v3.yaml, its own frame hash); it reads the ticket and fleet stores, the refreshed population of results/issue_b_refresh and
the round-1 results (read only) and writes only under results/frame_v3/, reports/frame_v3/ and docs/build_log/FRAME_V3*.md. It never reads a reading value dated W37 or later, never
scores the test weeks (W37-W41) or the live weeks (W42-W43), and never runs freeze or score-locked.
"""
