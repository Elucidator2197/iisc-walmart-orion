"""Shared helpers of the weekly Orion EDA (read only on all project data).
Run every script from the project root with .venv/bin/python3 (it has duckdb); scripts take no arguments.
Outputs go to docs/eda/orion/, intermediates to SCR (outside docs/, they hold salted keys / hosts)."""
import os, shutil, sys, time
import duckdb

ROOT = str(__import__("pathlib").Path(__file__).resolve().parents[4])
OUT = f"{ROOT}/docs/eda/orion/"
# Scratch folder (intermediates with salted keys / host names; outside docs/) and the two input files that live in earlier sessions' scratch folders.
# Set before running:  ORION_EDA_SCRATCH=<dir>  ORION_STEP0_SALT=<salt file of step 0>  ORION_ISSUES_P=<P.parquet written by docs/eda/issues/scripts/02_funnel_and_population.py>
SCR = os.environ["ORION_EDA_SCRATCH"].rstrip("/") + "/"
STEP0_SALT = os.environ["ORION_STEP0_SALT"]
SAMPLE_MOD = 20                     # same 1-in-20 PC sample as step 0: hash(salt || lower(trim(short host))) % 20 = 0
MIN_FREE_GB = 15
LOG = OUT + "run.log"
os.makedirs(SCR, exist_ok=True)
os.makedirs(SCR + "duck_tmp", exist_ok=True)


def log(msg):
    line = time.strftime("%Y-%m-%d %H:%M:%S ") + msg
    print(line, flush=True)
    with open(LOG, "a") as f:
        f.write(line + "\n")


def free_gb():
    return shutil.disk_usage(SCR).free / 1e9


def check_disk(where=""):
    g = free_gb()
    if g < MIN_FREE_GB:
        log(f"STOP: free disk {g:.1f} GB is under {MIN_FREE_GB} GB {where}")
        sys.exit(2)
    return g


def salt():
    return open(STEP0_SALT).read().strip()


def connect(db=None, mem="14GB", threads=6):
    con = duckdb.connect(db or ":memory:")
    con.execute(f"SET memory_limit='{mem}'; SET threads={threads}; SET temp_directory='{SCR}duck_tmp'; SET preserve_insertion_order=false; SET max_temp_directory_size='8GB'")
    return con


def week_of(col):
    """ISO week label of a DATE expression, from the row's own date."""
    return f"(strftime({col}, '%G') || '-W' || lpad(CAST(week({col}) AS VARCHAR), 2, '0'))"


def qi(n):
    return '"' + n.replace('"', '""') + '"'


def safe_parquet(glb):
    """SQL source over weekly parquet files whose text columns may be JSON-typed in some files and VARCHAR in others (plain union_by_name then fails):
    every JSON column is cast to VARCHAR file by file and the files are unioned by name."""
    import glob as _g
    c = duckdb.connect()
    parts = []
    for f in sorted(_g.glob(glb)):
        d = c.execute(f"DESCRIBE SELECT * FROM read_parquet('{f}')").fetchall()
        js = [r[0] for r in d if str(r[1]).upper().startswith("JSON")]
        rep = f" REPLACE ({', '.join(qi(x) + '::VARCHAR AS ' + qi(x) for x in js)})" if js else ""
        parts.append(f"SELECT *{rep} FROM read_parquet('{f}')")
    c.close()
    return "(" + " UNION ALL BY NAME ".join(parts) + ")"
