"""List every ticket column that holds a date/time: dtype, first/last value, share empty (all weekly files)."""
import glob, re, pandas as pd, pyarrow.parquet as pq
OUT = "docs/eda/linked_times/"
fs = sorted(glob.glob("data/store/tickets/2026-W*.parquet"))
schema = pq.ParquetFile(fs[0]).schema_arrow
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}([ T]\d{2}:\d{2}(:\d{2})?)?")
# candidates: native timestamp dtype, or string columns whose non-empty values look like dates in any of 3 sampled files
cands = {}
for f in (fs[0], fs[len(fs)//2], fs[-1]):
    t = pd.read_parquet(f)
    for c in t.columns:
        s = t[c].dropna().astype(str)
        s = s[s.str.strip() != ""]
        s = s[s.str.len() <= 40]  # free-text columns (notes, comments) are not date columns and must not be echoed
        if s.empty: continue
        if "datetime" in str(t[c].dtype) or (len(s) and s.head(500).map(lambda v: bool(DATE_RE.match(v))).mean() > 0.9):
            cands[c] = str(t[c].dtype)
    del t
rows = []
for c, dt in cands.items():
    n = 0; empty = 0; vals = []
    for f in fs:
        s = pd.read_parquet(f, columns=[c])[c]
        n += len(s)
        e = s.isna() | (s.astype(str).str.strip() == "")
        empty += int(e.sum())
        v = s[~e].astype(str)
        if len(v): vals.append((v.iloc[0], v.iloc[-1]))
    rows.append(dict(column=c, dtype=dt, first_value=vals[0][0] if vals else "", last_value=vals[-1][1] if vals else "",
                     rows=n, share_empty=round(empty / n, 4)))
df = pd.DataFrame(rows)
df.to_csv(OUT + "T0_date_columns.csv", index=False)
print(df.to_string())
