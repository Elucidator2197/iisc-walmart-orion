**all: 723 tickets**

| method | right in top 3 | right first |
|---|---|---|
| B1 issue popularity | 227 = 31.4% [27.8, 35.4] | 97 = 13.4% [11.0, 16.1] |
| B2 issue + hardware model | 333 = 46.1% [42.1, 50.0] | 187 = 25.9% [22.3, 29.3] |
| B3 the PC's own last label | 341 = 47.2% [43.5, 51.1] | 188 = 26.0% [22.4, 29.4] |
| walk alone (PageRank, history-only graph) | 338 = 46.7% [43.0, 50.7] | 160 = 22.1% [18.8, 25.7] |
| ranker without graph | 335 = 46.3% [42.7, 50.3] | 203 = 28.1% [24.8, 31.5] |
| ranker with graph (GraphH) | 362 = 50.1% [46.2, 54.0] | 201 = 27.8% [24.3, 31.4] |

| paired difference | in top 3 (points) | first (points) |
|---|---|---|
| graph gain (ranker with minus without) | +3.7 [+0.9, +6.1] (+27 tickets) | -0.3 [-1.8, +1.4] (-2 tickets) |
| ranker with graph minus B3 | +2.9 [+0.1, +5.7] (+21 tickets) | +1.8 [-1.0, +4.6] (+13 tickets) |
| ranker with graph minus B2 | +4.0 [+0.8, +7.3] (+29 tickets) | +1.9 [-1.3, +5.1] (+14 tickets) |
| ranker without graph minus B3 | -0.8 [-2.9, +1.4] (-6 tickets) | +2.1 [-0.5, +4.6] (+15 tickets) |
| walk minus B3 | -0.4 [-3.4, +2.5] (-3 tickets) | -3.9 [-6.6, -1.0] (-28 tickets) |
