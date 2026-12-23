import json, re, os, sys, gzip, collections, hashlib
sys.path.insert(0, "<project>/src")
from ew.core import privacy
SALT = privacy.get_salt()
def sk(v): return "pc_" + hashlib.sha256((SALT + str(v).strip().lower()).encode()).hexdigest()[:12]
DE = os.path.dirname(os.path.abspath(__file__))
IDCOLS = {"computer_name", "host", "computer_id", "serial", "serial_number"}
TEXTCOLS = {"message", "event_evidence", "process_name"}
DATE = re.compile(r"^\d{4}-\d\d-\d\d$"); TS = re.compile(r"^\d{4}-\d\d-\d\d[ T]\d\d:")
def load(t):
    p = f"{DE}/scan_{t}.json"
    return json.load(open(p)) if os.path.exists(p) else None
def merge(res):
    M = dict(rows=0, skipped=0, pcs=set(), pulls=collections.OrderedDict(), cols={}, cat={}, pair_cat=collections.Counter(), sums=collections.Counter(), nonzero=collections.Counter(),
             textlen=0, textn=0, vocab=collections.defaultdict(set), samples={}, textex={}, first=None, last=None, pairs=0, files=len(res))
    for s in res:
        M["rows"] += s["rows"]; M["skipped"] += s["skipped_after_cutoff"]; M["pcs"].update(s["pcs"]); M["pairs"] += s["pairs"]
        p = M["pulls"].setdefault(s["pull"], dict(rows=0, pcs=set(), pairs=0, files=0, first=None, last=None, weeks=set()))
        p["rows"] += s["rows"]; p["pcs"].update(s["pcs"]); p["pairs"] += s["pairs"]; p["files"] += 1; p["weeks"].add(s["week"])
        for k, f in (("first", min), ("last", max)):
            if s[k]:
                p[k] = s[k] if p[k] is None else f(p[k], s[k]); M[k] = s[k] if M[k] is None else f(M[k], s[k])
        for c, d in s["cols"].items():
            m = M["cols"].setdefault(c, dict(n=0, missing=0, sentinel=0, types=collections.Counter(), numeric=0, ex=[], minlen=10**9, maxlen=0))
            if c == "_textex": m["ex"] += d["ex"]; continue
            m["n"] += d["n"]; m["missing"] += d["missing"]; m["sentinel"] += d["sentinel"]; m["numeric"] += d["numeric"]
            m["types"].update(d["types"]); m["minlen"] = min(m["minlen"], d["minlen"]); m["maxlen"] = max(m["maxlen"], d["maxlen"])
            for e in d["ex"]:
                if len(m["ex"]) < 3 and e not in m["ex"]: m["ex"].append(e)
        for c, d in s["cat"].items(): M["cat"].setdefault(c, collections.Counter()).update(d)
        M["pair_cat"].update(s["pair_cat"]); M["sums"].update(s["sums"]); M["nonzero"].update(s["nonzero"]); M["textlen"] += s["textlen"]; M["textn"] += s["textn"]
        for w, v in s["vocab"].items():
            u = M["vocab"][w]
            if len(u) < 40: u.update(v)
        if s["samples"] and s["pull"] not in M["samples"]: M["samples"][s["pull"]] = s["samples"]
        for r in s["samples"]:
            for c in TEXTCOLS:
                v = r.get(c)
                if isinstance(v, str) and v.strip() and len(M["textex"].setdefault(c, [])) < 12 and v not in M["textex"][c]: M["textex"][c].append(v)
    return M
PERSONAL = re.compile(r"(user|logged|principal|owner|email|mail|account|login|upn|^name$|display)", re.I)
IPCOL = re.compile(r"(ipv4|ipv6|dns|gateway|(^|_)ip(_|$)|mac|ssid|bssid|address)", re.I)
IPV4 = re.compile(r"\b\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}\b"); MAC = re.compile(r"\b[0-9A-Fa-f]{2}([:-][0-9A-Fa-f]{2}){5}\b"); EMAIL = re.compile(r"[\w.+-]+@[\w-]+(\.[\w-]+)+")
DOMUSER = re.compile(r"[A-Za-z0-9_-]+\\[A-Za-z0-9._$-]+")
FQDN = re.compile(r"\b[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+){1,}\.[A-Za-z]{2,}\b")
def sanitize(v, ip=False):
    s = str(v)
    s = FQDN.sub(lambda m: "<fqdn>" if re.search(r"[A-Za-z]", m.group(0).rsplit(".", 1)[0]) else m.group(0), s)
    s = EMAIL.sub("<email>", s); s = DOMUSER.sub(lambda m: "<domain/user>", s); s = MAC.sub("<mac>", s)
    if ip: s = IPV4.sub("<ip>", s)
    return s
def example_for(c, e):
    if c in IDCOLS: return sk(e)
    if PERSONAL.search(c): return "<user, salted " + sk(e)[3:] + ">"
    if IPCOL.search(c): return "<network address/name, not shown>" if isinstance(e, str) and (IPV4.search(e) or FQDN.search(e) or re.search(r"[A-Za-z]{4,}", e)) else sanitize(e, ip=True)
    if c == "process_name": return e if isinstance(e, str) and re.fullmatch(r"[A-Za-z0-9_.\- ]{1,40}", e) else "<error/other text, not shown>"
    return sanitize(e)
def safe_vocab(M): return {w for w, v in M["vocab"].items() if len(v) >= 30}
def safe_text(txt, safe, n=28):
    toks = re.findall(r"[A-Za-z]+|\d+|[^\sA-Za-z\d]", str(txt))[:n * 2]
    out = []
    for t in toks:
        if t.isalpha(): out.append(t if t.lower() in safe else "·")
        elif t.isdigit(): out.append("#")
        else: out.append(t)
    return " ".join(out[:n])
def ctype(c, m):
    nonmiss = max(1, m["n"] - m["missing"]); t = m["types"]
    if t.get("int") and not t.get("str"): return "integer"
    if t.get("float") and not t.get("str"): return "float"
    if t.get("str") and m["numeric"] >= 0.98 * nonmiss: return "text holding numbers"
    ex = [e for e in m["ex"] if isinstance(e, str)]
    if ex and all(DATE.match(e) for e in ex): return "text (date)"
    if ex and all(TS.match(e) for e in ex): return "text (timestamp)"
    return "text"
def pct(a, b): return f"{100.0 * a / b:.1f}%" if b else "n/a"
def colstable(M, safe, textex=None):
    L = ["| column | type (as stored) | missing | 3 example values |", "|---|---|---|---|"]
    for c, m in M["cols"].items():
        if c == "_textex": continue
        if c in TEXTCOLS:
            exs = [safe_text(e, safe) for e in (textex or {}).get(c, m["ex"])[:3]]
            if c == "process_name": exs = [example_for(c, e) for e in (textex or {}).get(c, [])[:3]]
        else:
            exs = [example_for(c, e) for e in m["ex"][:3]]
        miss = m["missing"] + 0
        extra = f", {pct(m['sentinel'], m['n'])} sentinel strings" if m["sentinel"] else ""
        L.append(f"| {c} | {ctype(c, m)} | {pct(miss, m['n'])}{extra} | {'; '.join('`' + e.replace('|', '/')[:90] + '`' for e in exs) or '(always empty)'} |")
    return L
def examples(M, pull_order, safe, cols=None):
    for p in pull_order:
        if p in M["samples"]:
            rs = M["samples"][p][:5]; break
    else: return []
    cols = cols or list(rs[0])
    L = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    for r in rs:
        cells = []
        for c in cols:
            v = r.get(c)
            if c in IDCOLS and v is not None: v = sk(v)
            elif c in TEXTCOLS and v is not None: v = example_for(c, v) if c == "process_name" else safe_text(v, safe, 16)
            elif v is not None and (PERSONAL.search(c) or IPCOL.search(c)): v = example_for(c, v)
            elif v is not None: v = sanitize(v)
            cells.append(str(v).replace("|", "/")[:60])
        L.append("| " + " | ".join(cells) + " |")
    return L
def pulltable(M):
    L = ["| pull (file name) | files | rows | distinct PCs | PC-days | rows per PC-day | first day | last day |", "|---|---|---|---|---|---|---|---|"]
    for k, p in M["pulls"].items():
        L.append(f"| {k} | {p['files']} | {p['rows']:,} | {len(p['pcs']):,} | {p['pairs']:,} | {p['rows'] / max(1, p['pairs']):.2f} | {p['first']} | {p['last']} |")
    return L
