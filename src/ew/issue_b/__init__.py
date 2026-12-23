"""Issue B: the direct model for issue prediction (round 1). A PC on a Saturday reference day, eight issue labels, one model per issue.

New package and new contest (configs/contests/issue_b.yaml); it reads the ticket and fleet stores and the issue rules of docs/eda/issues but writes only under
results/issue_b/, reports/issue_b/ and docs/build_log/ISSUE_B*.md. It never reads the freeze marker, never runs freeze or score-locked and never scores W37-W41.
"""
