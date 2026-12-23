"""Issue B, round 2: fixes, new readings, four arms. A PC on a Saturday alert day S, which of 8 issues opens a ticket for it in [S, S+7).

New package and new contest (configs/contests/issue_b2.yaml, its own frame hash); it reads the ticket and fleet stores, the refreshed population of results/issue_b_refresh and
the round-1 results (read only) and writes only under results/issue_b2/, reports/issue_b2/ and docs/build_log/ISSUE_B2*.md. It never reads a reading value dated W37 or later, never
scores the test weeks (W37-W41) or the live weeks (W42-W43), and never runs freeze or score-locked.
"""
