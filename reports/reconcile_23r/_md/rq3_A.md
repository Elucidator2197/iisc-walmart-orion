**group A (past ticket, same issue): 151 tickets**

| method | right in top 3 | right first |
|---|---|---|
| B1 issue popularity | 47 = 31.1% [22.8, 39.9] | 15 = 9.9% [5.5, 14.9] |
| B2 issue + hardware model | 82 = 54.3% [45.5, 63.5] | 47 = 31.1% [22.5, 39.6] |
| B3 the PC's own last label | 89 = 58.9% [50.6, 67.9] | 51 = 33.8% [24.8, 42.7] |
| walk alone (PageRank, history-only graph) | 92 = 60.9% [52.4, 69.4] | 50 = 33.1% [24.2, 41.8] |
| ranker without graph | 92 = 60.9% [52.7, 69.9] | 51 = 33.8% [25.6, 42.6] |
| ranker with graph (GraphH) | 94 = 62.3% [53.5, 70.9] | 52 = 34.4% [26.4, 42.9] |

| paired difference | in top 3 (points) | first (points) |
|---|---|---|
| graph gain (ranker with minus without) | +1.3 [-3.7, +6.0] (+2 tickets) | +0.7 [-3.8, +4.9] (+1 tickets) |
| ranker with graph minus B3 | +3.3 [-1.5, +8.5] (+5 tickets) | +0.7 [-6.1, +7.0] (+1 tickets) |
| ranker with graph minus B2 | +7.9 [+0.0, +16.3] (+12 tickets) | +3.3 [-6.2, +11.9] (+5 tickets) |
| ranker without graph minus B3 | +2.0 [-1.3, +5.6] (+3 tickets) | +0.0 [-7.2, +6.0] (+0 tickets) |
| walk minus B3 | +2.0 [-3.5, +7.6] (+3 tickets) | -0.7 [-3.9, +1.9] (-1 tickets) |
