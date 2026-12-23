# Fusion scaling check (ROUNDS step 0b)

Question: how is each detector score put on a common scale before the scores are combined, and is that scale fitted on training rows only and applied unchanged to the validation week?

## Where training and validation scores come from
`src/ew/fusion/contest.py:78-86` (`FusionCandidate.fit_score`): `tr = build_data(train, fold, "train", ...)` (out-of-fold detector scores of the training weeks), `va = build_data(valid, fold, "valid", ...)` (scores of detectors fitted on the training weeks), then `comb.fit(tr, seed)` and `comb.score(va)`. The label of the validation rows is used only for the metrics (`contest.py:89`).

## The common scale
- `src/ew/fusion/base.py:38-51` `Ecdf`: `fit` stores the sorted training scores of each column (`:42`); `transform` returns the share of training scores at or below a value (`:50`, `searchsorted`), so a score becomes its **percentile in the training out-of-fold distribution**, a number in [0, 1] whatever the unit of the detector.
- `base.py:89-92` `Combiner.fit` fits the two `Ecdf` objects on the training `FusionData` only; `base.py:94-95` `Combiner.p(d)` applies them, unchanged, to any rows (the validation week). Nothing of the validation rows enters the scale.
- Missing scores stay NaN in `p` (`base.py:54-58`); the weight-free methods skip them, the learning methods use 0.5 (`base.py:71-78`, `design`).

## Method by method
| method | file:line | scaling before combining | fitted on training only? |
|---|---|---|---|
| average | `average.py:13-15` | `nanmean(self.p(d))` = mean of training percentiles | yes (ECDF) |
| maximum | `maximum.py:13-15` | `nanmax(self.p(d))` | yes (ECDF) |
| geometric mean | `geometric_mean.py:18-20` | `exp(nanmean(log(p + 1e-6)))` of training percentiles | yes (ECDF) |
| noisy-OR | `noisy_or.py:16-18` | `1 - prod(1 - p)` of training percentiles (always in [0, 1]) | yes (ECDF) |
| rank average | `rank_average.py:14-17` | `within_set_ranks` (`base.py:61-68`): the percentile **rank inside the rows being scored** | **no: no fitting; the validation week is ranked against itself** (see below) |
| weighted rank average | `weighted_rank_average.py:15-18`, fit `:24-36`, score `:38-40` | the same within-set ranks; the weight on the log score is chosen on the training rows (`:30-34`) | weight yes; ranks are inside the scored rows (see below) |
| calibrated average | `calibrated_average.py:15-32` | training percentiles (`:17`), then one calibrator per column fitted on the training percentiles and the label (`:18-21`), applied unchanged (`:25-31`) | yes |
| logistic | `logistic.py:18-25` | `design(self.p(d))`: training percentiles, 0.5 for missing | yes |
| gradient boosting | `gradient_boosting.py:16-24` | the same design | yes |
| stacking | `stacking.py:18-24` | the same design (C chosen by 5-fold CV inside the training rows) | yes |
| MLP | `mlp.py:16-23` | the same design | yes |

## What the check found
1. Every method that needs scores between 0 and 1 (average, maximum, geometric mean, noisy-OR) receives training **percentiles**, never raw scores. No change was needed in the fusion code.
2. **Exception to "fitted on training rows only":** `rank_average` and `weighted_rank_average` rank the validation scores inside the validation rows (their documented definition, PLAN 5.4: "no training distribution is used"). They are scale free (a detector 1,000 times larger gives the same ranks, tested), they use no label, but the scale of a validation row depends on the other rows scored with it, so they need the whole week to be scored together. Not changed: replacing the rank by the training percentile would turn `rank_average` into the same method as `average`. Logged as OQ-78 for the user.
3. Test `tests/unit/test_fusion_scaling.py`: for every method, a detector whose scores are 1,000 times larger gives the identical fused score (11 methods); for the weight-free methods the fused score follows both detectors equally (correlation with each detector's rank within 0.15 and above 0.4); the percentile of a validation row does not change when other validation rows are removed (percentile methods), and does change for rank average (the exception, asserted).
