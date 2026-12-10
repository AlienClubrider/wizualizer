"""The functions page stays quick on a big project: 2,000 functions, 10,000 tests, 6,000 recorded.

Loose bounds (several times what it takes) so a slow machine does not fail them; what they
catch is going back to reading every recording once per test, which takes minutes."""

import json
import time

import pytest

import big_project
from wizualizer import store as store_module
from wizualizer.web.server import App


@pytest.fixture(scope="module")
def big(tmp_path_factory):
    ws = big_project.build(tmp_path_factory.mktemp("big") / "proj", calls=10)
    return App(ws, {"name": "big", "kind": "pytest", "problems": []})


def test_the_list_of_a_big_project_is_built_quickly(big):
    big.state()  # first: finds the tests and reads the recordings
    started = time.perf_counter()
    state = big.state()
    took = time.perf_counter() - started
    runs = [r for f in state["functions"] for r in f["runs"]]
    assert len(state["functions"]) == 2000 and len(runs) == 10_000
    assert sum(1 for r in runs if r["cached"]) == 6000
    assert took < 2.0, f"/api/state took {took:.2f}s"


def test_the_recordings_index_is_read_once_until_it_changes(big, monkeypatch):
    big.state()
    reads = []
    real = store_module._load
    monkeypatch.setattr(store_module, "_load", lambda path: reads.append(path.name) or real(path))
    big.state()
    big.state()
    assert "index.json" not in reads
    path = big.ws.store.dir / "flows" / "index.json"
    before = path.read_bytes()
    try:
        path.write_text(json.dumps({}))  # changed on disk: read again
        assert big.ws.store.index() == {} and reads.count("index.json") == 1
    finally:
        path.write_bytes(before)


def test_the_page_gets_how_a_run_ended_not_everything_it_called(big):
    run = next(r for f in big.state()["functions"] for r in f["runs"] if r["cached"])
    assert set(run["cached"]) == {"outcome", "steps", "truncated", "coverage"}
    assert len(json.dumps(big.state())) < 5_000_000
