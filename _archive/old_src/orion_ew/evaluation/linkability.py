"""M3 - Linkability control: does the model detect device health, or just "devices that file tickets"?

Positives are devices with a device-health ticket and negatives are clean controls with no ticket at all, so a model
could score well by learning what ticket-filing (or SNOW-linkable) devices look like. Control: score the devices
whose first ticket was NOT device health (access, software, peripheral, network) with the same models.
  * device health vs other-ticket devices  - the linkability control (both groups filed a linked ticket);
  * other-ticket devices vs clean controls - how much the model flags any ticket-prone device;
  * device health vs clean controls        - the usual headline, for reference.
Production target (device health vs clean controls), plus a model trained only on linked devices (device health vs
other tickets) as a check. Same folds as M1 / T22 (W35 -> W36, W36 -> W35, W35+W36 -> W37).
Run: python3 -m orion_ew.evaluation.linkability
"""

import numpy as np
import pandas as pd

from orion_ew.evaluation import baselines as BL
from orion_ew.common import config as C
from orion_ew.evaluation import evaluation as EV
from orion_ew.models import model as M
from orion_ew.evaluation.ablation import selection_folds
from orion_ew.evaluation.beyond_type import boot_within
from orion_ew.evaluation.beyond_type import within_auc
from orion_ew.common.config import module_paths as _paths, module_settings as _cfg

RESULTS = _paths("evaluation.linkability")["RESULTS"]
N_BOOT = _cfg("evaluation", "linkability")["N_BOOT"]
VARIANTS = {"Full model": (C.FEATURE_COLS, True), "Telemetry only": (C.FEATURE_COLS, False),
            "Profile only": ([], True)}
HW = _cfg("evaluation", "linkability")["HW"]
LINKED = _cfg("evaluation", "linkability")["LINKED"]
GROUPS = _cfg("evaluation", "linkability")["GROUPS"]
CONTRASTS = _cfg("evaluation", "linkability")["CONTRASTS"]


def predictions():
    df = pd.read_parquet(C.TRAINING_SET)
    df = df[df["source"] != "feedback"].reset_index(drop=True)
    grp = np.where(df["label_hw"] == 1, "health", np.where(df["label_any"] == 1, "other", "control"))
    hw = df["host"].map(pd.read_parquet(C.DEVICES).drop_duplicates("host").set_index("host")["model"]) \
        .fillna("unknown").astype(str).to_numpy()
    y = df["label_hw"].to_numpy()
    prod = grp != "other"            # production target: device health vs clean controls
    linked = grp != "control"
    folds, _ = selection_folds(df)
    parts = []
    for name, tr, te in folds:
        out = pd.DataFrame({"fold": name, "group": grp[te], "issue_type": df.loc[te, "issue_type"].to_numpy()})
        for v, (cols, profile) in VARIANTS.items():
            x = df[cols + (C.PROFILE_COLS if profile else [])].to_numpy()
            out[v] = M.fit(x[tr & prod], y[tr & prod], profile=profile).predict_proba(x[te])[:, 1]
        x = df[C.FEATURE_COLS + C.PROFILE_COLS].to_numpy()
        out[LINKED] = M.fit(x[tr & linked], y[tr & linked], profile=True).predict_proba(x[te])[:, 1]
        trp = tr & prod
        out[HW] = BL.scores(df[trp], df[te], y[trp], hw[trp], hw[te])["base_hw_model_rate"]
        parts.append(out)
    return pd.concat(parts, ignore_index=True), folds[-1][0]


def contrast(d, a, b, score, locked, n_boot):
    """(locked-week AUC with CI, pooled fold-stratified AUC with CI) of group a (positive) vs group b."""
    s = d[d["group"].isin([a, b])]
    y = (s["group"] == a).astype(int).to_numpy()
    lk = (s["fold"] == locked).to_numpy()
    r = EV.auc_with_ci(y[lk], s[score].to_numpy()[lk], n_boot)
    g = s["fold"].to_numpy()
    pooled = within_auc(y, s[score].to_numpy(), g)
    return {"locked": r["value"], "locked_ci": (r["ci_low"], r["ci_high"]), "pooled": pooled,
            "pooled_ci": tuple(boot_within(y, s[score].to_numpy(), g, n_boot)),
            "n_pos": int(y[lk].sum()), "n_neg": int((1 - y[lk]).sum())}


def by_issue(d, score, locked):
    """Locked-week AUC of device health vs each other-ticket type."""
    s = d[d["fold"] == locked]
    h = s[s["group"] == "health"]
    rows = []
    for t, o in s[s["group"] == "other"].groupby("issue_type"):
        if len(o) >= 20:
            y = np.r_[np.ones(len(h)), np.zeros(len(o))]
            r = EV.auc_with_ci(y, np.r_[h[score], o[score]], N_BOOT)
            rows.append({"other-ticket type": t, "devices": len(o), "ROC-AUC vs device health":
                         f"{r['value']:.3f} ({r['ci_low']:.3f}-{r['ci_high']:.3f})",
                         "mean score": f"{o[score].mean():.3f}"})
    rows.append({"other-ticket type": "(device health, for reference)", "devices": len(h),
                 "ROC-AUC vs device health": "-", "mean score": f"{h[score].mean():.3f}"})
    rows.append({"other-ticket type": "(clean controls, for reference)", "devices": int((s["group"] == "control").sum()),
                 "ROC-AUC vs device health": "-", "mean score": f"{s.loc[s['group'] == 'control', score].mean():.3f}"})
    return pd.DataFrame(rows)


def run(log=print, n_boot=N_BOOT):
    RESULTS.mkdir(parents=True, exist_ok=True)
    log("[M3] linkability control: scoring device-health, other-ticket and clean-control devices on 3 folds")
    d, locked = predictions()
    d.to_parquet(C.EVAL / "m3_predictions.parquet", index=False)
    res = {c: {v: contrast(d, a, b, v, locked, n_boot) for v in [*VARIANTS, HW, LINKED]
               if not (v == LINKED and b == "control")} for a, b, c in CONTRASTS}
    for c, rows in res.items():
        log(f"  {c}: " + " | ".join(f"{v} {r['locked']:.3f}/{r['pooled']:.3f}" for v, r in rows.items()))
    write_md(res, d, locked, by_issue(d, "Full model", locked), n_boot)
    log(f"  wrote {RESULTS.relative_to(C.ROOT)}/m3_linkability.md")
    return res


def write_md(res, d, locked, issues, n_boot):
    f = lambda v, ci: f"{v:.3f} ({ci[0]:.3f}-{ci[1]:.3f})"
    lk = d[d["fold"] == locked]["group"].value_counts()
    lines = ["# M3 - Linkability control", "",
             "*Question: positives are device-health ticket devices and negatives are clean controls with no ticket, "
             "so does the model learn device health, or just what a ticket-filing / SNOW-linkable device looks like? "
             "Control group: devices whose first ticket was not device health (access, software, peripheral, "
             "network). They are linked to SNOW exactly like the positives, so the model should NOT rank them high "
             "if it measures device health.*", "",
             f"Locked week ({locked}): {lk.get('health', 0)} device-health, {lk.get('other', 0)} other-ticket, "
             f"{lk.get('control', 0)} clean-control devices. Models are trained on the training fold only with "
             "production settings and the production target (device health vs clean controls); the last row of the "
             "first table is a full model trained on linked devices only (device health vs other tickets). Pooled = "
             "fold-stratified ROC-AUC over the three out-of-sample folds (pairs compared only within a fold). 95% "
             f"CIs: DeLong (locked) and bootstrap ({n_boot}, pooled).", ""]
    for c, rows in res.items():
        t = pd.DataFrame([{"score": v, f"ROC-AUC {locked}": f(r["locked"], r["locked_ci"]),
                           "ROC-AUC pooled": f(r["pooled"], r["pooled_ci"])} for v, r in rows.items()])
        lines += [f"## {c}", "", EV._md(t, index=False), ""]
    lines += ["## Device health vs each other-ticket type (full model, locked week)", "", EV._md(issues, index=False), ""]
    hv = res[CONTRASTS[0][2]]
    full, tel, prof = hv["Full model"], hv["Telemetry only"], hv["Profile only"]
    oc = res[CONTRASTS[1][2]]["Full model"]
    lines += ["## Reading", "",
              f"- Among devices that all filed a linked ticket, the full model ranks device-health devices above "
              f"other-ticket devices at ROC-AUC {full['pooled']:.3f} ({full['pooled_ci'][0]:.3f}-"
              f"{full['pooled_ci'][1]:.3f}) pooled; telemetry alone {tel['pooled']:.3f}, profile alone "
              f"{prof['pooled']:.3f}. "
              + ("The CI is above 0.5: part of the signal is specific to device health, not to ticket-filing."
                 if full["pooled_ci"][0] > 0.5 else
                 "The CI includes 0.5: the model does not separate device-health tickets from other tickets, so its "
                 "headline AUC mostly measures ticket-proneness / linkability."),
              f"- Other-ticket devices vs clean controls: ROC-AUC {oc['pooled']:.3f} ({oc['pooled_ci'][0]:.3f}-"
              f"{oc['pooled_ci'][1]:.3f}). The further this is above 0.5, the more the model also flags devices that "
              "will file any ticket; part of the headline AUC is that general signal.",
              "- Labels use the device's first ticket in the window; a device whose first ticket was not device health "
              "but later filed one stays in the other-ticket group (a small, conservative contamination).", ""]
    (RESULTS / "m3_linkability.md").write_text("\n".join(lines), encoding="utf-8")


if __name__ == "__main__":
    run()
