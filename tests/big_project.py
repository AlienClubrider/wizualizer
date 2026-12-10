"""A big project for timing the functions page: thousands of functions and tests, most of them
recorded, a few changed lines and a change scan. Built on disk with a fake language, so nothing
runs a build. Used by test_list_speed.py."""

from __future__ import annotations

import subprocess
from pathlib import Path

from wizualizer.discovery import Flow
from wizualizer.functions import EntryPoint
from wizualizer.python.source import PythonSource
from wizualizer.workspace import Workspace

PER_FILE = 5  # functions per source file


class BigLanguage:
    """`tests` tests spread evenly over `functions` functions."""

    name = "python"

    def __init__(self, root: Path, functions: int, tests: int):
        self.root, self.n_fns, self.n_tests = root, functions, tests

    def fn_of(self, t: int) -> int:
        return t % self.n_fns

    def discover(self) -> list[Flow]:
        out = []
        for t in range(self.n_tests):
            f = self.fn_of(t)
            mod = f // PER_FILE
            out.append(Flow(f"tests/test_mod_{mod}.py::test_fn_{f}_case_{t}", "python",
                            f"tests/test_mod_{mod}.py", "", f"test_fn_{f}_case_{t}"))
        return out

    def entry_points(self, flows: list[Flow]) -> dict:
        out = {}
        for fl in flows:
            f, t = (int(x) for x in fl.name.removeprefix("test_fn_").split("_case_"))
            out[fl.id] = EntryPoint(f"shop/mod_{f // PER_FILE}.py", f"fn_{f}", f"fn_{f}(amount, customer)",
                                    (f % PER_FILE) * 3 + 1,
                                    (("amount", str(t)), ("customer", f"Customer(name='c{t % 7}', tier={t % 3})")))
        return out

    def interpreter(self):
        return None

    def source(self):
        return PythonSource()


def build(root: Path, functions: int = 2000, tests: int = 10_000, recorded: int = 6000,
          calls: int = 40, changed: int = 300) -> Workspace:
    """Write the project, record `recorded` tests in .wiz/ (each with `calls` functions called) and
    scan `changed` tests as running changed lines. Returns its workspace."""
    (root / "shop").mkdir(parents=True)
    (root / "tests").mkdir()
    for m in range(functions // PER_FILE):
        (root / "shop" / f"mod_{m}.py").write_text("".join(
            f"def fn_{m * PER_FILE + i}(amount, customer):\n    total = amount * 2\n    return total\n"
            for i in range(PER_FILE)))
        (root / "tests" / f"test_mod_{m}.py").write_text(f"from shop.mod_{m} import *\n")
    git = ["git", "-c", "user.name=t", "-c", "user.email=t@localhost", "-c", "commit.gpgsign=false", "-C", str(root)]
    for args in (["init", "-q", "-b", "main"], ["add", "-A"], ["commit", "-qm", "start"]):
        subprocess.run([*git, *args], check=True, capture_output=True)
    for m in range(3):  # uncommitted changes, so "Only changed functions" has something to show
        path = root / "shop" / f"mod_{m}.py"
        path.write_text(path.read_text().replace("amount * 2", "amount * 3"))

    lang = BigLanguage(root, functions, tests)
    ws = Workspace(root, {"python": lang})
    source_hash, diff = ws.store.source_hash(), ws.diff()
    flows = ws.flows(source_hash)
    index = {}
    for t, flow in enumerate(flows[:recorded]):
        f = lang.fn_of(t)
        entry = {"key": f"shop/mod_{f // PER_FILE}.py::fn_{f}", "file": f"shop/mod_{f // PER_FILE}.py",
                 "qualname": f"fn_{f}", "signature": f"fn_{f}(amount, customer)", "line": (f % PER_FILE) * 3 + 1,
                 "inputs": [["amount", str(t)], ["customer", f"Customer(name='c{t % 7}', tier={t % 3})"]],
                 "via": "", "result": str(t * 2)}
        summary = {"entry": entry, "calls": {entry["key"]: entry} | {
            f"shop/lib_{c}.py::helper_{c}": {"key": f"shop/lib_{c}.py::helper_{c}", "file": f"shop/lib_{c}.py",
                                             "qualname": f"helper_{c}", "signature": f"helper_{c}(x, y)", "line": c,
                                             "inputs": [["x", str(c)], ["y", "Order(id=1, lines=[...])"]],
                                             "via": "", "result": "None"} for c in range(calls - 1)}}
        index[flow.id] = {"key": ws.trace_key(flow, source_hash, diff), "outcome": "failed" if t % 9 == 0 else "passed",
                          "steps": 400 + t % 50, "truncated": False,
                          "coverage": {"lines": 40, "covered": 31, "changed": 0}, "functions": summary}
    from wizualizer.store import _write
    _write(ws.store.dir / "flows" / "index.json", index)
    if diff.available:
        hits = {flows[i].id: {"lines": 2, "test_lines": 0, "files": ["shop/mod_0.py"]}
                for i in range(0, tests, max(1, tests // changed))}
        ws.store.save_scan(ws.scan_key(source_hash, diff), {"tests": hits, "diff": diff.to_json()})
    return ws
