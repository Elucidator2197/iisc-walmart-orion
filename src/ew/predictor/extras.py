"""Tier 2 candidates of architecture B, tried before on the 11e frame (PLAN 4.5): survival models, CNN and GRU on the raw daily
values, tsfresh summaries, and one model per device group.

  survival_cox / survival_rsf  time to ticket (days from the reference day + 1; rows without a ticket are censored at the
                               horizon + 1), the score is the risk; the concordance index is reported beside ROC-AUC
  cnn / gru                    1-D convolution / recurrent network on the 43 daily values of the 15 readings (standardised on
                               the training rows, missing days zero with a mask channel), class-weighted cross entropy
  tsfresh                      tsfresh features of the daily series, selected on the training rows at a false-discovery rate,
                               added to the 135 inputs of the reference forest
  per_group                    a separate reference forest per value of chassis, maker, role or country (small groups use the
                               global model)
Settings: configs/contests/extras.yaml. Each candidate returns the validation predictions, every measure of
ew.evaluation.metrics and its resolved parameters. Heavy ones take a training sample (the setting train_sample).
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

import numpy as np
import pandas as pd

from ew.cases import features as F
from ew.contest.candidate import Candidate, Skip
from ew.core import paths
from ew.evaluation import metrics as M
from ew.predictor import families
from ew.predictor.families import matrix, plain_params, score_with_metrics

KEY = ["pc_key", "ref_day"]


def window_tensor(table: pd.DataFrame, span: int) -> np.ndarray:
    """[n, span + 1, 15] daily values ending at each row's window end (NaN where a day has no reading)."""
    n = len(table)
    out = np.full((n, span + 1, len(F.METRICS)), np.nan, dtype=np.float32)
    end = table["end_day"].to_numpy(int)
    pcs = table["pc_key"].to_numpy(str)
    order = np.argsort(end, kind="mergesort")
    start = 0
    while start < n:
        first = end[order[start]]
        stop = start
        while stop < n and end[order[stop]] < first + 7:
            stop += 1
        idx = order[start:stop]
        store = F.WindowStore(F.load_telemetry(sorted(set(pcs[idx])), F.from_day(int(end[idx].min()) - span), F.from_day(int(end[idx].max()))))
        for i in idx:
            if pcs[i] in store.index:
                d, v = store.window(pcs[i], int(end[i]), span)
                out[i, d - (end[i] - span)] = v
        start = stop
    return out


def survival_targets(table: pd.DataFrame, horizon: int):
    """(durations, events): days from the reference day + 1 for cases, horizon + 1 (censored) for the others."""
    y = table["label"].to_numpy(int)
    lead = (pd.to_datetime(table["ticket_opened"]).dt.normalize() - pd.to_datetime(table["ref_day"]).dt.normalize()).dt.days.to_numpy(float)
    t = np.where((y == 1) & ~np.isnan(lead), np.clip(lead, 0, horizon) + 1, horizon + 1)
    return t, y


def concordance(t, e, risk) -> float:
    if int(np.sum(e)) == 0:
        raise Skip("no case in the validation rows: no admissible pair for the concordance")
    from lifelines.utils import concordance_index
    return float(concordance_index(t, -np.asarray(risk), e))


class ExtrasCandidate(Candidate):
    """Setting: {kind, ...}; see the module text for the kinds."""

    def __init__(self, cfg: Dict[str, Any]):
        super().__init__(name="extras", family="extras", simplicity_rank=1, requires=("sklearn",))
        self.cfg, self.x = cfg, cfg["extras"]

    # ---------------------------------------------------------------- helpers
    def _reference(self, params):
        spec = self.cfg["study"]["models"][params.get("model", "reference")]
        return spec["family"], dict(spec["params"])

    def _finish(self, valid, score, train, x_tr, model_for_nab, seed, extra=None):
        th = dict(self.cfg["thresholds"])
        if model_for_nab is None:
            th["nab_train_sample"] = 0
        metrics = M.fold_metrics(valid, score, th)
        if extra:
            metrics.update(extra)
        preds = pd.DataFrame({"pc_key": valid["pc_key"].to_numpy(), "ref_day": pd.to_datetime(valid["ref_day"]).astype(str).to_numpy(),
                              "label": valid["label"].to_numpy(int), "score": np.asarray(score, float)})
        return preds, metrics

    def _sample(self, train, params, seed):
        n = params.get("train_sample")
        if n and len(train) > int(n):
            idx = np.sort(np.random.RandomState(seed).choice(len(train), int(n), replace=False))
            return train.iloc[idx].reset_index(drop=True)
        return train

    # ---------------------------------------------------------------- kinds
    def fit_score(self, train, valid, params, seed):
        kind = params["kind"]
        return getattr(self, f"_{kind}")(train, valid, params, seed)

    def _prep135(self, train, valid):
        from sklearn.impute import SimpleImputer
        from sklearn.preprocessing import StandardScaler
        x_tr, x_va = train[F.FEATURE_COLS].to_numpy(float), valid[F.FEATURE_COLS].to_numpy(float)
        imp = SimpleImputer(strategy="median", keep_empty_features=True).fit(x_tr)
        sc = StandardScaler().fit(imp.transform(x_tr))
        z_tr, z_va = sc.transform(imp.transform(x_tr)), sc.transform(imp.transform(x_va))
        keep = z_tr.std(axis=0) > 1e-9
        return z_tr[:, keep], z_va[:, keep]

    def _survival_cox(self, train, valid, params, seed):
        from lifelines import CoxPHFitter
        z_tr, z_va = self._prep135(train, valid)
        t, e = survival_targets(train, int(self.x["horizon_days"]))
        cols = [f"c{i}" for i in range(z_tr.shape[1])]
        df = pd.DataFrame(z_tr, columns=cols)
        df["T"], df["E"] = t, e
        cph = CoxPHFitter(penalizer=float(params["penalizer"])).fit(df, duration_col="T", event_col="E")
        risk = cph.predict_partial_hazard(pd.DataFrame(z_va, columns=cols)).to_numpy(float)
        tv, ev = survival_targets(valid, int(self.x["horizon_days"]))
        preds, metrics = self._finish(valid, risk, train, None, None, seed, {"concordance": concordance(tv, ev, risk)})
        return preds, metrics, {"kind": "survival_cox", "penalizer": params["penalizer"], "inputs": int(z_tr.shape[1]), "train_rows": int(len(train))}

    def _survival_rsf(self, train, valid, params, seed):
        from sksurv.ensemble import RandomSurvivalForest
        from sksurv.util import Surv
        train = self._sample(train, params, seed)
        z_tr, z_va = self._prep135(train, valid)
        t, e = survival_targets(train, int(self.x["horizon_days"]))
        rsf = RandomSurvivalForest(n_estimators=int(params["n_estimators"]), min_samples_leaf=int(params["min_samples_leaf"]),
                                   n_jobs=-1, random_state=seed).fit(z_tr, Surv.from_arrays(e.astype(bool), t))
        risk = rsf.predict(z_va)
        tv, ev = survival_targets(valid, int(self.x["horizon_days"]))
        preds, metrics = self._finish(valid, risk, train, None, None, seed, {"concordance": concordance(tv, ev, risk)})
        return preds, metrics, {**{k: v for k, v in rsf.get_params().items() if isinstance(v, (int, float, str, bool, type(None)))}, "train_rows": int(len(train))}

    def _deep_arrays(self, train, valid):
        span = int(self.x["span"])
        a_tr, a_va = window_tensor(train, span), window_tensor(valid, span)
        mu = np.nanmean(a_tr.reshape(-1, a_tr.shape[2]), axis=0)
        sd = np.nanstd(a_tr.reshape(-1, a_tr.shape[2]), axis=0)
        mu, sd = np.nan_to_num(mu), np.where(np.nan_to_num(sd) > 1e-9, sd, 1.0)

        def prep(a):
            m = np.isnan(a)
            z = np.where(m, 0.0, (a - mu) / sd)
            return np.concatenate([z, m.astype(np.float32)], axis=2).astype(np.float32)
        return prep(a_tr), prep(a_va)

    def _deep(self, net_fn, train, valid, params, seed):
        import torch
        from torch import nn
        torch.set_num_threads(1)         # one thread: torch and scikit-learn / XGBoost OpenMP runtimes deadlock in one process on macOS
        torch.manual_seed(seed)
        np.random.seed(seed)
        d = self.x["deep"]
        a_tr, a_va = self._deep_arrays(train, valid)
        y = train["label"].to_numpy(np.float32)
        net = net_fn(a_tr.shape[2], params)
        opt = torch.optim.Adam(net.parameters(), lr=float(d["learning_rate"]), weight_decay=float(d["weight_decay"]))
        pos_weight = torch.tensor([(len(y) - y.sum()) / max(1.0, y.sum())])
        loss_fn = nn.BCEWithLogitsLoss(pos_weight=pos_weight)
        xt, yt = torch.from_numpy(a_tr), torch.from_numpy(y)
        bs = int(d["batch_size"])
        for _ in range(int(d["epochs"])):
            net.train()
            perm = torch.randperm(len(yt))
            for i in range(0, len(yt), bs):
                b = perm[i:i + bs]
                opt.zero_grad()
                loss_fn(net(xt[b]).squeeze(1), yt[b]).backward()
                opt.step()
        net.eval()
        with torch.no_grad():
            logit = torch.cat([net(torch.from_numpy(a_va[i:i + 4096])).squeeze(1) for i in range(0, len(a_va), 4096)]).numpy()
        score = 1.0 / (1.0 + np.exp(-logit))
        preds, metrics = self._finish(valid, score, train, None, None, seed)
        return preds, metrics, {**{k: v for k, v in params.items()}, **{f"deep_{k}": v for k, v in d.items()}, "torch_params": int(sum(p.numel() for p in net.parameters()))}

    def _cnn(self, train, valid, params, seed):
        from torch import nn

        def net(c_in, p):
            c, k = int(p["channels"]), int(p["kernel"])
            class Net(nn.Module):
                def __init__(self):
                    super().__init__()
                    self.conv = nn.Sequential(nn.Conv1d(c_in, c, k, padding=k // 2), nn.ReLU(), nn.Conv1d(c, c, k, padding=k // 2), nn.ReLU(),
                                              nn.AdaptiveMaxPool1d(1))
                    self.out = nn.Linear(c, 1)

                def forward(self, x):
                    return self.out(self.conv(x.transpose(1, 2)).squeeze(2))
            return Net()
        return self._deep(net, train, valid, params, seed)

    def _gru(self, train, valid, params, seed):
        from torch import nn

        def net(c_in, p):
            class Net(nn.Module):
                def __init__(self):
                    super().__init__()
                    self.rnn = nn.GRU(c_in, int(p["hidden"]), num_layers=int(p["layers"]), batch_first=True)
                    self.out = nn.Linear(int(p["hidden"]), 1)

                def forward(self, x):
                    return self.out(self.rnn(x)[0][:, -1])
            return Net()
        return self._deep(net, train, valid, params, seed)

    def _tsfresh(self, train, valid, params, seed):
        from tsfresh import extract_features, select_features
        from tsfresh.feature_extraction import EfficientFCParameters, MinimalFCParameters
        from tsfresh.utilities.dataframe_functions import impute
        train = self._sample(train, params, seed)
        span = int(self.x["span"])

        fill = np.nan_to_num(np.nanmean(window_tensor(train, span).reshape(-1, len(F.METRICS)), axis=0))

        def long(table, offset):
            a = window_tensor(table, span)
            n = len(table)
            df = pd.DataFrame({"id": np.repeat(np.arange(n) + offset, span + 1), "time": np.tile(np.arange(span + 1), n)})
            for j, m in enumerate(F.METRICS):
                col = a[:, :, j].reshape(-1)
                df[m] = np.where(np.isnan(col), fill[j], col)       # tsfresh accepts no NaN: missing days take the training mean
            return df
        fc = EfficientFCParameters() if params.get("feature_set", "efficient") == "efficient" else MinimalFCParameters()
        jobs = int(self.x["tsfresh_jobs"])
        f_tr = extract_features(long(train, 0), column_id="id", column_sort="time", default_fc_parameters=fc, n_jobs=jobs, disable_progressbar=True)
        f_va = extract_features(long(valid, len(train)), column_id="id", column_sort="time", default_fc_parameters=fc, n_jobs=jobs, disable_progressbar=True)
        f_tr, f_va = impute(f_tr), impute(f_va)
        y = pd.Series(train["label"].to_numpy(int), index=f_tr.index)
        sel = select_features(f_tr, y, fdr_level=float(params["fdr_level"]))
        cols = list(sel.columns)
        family, mparams = self._reference(params)
        x_tr = np.column_stack([train[F.FEATURE_COLS].to_numpy(float), f_tr[cols].to_numpy(float)])
        x_va = np.column_stack([valid[F.FEATURE_COLS].to_numpy(float), f_va[cols].reindex(f_va.index)[cols].to_numpy(float)])
        model = families.build_model(family, mparams, seed).fit(x_tr, train["label"].to_numpy(int))
        score = model.predict_proba(x_va)[:, 1]
        preds, metrics = self._finish(valid, score, train, None, None, seed, {"tsfresh_features_selected": len(cols), "fdr_level": params["fdr_level"]})
        return preds, metrics, {**plain_params(model), "tsfresh_selected": len(cols)}

    def _per_group(self, train, valid, params, seed):
        reg = pd.read_parquet(paths.get_fleet_store() / "pcs.parquet", columns=["pc_key", params["by"]]).drop_duplicates("pc_key").set_index("pc_key")[params["by"]]
        g_tr = train["pc_key"].map(reg).fillna("(none)").astype(str).to_numpy()
        g_va = valid["pc_key"].map(reg).fillna("(none)").astype(str).to_numpy()
        family, mparams = self._reference(params)
        x_tr, x_va = matrix(train, False), matrix(valid, False)
        y = train["label"].to_numpy(int)
        glob = families.build_model(family, mparams, seed).fit(x_tr, y)
        score = glob.predict_proba(x_va)[:, 1]
        pg, used = self.x["per_group"], []
        for g in sorted(set(g_va)):
            m_tr = g_tr == g
            if m_tr.sum() >= int(pg["min_rows"]) and y[m_tr].sum() >= int(pg["min_cases"]):
                sub = families.build_model(family, mparams, seed).fit(x_tr[m_tr], y[m_tr])
                score[g_va == g] = sub.predict_proba(x_va[g_va == g])[:, 1]
                used.append(g)
        preds, metrics = self._finish(valid, score, train, None, None, seed, {"groups_with_own_model": len(used), "groups": int(len(set(g_va)))})
        return preds, metrics, {**plain_params(glob), "by": params["by"], "groups_with_own_model": used}


def make_extras_candidates(cfg: Dict[str, Any]) -> Dict[str, Candidate]:
    return {"extras": ExtrasCandidate(cfg)}
