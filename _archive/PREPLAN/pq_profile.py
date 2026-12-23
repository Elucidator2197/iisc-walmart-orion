import sys, json, re, hashlib, glob, collections
sys.path.insert(0, "<project>/src")
import pyarrow.parquet as pq, pyarrow.compute as pc, pyarrow as pa, pandas as pd
from ew.core import privacy
SALT = privacy.get_salt()
def sk(v, p="id"):
    return p + "_" + hashlib.sha256((SALT + str(v).strip().lower()).encode()).hexdigest()[:12]
B = "<project>/data/store/"
out = {}
# ---- registry
f = B + "fleet/pcs.parquet"
t = pq.read_table(f)
df = t.to_pandas()
reg = dict(rows=len(df), distinct_pc_key=int(df.pc_key.nunique()), first=str(df.first_day.min()), last=str(df.last_day.max()), cols=[])
for c in df.columns:
    s = df[c]
    if c == "serials":
        miss = int((s.map(lambda x: x is None or len(x) == 0)).sum()); ex = [f"[{len(x)} serial(s), salted: {', '.join(sk(y,'sn') for y in x[:2])}]" for x in s[s.map(lambda x: x is not None and len(x) > 0)].head(3)]
    else:
        miss = int(s.isna().sum() + (s.astype(str).str.strip() == "").sum() - 0)
        vals = s.dropna().astype(str)
        if c in ("host",): ex = [sk(v, "host") for v in vals.drop_duplicates().head(3)]
        elif c == "pc_key": ex = list(vals.head(3))
        else: ex = list(vals.drop_duplicates().head(3))
    reg["cols"].append(dict(name=c, type=str(t.schema.field(c).type), missing=miss, ex=ex, distinct=int(s.astype(str).nunique()) if c != "serials" else None))
ex_rows = df.sample(5, random_state=1).copy()
ex_rows["host"] = ex_rows.host.map(lambda x: sk(x, "host")); ex_rows["serials"] = ex_rows.serials.map(lambda x: f"[{len(x)} salted serial(s)]")
reg["example_rows"] = ex_rows.astype(str).to_dict("records")
reg["group_counts"] = {k: int(v) for k, v in df.exclusion.fillna("(none)").value_counts().items()}
reg["in_population"] = int(df.in_population.sum())
reg["ambiguous"] = int(df.ambiguous.sum())
reg["profile_history"] = dict(rows=pq.ParquetFile(B + "fleet/profile_history.parquet").metadata.num_rows)
out["registry"] = reg
# ---- tickets
files = sorted(glob.glob(B + "tickets/2026-W*.parquet"))
files = [x for x in files if re.search(r"2026-W(\d\d)\.parquet$", x) and int(re.search(r"W(\d\d)", x).group(1)) <= 39]
skipped = [x.split("/")[-1] for x in sorted(glob.glob(B + "tickets/2026-W*.parquet")) if x not in files]
schema = pq.ParquetFile(files[0]).schema_arrow
cols = schema.names
tot = 0; miss = collections.Counter(); per_week = {}
distinct_nums = set(); pcs = set(); first = None; last = None
for fpath in files:
    tb = pq.read_table(fpath); n = tb.num_rows; tot += n
    wk = fpath.split("/")[-1][:-8]; per_week[wk] = n
    for c in cols:
        a = tb[c]
        nm = a.null_count
        if pa.types.is_string(a.type):
            nm = int(pc.sum(pc.or_(pc.is_null(a), pc.equal(pc.utf8_trim_whitespace(pc.fill_null(a, "")), ""))).as_py() or 0)
        miss[c] += nm
    distinct_nums.update(tb["number"].to_pylist())
    for pk in ("pc_key_v5",):
        pcs.update(x for x in tb[pk].to_pylist() if x)
    mn, mx = pc.min(tb["opened_at_ts"]).as_py(), pc.max(tb["opened_at_ts"]).as_py()
    first = mn if first is None or (mn is not None and mn < first) else first
    last = mx if last is None or (mx is not None and mx > last) else last
tk = dict(files=len(files), skipped_files=skipped, rows=tot, distinct_number=len(distinct_nums), distinct_pc_key_v5=len(pcs), first=str(first), last=str(last), per_week=per_week, ncols=len(cols))
# examples + distinct ratios + safe vocabulary from W30
w = pd.read_parquet(files[[i for i, x in enumerate(files) if x.endswith("2026-W30.parquet")][0]])
tk["profile_week"] = "2026-W30"; tk["profile_rows"] = len(w)
IDRE = re.compile(r"(caller|_by$|assigned_to|on_behalf|contact|manager|watch_list|assignee|phone|street|zip|city|serial|host|^cmdb_ci$|^number$|sys_id|url|correlation|pc_key|callback|group_list|user_input|parent_incident|caused_by|problem_id|^rfc$|parent|u_request$|u_requested_item|attached|^u_knowledge)", re.I)
DATE = re.compile(r"^\d{4}-\d\d-\d\d")
tokcallers = collections.defaultdict(set)
callers = w["caller_id"].fillna("").astype(str)
TEXTLIKE = [c for c in cols if pa.types.is_string(schema.field(c).type) and w[c].dropna().astype(str).str.len().mean() > 40] if len(w) else []
WORD = re.compile(r"[a-z]{3,}")
for c in ("short_description", "description", "work_notes", "comments", "close_notes"):
    if c in w:
        for txt, cal in zip(w[c].fillna("").astype(str).head(40000), callers.head(40000)):
            for tkn in set(WORD.findall(txt.lower())):
                s = tokcallers[tkn]
                if len(s) < 40: s.add(cal)
safe = {k for k, v in tokcallers.items() if len(v) >= 30}
def safe_text(txt, n=14):
    toks = re.findall(r"[A-Za-z]{3,}|\S", str(txt))[:60]
    keep = [t if (t.lower() in safe and t.islower() or t.lower() in safe and t[0].isupper() and t[1:].islower() and t.lower() in safe) else "·" for t in toks]
    return " ".join(keep[:n])
colinfo = []
for c in cols:
    ty = str(schema.field(c).type); s = w[c]
    nd = s.astype(str).nunique(); ratio = nd / max(1, len(w))
    vals = s.dropna().astype(str); vals = vals[vals.str.strip() != ""]
    kind = "other"
    idlike = bool(IDRE.search(c)) and c != "contact_type"
    if vals.empty: ex = []; kind = "empty in profile week"
    elif idlike or (ratio > 0.2 and ty.startswith("string") and not DATE.match(vals.iloc[0]) and vals.str.len().mean() <= 40):
        kind = "identifier / near-unique (salted)"; ex = [sk(v) for v in vals.drop_duplicates().head(3)]
    elif DATE.match(vals.iloc[0]):
        ex = [str(v)[:19] for v in vals.drop_duplicates().head(3)]
    elif nd <= 300 and vals.str.len().max() <= 60:
        ex = [str(v)[:60] for v in vals.drop_duplicates().head(3)]
    else:
        kind = "free text (shown through the safe-word filter)"; ex = [safe_text(v) for v in vals.head(3)]
    colinfo.append(dict(name=c, type=ty, missing=int(miss[c]), missing_share=miss[c] / tot, kind=kind, ex=ex, distinct_profile_week=int(nd)))
tk["cols"] = colinfo
show = ["number", "opened_at_ts", "state", "priority", "category", "subcategory", "assignment_group", "contact_type", "issue_type", "resolution", "is_device_health", "linked", "link_v5", "pc_key_v5", "short_description"]
rows = w[show].sample(5, random_state=2).copy()
for c in ("number", "pc_key_v5"): rows[c] = rows[c].map(lambda v: sk(v) if isinstance(v, str) and v else v)
rows["short_description"] = rows["short_description"].map(safe_text)
tk["example_rows"] = rows.astype(str).to_dict("records")
tk["states"] = {str(k): int(v) for k, v in w["state"].value_counts().head(8).items()}
tk["linked_share_all"] = None
out["tickets"] = tk
# ticket_links + labels sizes
tl = pq.ParquetFile(B + "tickets/ticket_links.parquet"); out["ticket_links"] = dict(rows=tl.metadata.num_rows, cols=tl.schema_arrow.names)
json.dump(out, open("pq_profile.json", "w"), default=str, indent=1)
print("ok", tot, len(files), skipped)
