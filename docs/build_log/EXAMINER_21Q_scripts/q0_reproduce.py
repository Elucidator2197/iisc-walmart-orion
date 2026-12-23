"""21-Q step 0: the 21-R numbers reproduced with q_common (direct: 1,346 base, 1,143 top 3, 341 at 1%, 561 at 5%)."""
import sys
sys.path.insert(0, "docs/build_log/EXAMINER_21Q_scripts")
from q_common import *

B = Base()
weeks = make_weeks(B)
infos = [list_info(W, saved_scores(W)) for W in weeks]
TN = ticket_table(B, weeks, "new")
H = hits(TN, weeks, infos)
sc = TN["scor"].to_numpy()
log(f"tickets {len(TN)}, scorable {sc.sum()}, top3 {(H['h3'] & sc).sum()}, 1% {predicted(TN, H, weeks, 1.0).sum()}, 5% {predicted(TN, H, weeks, 5.0).sum()}")
