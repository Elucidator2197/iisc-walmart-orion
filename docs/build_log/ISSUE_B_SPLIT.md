# Issue B: week blocks, rows and purge

Reference day = the Saturday of each week W22-W41; blocks by the week of the reference day: {'train': [22, 31], 'validation': [32, 36], 'test': [37, 41]}. Label window = 14 days from the reference day; input window ends 3 days before it. Healthy rows are matched to each case on the same Saturday and the same number of days with readings. The test block is built and counted here and is never read by a model.

| block | weeks | rows | case rows | healthy rows | distinct PCs | purged (label window reaches the validation Monday) | label window reaches the next block | rows after purge |
|---|---|---|---|---|---|---|---|---|
| train | W22-W31 | 138747 | 6607 | 132140 | 110922 | 24381 | 24381 | 114366 |
| validation | W32-W36 | 126327 | 2477 | 123850 | 105782 | 0 | 47736 | 126327 |
| test | W37-W41 | 121788 | 2388 | 119400 | 102491 | 0 | 49113 | 121788 |

## Purge

- Train rows whose label window (reference day + 13 days) reaches the first Monday of the validation block are dropped from training (`purged` = True); they stay in the file.
- Validation and test rows whose label window reaches the next block are counted in the last two columns above and kept: validation rows are not used to fit anything in round 1, and the test block is not read by a model. This reading of the brief (purge is for rows used for training, as in the current frame's `purge_<fold>` flags) is stated here so it can be changed: the flag `reaches_next_block` is in every rows file.

Train rows per Saturday:

| week | rows | purged |
|---|---|---|
| 2026-W22 | 11802 | 0 |
| 2026-W23 | 14763 | 0 |
| 2026-W24 | 18480 | 0 |
| 2026-W25 | 15855 | 0 |
| 2026-W26 | 12264 | 0 |
| 2026-W27 | 14238 | 0 |
| 2026-W28 | 13482 | 0 |
| 2026-W29 | 13482 | 0 |
| 2026-W30 | 12957 | 12957 |
| 2026-W31 | 11424 | 11424 |

Frame hashes (input set | scaling):

- `core|raw`: 4eb51c50347ea6415a06baf2e6dd0e344e9d7f2bdb83bf78f4a300023dff87d0
- `core|week`: eb4b98bc0d7bcc023f79623b3227cd8e0fba5a5667c902bcacb9282349c9335d
- `core_events|raw`: 370659d6fdc0093aada0c55611d7f107cbc1b16cf9d0bb436488616029333b93
- `core_events|week`: 254e749cc461e39bc419239915ac89d136631aebf2501dceaf7a8ee89e6ad354

