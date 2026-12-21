"""The audit of the corrected runs (D-56, D-57): allocation and dealing rules, on made-up data only."""
import importlib.util
import sys
from collections import Counter
from itertools import combinations
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def load(name: str):
    spec = importlib.util.spec_from_file_location(name, ROOT / "analysis" / "assessment_plan" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


def test_allocation_is_proportional_and_exact():
    s = load("audit_d57_sample")
    sizes = {"ha20": 22731, "ssadh": 8670, "tangier": 4800, "lad1": 10543, "axd": 14225, "danon": 17666}
    alloc = s.allocate(250, sizes)
    assert sum(alloc.values()) == 250
    total = sum(sizes.values())
    assert all(abs(alloc[d] - 250 * sizes[d] / total) < 1 for d in sizes)
    # the 'before' subset follows the registered allocation
    assert s.allocate(60, {"ha20": 72, "ssadh": 30, "tangier": 15, "lad1": 33, "axd": 44, "danon": 56}) == {
        "ha20": 17, "ssadh": 7, "tangier": 4, "lad1": 8, "axd": 11, "danon": 13}


def test_dealing_gives_three_readers_equal_loads_and_shared_claims():
    d = load("design")
    for raters in (7, 9, 10):
        deal = d.assign(310, raters, 3, "made-up-seed")
        assert len(deal) == 310 and all(len(set(g)) == 3 for g in deal)
        load_ = Counter(i for g in deal for i in g)
        assert max(load_.values()) - min(load_.values()) <= 1
        pairs = Counter(p for g in deal for p in combinations(sorted(g), 2))
        assert len(pairs) == raters * (raters - 1) // 2 and min(pairs.values()) >= 15


def test_sample_columns_carry_nothing_that_marks_the_kind_of_claim():
    s = load("audit_d57_sample")
    assert not any(w in c for c in s.COLS for w in ("kind", "verdict", "before", "corrected", "gatekeeper", "reason"))
