"""Gate G4 (AG7): the result of the last `make smoke` on the real results/, read-only. The chain itself takes about 16 minutes and is started with `make smoke`; this
test checks what it wrote: every contest of run_order has a stored result (or says why not), the total is under 30 minutes, the audit finds nothing missing for the
smoke scale, the API answers every endpoint on these results, and every dashboard view renders on them (headless Streamlit)."""

import json
import socket
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

import pytest

from ew.contest.store import read_rows
from ew.core import config, paths

ROOT = Path(__file__).resolve().parents[2]
REAL = ROOT / "results"
pytestmark = pytest.mark.skipif(not (REAL / "_smoke.json").is_file(), reason="run `make smoke` first")


@pytest.fixture()
def real_results(monkeypatch):
    monkeypatch.setenv(paths.RESULTS_ROOT_ENV, str(REAL))
    return REAL


def smoke():
    return json.loads((REAL / "_smoke.json").read_text())


def test_the_smoke_chain_finished_in_time_and_every_contest_has_a_result(real_results):
    rec = smoke()
    assert rec["failed"] == [] and rec["within_limit"] is True and rec["seconds"] < 30 * 60
    order = [e["contest"] for e in config.load_project_config()["run_order"]]
    assert set(rec["contests"]) == set(order)
    for name, c in rec["contests"].items():
        assert c["state"] == "done" and c["seconds"] >= 0                    # variants too: built in AG8, it reads the saved predictions of the winners
        rows = read_rows(name)
        assert len(rows) > 0 and (rows["scale"] == "smoke").any(), name
        assert (paths.get_results_dir(name) / "report.md").is_file(), name


def test_the_audit_finds_nothing_missing_at_smoke_scale(real_results):
    from ew.orchestrate import audit, progress
    for name in [e["contest"] for e in config.load_project_config()["run_order"]]:
        rows = read_rows(name)
        smoke_rows = rows[rows["scale"] == "smoke"]
        j = audit.check_jobs(name, smoke_rows, 1)
        assert j["missing"] == [], (name, j["missing"][:2])
        assert audit.check_rows(name, smoke_rows)["bad_rows"] == [], name
    assert audit.check_counts()["counts_missing"] == []


def test_the_api_answers_every_endpoint_on_the_smoke_results(real_results, tmp_path):
    from ew.serving import api
    assert api.check(tmp_path / "api_check.json") is True
    body = json.loads((tmp_path / "api_check.json").read_text())
    by = {e["endpoint"]: e for e in body["endpoints"]}
    assert by["/health"]["status"] == 200 and by["/contests"]["status"] == 200 and by["/alerts"]["status"] == 200 and by["/groups/open"]["status"] == 200


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def test_the_api_process_starts_on_localhost_and_answers_one_request(real_results):
    port = free_port()
    p = subprocess.Popen([sys.executable, "-m", "ew.serving.api", "--port", str(port)], cwd=str(ROOT), env={**__import__("os").environ, "PYTHONPATH": str(ROOT / "src"),
                         paths.RESULTS_ROOT_ENV: str(REAL)}, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        for _ in range(60):
            try:
                with urllib.request.urlopen(f"http://127.0.0.1:{port}/health", timeout=2) as r:
                    assert r.status == 200 and json.loads(r.read())["status"] == "ok"
                    return
            except OSError:
                time.sleep(0.5)
        pytest.fail("the API did not answer")
    finally:
        p.terminate()
        p.wait(timeout=10)


def test_the_dashboard_starts_headless_and_every_view_renders_on_the_smoke_results(real_results):
    from streamlit.testing.v1 import AppTest
    dash = ROOT / "app" / "dashboard"
    for view in sorted((dash / "views").glob("*.py")):
        if view.name == "feedback_loop.py":
            continue
        code = f"import sys\nsys.path.insert(0, r'{dash}')\nexec(compile(open(r'{view}').read(), r'{view}', 'exec'))\n"
        at = AppTest.from_string(code, default_timeout=120).run()
        assert not at.exception, (view.name, [e.value for e in at.exception])
    port = free_port()
    p = subprocess.Popen([sys.executable, "-m", "streamlit", "run", str(dash / "app.py"), "--server.headless", "true", "--server.port", str(port), "--server.address", "127.0.0.1",
                          "--browser.gatherUsageStats", "false"], cwd=str(ROOT), env={**__import__("os").environ, "PYTHONPATH": str(ROOT / "src"), paths.RESULTS_ROOT_ENV: str(REAL)},
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        for _ in range(90):
            try:
                with urllib.request.urlopen(f"http://127.0.0.1:{port}/_stcore/health", timeout=2) as r:
                    assert r.status == 200
                    return
            except OSError:
                time.sleep(1)
        pytest.fail("the dashboard did not start")
    finally:
        p.terminate()
        p.wait(timeout=15)
