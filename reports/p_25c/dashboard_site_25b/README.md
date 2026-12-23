# Orion Early Warning: dashboard site

One small static website: the four pages of the thesis dashboard (This week's alerts, One PC, Fleet health, How well it works) with a week selector for the validation weeks 11-15 and the test weeks 16-18.
Masked names only. Nothing in the folder talks to the network.

## Open it

- **Double-click `index.html`** (any current browser). The data files are scripts that set a variable, so no server is needed.
- Or run `python serve.py` in this folder (Python 3 standard library only) and open the address it prints (default http://127.0.0.1:8765/).

The folder can be copied to another machine and still works: the stylesheet, the script and all data are inside it.

## Use it

- The tabs and the week selector are at the top. The address holds the state, for example `#/alerts?week=15&rows=1971` or `#/pc?week=15&pc=1971`, so Back, Reload and links work.
- This week's alerts: Previous / Next and a box to jump to a row sit in the slim bar under the list. Click a row to open that PC on the One PC page.
- One PC with no PC chosen shows the PC picked by the thesis rule for the week (header "Example PC"). A week with no such PC says so in one line. A row whose saved data lacks the reasons or the daily readings cannot be opened (test weeks 16-18 have no saved reasons).

## Files

- `index.html`: the entry page. `assets/style.css`, `assets/app.js`: the stylesheet and the script (no numbers in it); `assets/fonts/` holds a note only (see Font).
- `data/common.js` (texts, steps, the page-1 tiles), `data/week_11.js` ... `data/week_18.js` (one list each, with the per-PC data), `data/fleet.js`, `data/results.js` (pages 3 and 4).

## Rebuild

From the project folder (reads saved files only; needs the scores of `reports/p_25b/scores/`, written by `docs/build_log/P_25B_scripts/s1_score.py`, and refuses to run when its controls did not pass):

    PYTHONPATH=src nice -n 19 .venv/bin/python -m dashboard.build_site

## Font

The pages use the same font stack as the v6 dashboard and the thesis images: `Inter, system-ui, -apple-system, "Segoe UI", sans-serif`. v6 never loaded a font file: Inter is not installed on the machine that made the thesis images, so
the browser used its system UI font. No font file is copied here (the system UI font may not be redistributed, and a copy renders differently from the original), and nothing is fetched from the internet. A viewer without
Inter sees its own system font. To pin a font, put a licensed font file in `assets/fonts/` and add an `@font-face` rule to `assets/style.css`.
