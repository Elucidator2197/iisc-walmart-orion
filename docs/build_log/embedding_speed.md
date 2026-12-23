# Embedding speed

Measured by `ew.explain.embed.time_embedding` on 1,000 tickets of 2026-W36, model all-MiniLM-L6-v2, cpu, batch size 256, 6 torch threads; model load not included. Raw numbers: `docs/build_log/AG6_counts/embedding_speed.json`.

| measure | value |
|---|---|
| tickets embedded | 1,000 |
| seconds | 6.42 |
| tickets per second | 155.7 |
| vector size, type | 384, float16 |
| of these, tickets with a saved embedding | 1,000 |
| cosine between the fresh and the saved embedding, mean / minimum | 0.999999 / 0.999881 |

## Time to embed more tickets at this speed

| tickets | hours |
|---|---|
| this sample: 1,000 | 0.00 |
| one week of tickets (mean of W35 to W39): 103,366 | 0.18 |
| the saved embeddings: 669,597 | 1.19 |
