"""23-R item 1: issues per ticket (validation 1,346 / 1,359 / 1,798, training 4,686) and double counting in 'named right' / 'predicted'."""
import numpy as np, pandas as pd
from r_common import *

B = Base()
weeks = make_weeks(B)
infos = [list_info(W, saved_scores(W)) for W in weeks]      # saved weekly A4 scores, calibration W28-W31 (21-R)
rows = []
def dist(F, name, pop):
    n = F.sum(1)
    rows.append(dict(population=name, definition=pop, tickets=len(F), links=int(F.sum()), one=int((n == 1).sum()), two=int((n == 2).sum()), three_plus=int((n >= 3).sum()), two_or_more=int((n >= 2).sum())))

Tn = ticket_table(B, weeks, "new"); To = ticket_table(B, weeks, "old")
Fn, Fo = flags(Tn), flags(To)
dist(Fo, "validation, all tickets of the 8 issues, any PC (old window Sat..Fri)", "1,798")
dist(Fo[To["scor"].to_numpy()], "validation, scorable, old window (Sat..Fri, as the frame rows)", "1,359")
dist(Fn, "validation, 21-R window Sun..Sat, any PC", "1,784")
dist(Fn[Tn["scor"].to_numpy()], "validation, scorable, 21-R window (base)", "1,346")
# training: tickets of the 8 issues opened in the label windows of W22-W31 (Sat 30 May .. Fri 7 Aug), any PC
tt = B.tt
day = tt["opened"].dt.normalize(); s = sat_of(day)
m = s.isin(S.TRAIN_SATURDAYS).to_numpy()
dist(B.FL[m], "training, all tickets of the 8 issues, W22-W31 windows (any PC)", "4,686")
# the same by every issue (first issue vs each)
pd.DataFrame(rows).to_csv(OUT23 / "i1_issues_per_ticket.csv", index=False)
print(pd.DataFrame(rows).to_string())

# double counting on the base: tickets with 2+ issues; how many have 2+ of their issues in the top 3; hit counted once
H = hits(Tn, weeks, infos)
sc = Tn["scor"].to_numpy()
F = Fn
multi = (F.sum(1) >= 2) & sc
out = []
top3_in = np.zeros(len(Tn), int)
for i, W in enumerate(weeks):
    mm = ((Tn["wi"] == i) & Tn["scor"]).to_numpy()
    rr = Tn.loc[mm, "row"].to_numpy()
    ok = np.take_along_axis(F[mm], infos[i]["top3"][rr], axis=1)
    top3_in[mm] = ok.sum(1)
mm = multi
out.append(dict(item="scorable tickets with 2+ issues", n=int(mm.sum())))
out.append(dict(item="  of them hit (an issue in the top 3), counted once", n=int((H["h3"] & mm).sum())))
out.append(dict(item="  of them with 2+ of their issues in the top 3 (would be 2 hits if issues were counted)", n=int(((top3_in >= 2) & mm).sum())))
out.append(dict(item="  of them hit in first place", n=int((H["h1"] & mm).sum())))
out.append(dict(item="all scorable tickets, hit in top 3 (each ticket once)", n=int(H["h3"][sc].sum())))
out.append(dict(item="sum over tickets of the number of their issues in the top 3 (if counted per issue)", n=int(top3_in[sc].sum())))
for sh in (0.1, 0.25, 1.0, 5.0):
    P = predicted(Tn, H, weeks, sh)
    out.append(dict(item=f"predicted at {sh}% (each ticket once)", n=int(P.sum())))
    out.append(dict(item=f"  of them multi-issue tickets", n=int((P & mm).sum())))
pd.DataFrame(out).to_csv(OUT23 / "i1_double_count.csv", index=False)
print(pd.DataFrame(out).to_string())
