# DASH_24G: "Model A" relabelled "Hardware model X" in three dashboard images (step 24-G, 5 Nov 2026)

Read-only on saved results; validation weeks 11-15 only; no test-week file opened; no git, tests, gate or audit; no pull, no refit. No PC names, serials, user names or ticket numbers. The secrets folder was not named, opened, listed or searched. New files only: this file and `reports/dash_24g/`. Earlier pages and screenshots (`reports/dash_24d/`, `reports/dash_24f/`) were not touched.

## Method

The three saved pages (`reports/dash_24d/PC_24d.html`, `reports/dash_24d/Fleet_24d.html`, `reports/dash_24f/Results_24f.html`) were copied to `reports/dash_24g/` and the text "Model A" was replaced by "Hardware model X" and nothing else. No page was rebuilt, so no row, score, list or count could change. The copies were photographed with the same headless Chrome settings as before (width 1440, deviceScaleFactor 2, height 1100 or the page height if taller). The text checks of 24-D (no dates, months, run names, paths, PC keys, operating-system names, language words) are clean on all three pages.

## Result

| image | file | where "Model A" appeared | now |
|---|---|---|---|
| Figure 3.14, one PC | `reports/dash_24g/fig_3_14_example_alert.png` (2880 x 2808) | nowhere. The page shows the example PC's own mask, "Model H" | unchanged; the image is pixel-identical to the 24-D image |
| Figure 3.15, fleet page | `reports/dash_24g/fig_3_15_fleet.png` (2880 x 2200) | twice, in the "Hardware model" panel: the panel note ("... is the hardware model with the most Driver reinstall tickets; validation weeks, shares only") and the group heading above the share-of-PCs (0.27%) and share-of-tickets (12.7%) bars | "Hardware model X" in both places |
| Figure 4.5, results page | `reports/dash_24g/fig_4_5_results.png` (2880 x 2200) | nowhere (the page has no hardware-model panel, tile or note) | unchanged; pixel-identical to the 24-F image |

Sizes equal the earlier images. Matching pages are in the same folder (`PC_24g.html`, `Fleet_24g.html`, `Results_24g.html`).

## Checks

- **Same model, other masks.** The letters on the PC page ("Model H") are the dashboard's own masks, ordered by how often a hardware model appears on the week-15 list. In that lettering the model now called Hardware model X is "Model F", and the example PC is not on that model (checked against the saved list of 2,890 alerts; 728 of them are on Hardware model X). So "Model H" stays and no other mask is called "Model A" or "Hardware model X" on either page. The Fleet page's "Model A" was the tower model by the 24-E definition (most Driver reinstall tickets), which is the same model as Hardware model X.
- **Nothing else changed.** Figures 3.14 and 4.5: a pixel comparison with the earlier images finds no difference. Figure 3.15: the two label lines are the only text edits (2 changed lines in the HTML); the pixels that differ are the Hardware-model panel and the "Twelve reading families" panel below it, which moved down because the longer note wraps to three lines. The bar values (0.27% / 12.7% and 99.73% / 87.3%) and all other panels are the same.
- **Scores, lists and counts** were not recomputed in this step; the pages were not rebuilt. To read the label check above I ran the 24-D loader once (it reads the saved week-15 validation caches and writes only to the scratch folder).
