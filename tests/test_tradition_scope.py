"""The tradition scope (issue #7): a blind page and a preference order fixed beforehand."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import tradition_scope as ts  # noqa: E402

NAMES = [name for _, name, _ in ts.rules()]


def admitted(traditions: str, inside: str) -> list[str]:
    row = {"traditions": dict.fromkeys(traditions, 1)}
    return [name for _, name, test in ts.rules() if ts.admits(test, row, set(inside))]


def test_the_rules_nest_from_any_in_to_all_in():
    assert admitted("abc", "") == []
    assert admitted("abc", "abc") == NAMES
    assert admitted("abc", "a") == ["any-in", "ratio >= 1/4", "ratio >= 1/3"]
    assert admitted("abcd", "abc") == [n for n in NAMES if n != "all-in"]


def scores(any_in: int, all_in: int, **ratios: int) -> dict[str, int]:
    out = dict.fromkeys(NAMES, 0) | {"any-in": any_in, "all-in": all_in}
    return out | {f"ratio >= {k[1]}/{k[2]}": v for k, v in ratios.items()}


def test_a_more_complex_rule_needs_ten_points():
    assert ts.choose(scores(60, 71, r12=71), 120) == "any-in"
    assert ts.choose(scores(60, 60, r12=72), 120) == "ratio >= 1/2"
    assert ts.choose(scores(60, 83, r12=72), 120) == "ratio >= 1/2"
    assert ts.choose(scores(60, 84, r12=72), 120) == "all-in"
    assert ts.choose(scores(60, 72, r12=71), 120) == "all-in"
    assert ts.choose(scores(60, 60, r13=80, r12=80), 120) == "ratio >= 1/3"


def test_agreement_says_which_way_a_rule_errs():
    judged = [{"traditions": {"a": 1}, "verdict": "in"}, {"traditions": {"b": 1}, "verdict": "in"},
              {"traditions": {"a": 1, "b": 1}, "verdict": "out"}]
    got = ts.agreement(judged, {"a"})
    assert got["any-in"] == {"right": 1, "admitted": 2, "wrongly_out": 1, "wrongly_in": 1}
    assert got["all-in"] == {"right": 2, "admitted": 1, "wrongly_out": 1, "wrongly_in": 0}


def test_a_mismatch_needs_a_majority_the_other_way():
    judged = [{"traditions": {"a": 1, "b": 1}, "verdict": v} for v in ("in", "out", "out")]
    got = {m["id"]: m["against"] for m in ts.mismatches(judged, {"a": "in", "b": "out", "c": "in"})}
    assert got == {"a": True, "b": False, "c": False}


def test_titles_are_drawn_at_random_repeatably_and_without_the_judged_papers():
    rows = [{"id": f"W{i:03}", "research": True, "traditions": {"a": 3, "b": 2}} for i in range(50)]
    skip = {f"W{i:03}" for i in range(20)}
    got = ts.draw(rows, ["a", "b"], skip)
    assert got == ts.draw(rows[::-1], ["a", "b"], skip)
    assert len(set(got["a"])) == ts.TITLES and not skip & set(got["a"])
    assert got["b"] == []  # two works of the tradition are not three


def test_in_part_without_a_sentence_is_refused():
    def export(**row):
        return {"sample": "s", "rows": {"a": row}}
    ts.check(export(verdict="part", condition="Only field studies."), ["a"], "s")
    with pytest.raises(SystemExit, match="on hold"):
        ts.check(export(verdict="part", condition="  "), ["a"], "s")
    with pytest.raises(SystemExit, match="1 of 2"):
        ts.check(export(verdict="in"), ["a", "b"], "s")
    with pytest.raises(SystemExit, match="another page"):
        ts.check(export(verdict="in"), ["a"], "t")


def test_the_page_is_blind_offline_and_ignored_by_git():
    entry = {f: "" for f in ts.SHOWN} | {"titles": [{"id": "W1", "text": "</script>"}]}
    html = ts.page([entry | {"yes": "SECRET", "no": "SECRET"}])
    assert "SECRET" not in html
    data = html.split('type="application/json">')[1].split("</script>")[0]
    assert set(json.loads(data)["rows"][0]) == set(ts.SHOWN)
    assert "default-src 'none'" in html
    for loader in ("src=", "<link", "@import", "url(", "fetch(", "XMLHttpRequest"):
        assert loader not in html
    for name in ("judge.html", "korean.json", "raw/x.json"):
        target = (ts.OUT / name).relative_to(ROOT).as_posix()
        assert subprocess.run(["git", "check-ignore", "-q", target], cwd=ROOT).returncode == 0


def test_auc_counts_a_tie_as_half():
    assert ts.auc([2, 3], [1, 2]) == 0.875


def test_reach_goes_by_the_strongest_verdict_a_paper_carries():
    verdict = {"a": "in", "b": "part", "c": "out"}
    rows = [{"traditions": dict.fromkeys(carried, 1)} for carried in ("abc", "bc", "b", "c")]
    assert ts.reach(rows, verdict) == {"papers": 4, "in": 1, "part": 2, "out": 1}
