"""The privacy scan (AG8; src/ew/evaluation/privacy_scan.py): it catches a planted example of every kind, counts per kind and per file, never writes or prints a value, does not open
the weekly files of the locked weeks before the freeze, and refuses files that must never be scanned. Every test runs on a temporary root with a tiny store of its own."""

import copy
import subprocess
from pathlib import Path

import pandas as pd
import pytest

from ew.core import config, paths
from ew.evaluation import privacy_scan as PS

ROOT = Path(__file__).resolve().parents[2]
PY = str(ROOT / ".venv" / "bin" / "python")

HOST, SERIAL, STORED_TICKET, PERSON = "wm0042node", "sn7788abcd", "cs0098765", "jane roe"
LOCKED_HOST = "lockedhost77"
PLANTED_EMAIL, PLANTED_IP, PLANTED_MAC, PLANTED_TOKEN = "someone@example.com", "10.20.30.40", "AA:BB:CC:DD:EE:FF", "ghp_" + "a1B2c3D4" * 4
PLANTED_REGEX_TICKET, PLANTED_PATH, PLANTED_LOGIN, PLANTED_CLOUD = "INC0099887", "/Users/someone/project", "planteduser7", "acme-warehouse-proj"


def make_store(root: Path) -> None:
    fleet, tickets = root / "data" / "store" / "fleet", root / "data" / "store" / "tickets"
    (fleet).mkdir(parents=True)
    (tickets).mkdir(parents=True)
    pd.DataFrame({"pc_key": ["pc_1", "pc_2"], "host": [HOST.upper(), "alpha"], "serials": [[SERIAL.upper()], ["x"]]}).to_parquet(fleet / "pcs.parquet")
    pd.DataFrame({"number": [STORED_TICKET.upper()], "caller_id": ["Jane Roe"], "assigned_to": ["admin"], "linked_host": [HOST.upper()], "u_serial_number": [SERIAL.upper()],
                  "u_department_city": ["x" * 120]}).to_parquet(tickets / "2026-W05.parquet")
    pd.DataFrame({"number": ["cs0000001"], "linked_host": [LOCKED_HOST]}).to_parquet(tickets / "2026-W40.parquet")


def plant(root: Path, text: str, name: str = "planted.md") -> Path:
    path = root / "docs" / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def test_the_scan_catches_a_planted_example_of_every_kind(temp_root):
    make_store(temp_root)
    plant(temp_root, f"""The device {HOST.upper()} and the serial {SERIAL} were seen. The stored ticket {STORED_TICKET} and {PLANTED_REGEX_TICKET} were opened
by {PERSON.title()} who wrote to {PLANTED_EMAIL} from {PLANTED_IP} (adapter {PLANTED_MAC}). The key was {PLANTED_TOKEN}. See {PLANTED_PATH}.
The account {PLANTED_LOGIN} copied a table of {PLANTED_CLOUD}.""")
    cfg = copy.deepcopy(PS.settings())
    cfg["identifiers"]["cloud_terms"] = [PLANTED_CLOUD]
    ids = PS.load_identifiers(cfg, users=[PLANTED_LOGIN])
    res = PS.run(ids=ids, cfg=cfg)
    assert res.total == {PS.HOSTS: 1, PS.SERIALS: 1, PS.NUMBERS: 2, PS.PERSONAL: 1, PS.EMAILS: 1, PS.NETWORK: 2, PS.TOKENS: 1, PS.CLOUD: 1, PS.LOGIN: 1, PS.PATHS: 1}, res.total
    assert res.found == 12 and list(res.per_file) == ["docs/planted.md"] and res.per_file["docs/planted.md"] == res.total
    # what was loaded, as counts: the host "alpha" is a plain word, "admin" is one word, the 120-character value is a text
    assert res.loaded["hostnames loaded"] == 1 and res.loaded["serial numbers loaded"] == 1 and res.loaded["personal values loaded"] == 1
    assert res.loaded["locked-week files not read"] == 1 and res.loaded["store files read"] == 2


def test_no_value_reaches_a_saved_file_or_the_console_text(temp_root):
    make_store(temp_root)
    plant(temp_root, f"{HOST} {SERIAL} {STORED_TICKET} {PLANTED_REGEX_TICKET} {PERSON} {PLANTED_EMAIL} {PLANTED_IP} {PLANTED_MAC} {PLANTED_TOKEN} {PLANTED_PATH}")
    res = PS.run(ids=PS.load_identifiers(users=[PLANTED_LOGIN]))
    summary = pd.read_csv(paths.get_privacy_scan_path(), dtype=str, keep_default_na=False)
    files = pd.read_csv(paths.get_privacy_scan_files_path(), dtype=str, keep_default_na=False)
    assert list(summary.columns) == ["section", "name", "count"] and list(files.columns) == ["file", "kind", "count"]
    assert list(summary["section"].unique()) == ["identifiers", "scanned", "findings"]
    assert summary[summary["name"] == "total findings"]["count"].iloc[0] == str(res.found) and set(files["file"]) == {"docs/planted.md"}
    assert files.set_index("kind")["count"].astype(int).to_dict() == res.per_file["docs/planted.md"]
    everything = (paths.get_privacy_scan_path().read_text() + paths.get_privacy_scan_files_path().read_text() + "\n".join(PS.render(res))).lower()
    for value in (HOST, SERIAL, STORED_TICKET, PLANTED_REGEX_TICKET.lower(), PERSON, PLANTED_EMAIL, PLANTED_IP, PLANTED_MAC.lower(), PLANTED_TOKEN.lower(), PLANTED_PATH.lower()):
        assert value not in everything, "a planted value was written out"


def test_a_clean_tree_has_no_findings_and_the_command_says_so(temp_root, capsys):
    make_store(temp_root)
    plant(temp_root, "Ordinary text: the model was fitted on W05 to W39, version 1.2.3.4 of the tool, a table of 3 columns, ticket format INC0001234, address 127.0.0.1.", "clean.md")
    (temp_root / "reports").joinpath("table.csv").write_text("a,b\n1,2\n", encoding="utf-8")
    assert PS.main() == 0
    out = capsys.readouterr().out
    assert "total findings: 0" in out and "2 files scanned" in out
    summary = pd.read_csv(paths.get_privacy_scan_path(), dtype=str, keep_default_na=False)
    assert summary[summary["name"] == "total findings"]["count"].iloc[0] == "0"
    assert pd.read_csv(paths.get_privacy_scan_files_path()).empty


def test_the_command_exits_1_when_something_is_found(temp_root, capsys):
    make_store(temp_root)
    plant(temp_root, f"mail {PLANTED_EMAIL}")
    assert PS.main() == 1
    assert "e-mail addresses: 1" in capsys.readouterr().out


def test_the_ip_version_and_example_rules():
    ids = PS.Identifiers()
    text = f"version 1.2.3.4 build 5.6.7.8 v9.9.9.9 name@1.2.3.4 127.0.0.1 INC0001234 {PLANTED_IP} and {PLANTED_REGEX_TICKET}"
    got = PS.scan_text(text, ids)
    assert got[PS.NETWORK] == 1 and got[PS.NUMBERS] == 1 and sum(got.values()) == 2, got        # only the plain address and the ticket number that is not the format example
    assert PS.scan_text("/Users/[name]/x and C:\\Users\\x /home/a... and /Users/a\\b", ids)[PS.PATHS] == 0, "a pattern or a placeholder is not a path"


def test_the_identifier_filters(temp_root):
    store = temp_root / "data" / "store"
    (store / "fleet").mkdir(parents=True)
    pd.DataFrame({"host": ["Wm0042Node.corp.example", "laptop", "abcdefgh", "ab12", "testing", "srv9001x"], "serials": [["SN-1", "SN9999XYZ"], [], ["p3425we"], [], [], ["ABCDEFGH"]]}).to_parquet(store / "fleet" / "pcs.parquet")
    ids = PS.load_identifiers(store=store)
    assert ids.hosts == {"wm0042node.corp.example", "wm0042node", "srv9001x"}, "the first label of a full name is added; plain words, short and listed values are not identifiers"
    assert ids.serials == {"sn9999xyz"}, "a list column is flattened; short, listed and letters-only values are dropped"
    cfg = copy.deepcopy(PS.settings())
    cfg["identifiers"]["alphabetic_needs_digit"] = False
    assert "abcdefgh" in PS.load_identifiers(cfg, store=store).hosts and "laptop" not in PS.load_identifiers(cfg, store=store).hosts


def test_personal_values_are_distinctive_names_and_addresses_not_single_words(temp_root):
    idc = PS.settings()["identifiers"]
    got = PS._personal({"jane roe", "admin", "ab", "someone@example.com", "x" * 81, "user 12", "john.smith", "a" * 80}, idc)
    assert got == {"jane roe", "someone@example.com", "user 12", "john.smith"}


def test_the_weekly_files_of_the_locked_weeks_are_not_opened_before_the_freeze(temp_root, monkeypatch):
    make_store(temp_root)
    opened = []
    real_schema, real_table = PS.pq.read_schema, PS.pq.read_table
    monkeypatch.setattr(PS.pq, "read_schema", lambda f, *a, **k: (opened.append(Path(f).name), real_schema(f, *a, **k))[1])
    monkeypatch.setattr(PS.pq, "read_table", lambda f, *a, **k: (opened.append(Path(f).name), real_table(f, *a, **k))[1])
    before = PS.load_identifiers()
    assert LOCKED_HOST not in before.hosts and before.files_locked_not_read == 1 and "2026-W40.parquet" not in opened
    paths.get_freeze_marker().parent.mkdir(parents=True, exist_ok=True)
    paths.get_freeze_marker().write_text("{}")
    after = PS.load_identifiers()
    assert LOCKED_HOST in after.hosts and after.files_locked_not_read == 0 and "2026-W40.parquet" in opened


def test_never_share_folders_and_paths_outside_the_root_are_refused(temp_root, tmp_path):
    (temp_root / ".secrets").mkdir()
    (temp_root / ".secrets" / "salt.txt").write_text("not read", encoding="utf-8")
    (temp_root / "data" / "note.md").write_text("x", encoding="utf-8")
    plant(temp_root, "fine")
    for target in (temp_root / ".secrets", temp_root / "data", temp_root / "data" / "note.md"):
        with pytest.raises(ValueError, match="never_share"):
            PS.collect_files([target])
    outside = tmp_path / "elsewhere"
    outside.mkdir()
    with pytest.raises(ValueError, match="outside the project root"):
        PS.collect_files([outside])
    files, skipped = PS.collect_files([temp_root])
    assert [f.name for f in files] == ["planted.md"] and {why for _, why in skipped} == {"never_share"}, "the root holds never-share folders: they are passed over, never opened"


def test_files_that_are_not_text_or_too_large_are_listed_as_skipped(temp_root):
    plant(temp_root, "text")
    (temp_root / "reports" / "figures").mkdir(parents=True)
    (temp_root / "reports" / "figures" / "f.png").write_bytes(b"\x89PNG not text")
    big = plant(temp_root, "x" * 2000, "big.md")
    cfg = copy.deepcopy(PS.settings())
    cfg["scan"]["max_file_mb"] = 0.001
    files, skipped = PS.collect_files([temp_root / "docs", temp_root / "reports"], cfg)
    assert [f.name for f in files] == ["planted.md"]
    assert sorted(skipped) == [("docs/big.md", "larger than max_file_mb"), ("reports/figures/f.png", "not a text file")] and big.is_file()
    res = PS.run(ids=PS.Identifiers(), cfg=cfg)
    assert res.scanned == {"files scanned": 1, "files skipped: larger than max_file_mb": 1, "files skipped: not a text file": 1}


def test_extra_paths_are_scanned_and_only_paths_leaves_the_default_targets_out(temp_root):
    plant(temp_root, f"mail {PLANTED_EMAIL}")
    (temp_root / "scratch").mkdir()
    (temp_root / "scratch" / "x.txt").write_text(f"mail {PLANTED_EMAIL} {PLANTED_EMAIL.replace('someone', 'other')}", encoding="utf-8")
    only = PS.run(only_paths=True, extra=[temp_root / "scratch"], ids=PS.Identifiers(), write=False)
    assert only.total[PS.EMAILS] == 2 and list(only.per_file) == ["scratch/x.txt"]
    both = PS.run(extra=[temp_root / "scratch"], ids=PS.Identifiers(), write=False)
    assert both.total[PS.EMAILS] == 3 and sorted(both.per_file) == ["docs/planted.md", "scratch/x.txt"]


def test_the_settings_are_in_the_config_and_name_no_forbidden_word():
    cfg = PS.settings()
    assert set(cfg) >= {"scan", "identifiers", "sources", "output"} and cfg["scan"]["targets"] == ["reports", "docs"]
    assert ".secrets" in cfg["scan"]["never_share"] and "configs/local.yaml" in cfg["scan"]["never_share"]
    assert (paths.get_root() / "configs" / "privacy.yaml").read_text(encoding="utf-8").lower().count("base" + "line") == 0


def test_the_cli_scans_a_temporary_root_and_refuses_the_real_folders(temp_root):
    make_store(temp_root)
    plant(temp_root, "clean text only")
    env = {"PYTHONPATH": "src", "PATH": "/usr/bin:/bin", paths.ROOT_ENV: str(temp_root), paths.RESULTS_ROOT_ENV: str(temp_root / "results"),
           paths.DATA_ROOT_ENV: str(temp_root / "data")}
    ok = subprocess.run([PY, "-m", "ew", "privacy-scan"], cwd=str(ROOT), env=env, capture_output=True, text=True)
    assert ok.returncode == 0 and "total findings: 0" in ok.stdout, (ok.stdout[-300:], ok.stderr[-300:])
    assert paths.get_privacy_scan_path().is_file()
    plant(temp_root, f"mail {PLANTED_EMAIL}", "leak.md")
    bad = subprocess.run([PY, "-m", "ew", "privacy-scan"], cwd=str(ROOT), env=env, capture_output=True, text=True)
    assert bad.returncode == 1 and "e-mail addresses: 1" in bad.stdout and PLANTED_EMAIL not in bad.stdout
    refused = subprocess.run([PY, "-m", "ew", "privacy-scan"], cwd=str(ROOT), env={"PYTHONPATH": "src", "PATH": "/usr/bin:/bin"}, capture_output=True, text=True)
    assert refused.returncode == 3 and "refused" in refused.stderr
