# READ_ONLY_21E: two definitions in the mixed design (4 Nov 2026)

Code read only. Nothing was trained, scored, pulled or run, and git was not used. Paths are under `src/ew/`. Line numbers are those of the files on 4 Nov.

## 1. Mixed design: daily scores to one value per PC-Saturday

**Short answer: there is no aggregation over days.** The detectors do not score each of the 43 days before a Saturday. They score each *alert day* once, and the fusion classifier reads the score of the alert day that is the Saturday itself. In terms of your list, that is a "last day" value: the reading of the day before the alert day, compared with the 28 days before that.

**How the daily score is made.**
- `mixed/scores.py::run` (mixed_v1) and `mixed/scores_v2.py::run` (mixed_v2) compute a family score for each of the 105 alert days, 25 May to 6 Sep. The current value is the reading of the day before the alert day. This is `tcs = arange(105) + 28` (`scores.py:155`, `scores_v2.py:71`).
- The baseline is the PC's own previous 28 days (`own_days` 28, at least 7 values). The peer reference is the same hardware model on the same day.
- Within one day, the columns of a family are combined into one family score. In mixed_v2 this is `algos/detector/robust_zscore_capped.py::family_scores_full` (line 146): the mean of the first `top_k` capped column distances. The chosen setting is `configs/algorithms.yaml:130`: cap 5, **top_k 1**, own_and_peer. So the family score is the **largest capped column distance** of the family, a maximum over columns, not over days. mixed_v1 used the mean of the top 3 (`robust_zscore.py::_family_mean`, line 77).
- The 43 days appear only in the scorable rule. A PC-day has a score only if it has readings on at least 7 of the 43 days before the alert day (`direct_daily/eligible.py::scorable`, line 73). Others are set to NaN: `F3[~scor] = np.nan` in `scores.py:176`, and `grid_v2.py::write_chosen` for mixed_v2.

**How the fusion row gets its value.** A frame row is (PC, `ref_day` = Saturday). `mixed/features.py::Store.lookup` (line 43) converts the Saturday to its alert-day index and reads `F[row, ad, :]`. This is a plain lookup. `family_frame` (line 65) passes it through `transform` (line 58): log(1 + score) for mixed_v1, the score as it is for mixed_v2. There is no maximum, mean, top-k mean or share of unusual days over the week. The score on Friday's reading is the whole value.

**Is it the same for every detector?**
- `robust_zscore` (mixed_v1) and `robust_zscore_capped` (mixed_v2): yes. Both use the alert-day lookup above and differ only in the within-day column step.
- The compare_v1 detectors are the same in one respect and different in another.
  - They are also scored once per (PC, Saturday) with no daily-to-weekly step.
  - Their input windows differ (read from the module docstrings and `compare_v1/det_cube.py` lines 4-9, not traced further):
    - CUSUM (`algos/detector/cusum.py`) uses the 7 days before the alert day against a 28-day baseline, and takes the largest CUSUM over those days and the family's columns.
    - Isolation forest, LOF, ECOD and the autoencoder (`algos/detector/ml_detectors.py`) take the vector of the family's capped day-before distances.

**The knowledge graph's "two most unusual families".**
- This is `kg/query.py::Why.top2` (line 40). The same rule is in `mixed/report.py::why_families` (line 239) for the report.
- It uses the same single alert-day value, with no averaging over days. The differences are in the source file and the ranking:
  - It reads `trigger_scores.npy`, not `family_scores.npy`. This is the family score with ties at the cap broken: cap + (mean of the 3 largest distances clipped at 10)/10, then a seed-0 random order for PC-days with all three at 10 (`grid_v2.py::write_trigger_scores`, line 185).
  - Each family score is turned into a percentile against that family's distribution over the training alert days (`triggers.py::percentile_table`, line 54, built from `day_slice(0, VAL_AD0 - 1)`). The two families with the highest percentiles are kept.
  - In `why_families` (report), a family that triggered an alert goes first.
- So the fusion classifier and the KG see the same underlying daily score of the same alert day, but the KG sees the tie-broken, percentile-ranked version.

**Wording for the thesis:** "The family score of a PC-Saturday is the score of that alert day (the reading of the preceding day against the PC's own previous 28 days and its hardware-model peers), taken as the largest capped column distance of the family. It is not aggregated over the 43-day window; the window only decides whether the PC is scorable."

## 2. Robust z-score, "own or peer"

**Short answer: both are computed and the larger distance is kept** (for the chosen setting `distance = own_and_peer`). If only one reference exists, that one is used. If neither exists, the column has no distance.

**Code.** `algos/detector/robust_zscore_capped.py::_distances` (lines 56-73), called per PC, day and column from `table_pass` (line 138):

```python
med, mad = _window(hist, buf, dev, min_n)            # own median and MAD of the previous 28 days
own_ok  = not np.isnan(med)                           # needs >= 7 values of the 28
peer_ok = pn >= min_n and not np.isnan(pm)            # needs >= 7 PCs of the hardware model with a value that day
if not own_ok and not peer_ok: return nan, nan
scale = col_min
if own_ok  and mad > scale: scale = mad
if peer_ok and pd_ > scale: scale = pd_               # one common scale: max(own MAD, peer MAD, column minimum)
d_own  = abs(x - med) if own_ok  else -1.0
d_peer = abs(x - pm)  if peer_ok else -1.0
z_own  = d_own / scale if own_ok else nan
z_both = max(d_own, d_peer) / scale
```

- `own_and_peer` (the chosen setting) keeps `z_both`: the larger of the two absolute differences |x - own median| and |x - peer median|, divided by **one common scale**, the largest of the own MAD, the peer MAD and the column minimum. Because the scale is common, "larger distance" and "larger |z|" give the same column.
- `own` (the other grid value) keeps `z_own`, which is missing without an own centre.
- The result is capped at 5 (`_q`, `family_scores_full`). Count columns are on log(1 + value) first. The peer median and MAD come from `algos/detector/robust_zscore.py::peer_stats` (line 104), over the PCs of the same hardware model that day. They include the PC itself, and a PC with no recorded hardware model has no peer distance.

**Difference from mixed_v1.** `algos/detector/robust_zscore.py::_distance` (lines 35-60) divided each difference by **its own** MAD (floor 1e-6): z_own = |x - own median| / max(own MAD, 1e-6), z_peer likewise, and kept the larger z. mixed_v2 replaced that with the common scale above. Table A.1 should say "larger of own and peer, on a common scale" for mixed_v2, and "larger of the own and the peer z-score, each on its own MAD" for mixed_v1.
