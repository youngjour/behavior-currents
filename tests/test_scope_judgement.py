"""The k calibration (issue #6): the page is blind and the rule is the registered one."""

from __future__ import annotations

import json
import subprocess
import sys
from collections import Counter
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import scope_judgement as sj  # noqa: E402

BREADTH = {1: 35, 2: 35, 3: 34, 4: 32, 5: 30}


def papers() -> list[dict]:
    return [{"id": f"W{k}{week:02d}{i}", "k": k, "week": week, "traditions": {"T": k}}
            for k in (1, 2, 3, 4, 5, 9) for week in range(26) for i in range(6)]


def test_the_draw_fills_every_band_evenly_over_the_weeks_and_repeats():
    chosen = sj.draw(papers())
    assert Counter(p["band"] for p in chosen) == sj.QUOTA
    for band, n in sj.QUOTA.items():
        weeks = Counter(p["week"] for p in chosen if p["band"] == band)
        assert max(weeks.values()) <= -(-n // 26)
    assert chosen == sj.draw(list(reversed(papers())))
    assert len({p["row"] for p in chosen}) == 120


def test_the_order_does_not_give_the_band_away():
    bands = [p["band"] for p in sj.draw(papers())]
    assert bands != sorted(bands)
    # Long runs of one band would be a hint; a shuffle of these sizes has none.
    assert all(len(set(bands[i:i + 10])) > 1 for i in range(110))


def test_nothing_but_the_shown_fields_reaches_the_page():
    row = {f: f"<{f}>" for f in sj.SHOWN} | {
        "k": 777, "band": "SECRETBAND", "traditions": {"SECRETTRADITION": 3}, "week": "SECRETWEEK"}
    html = sj.page([row])
    assert "SECRET" not in html and "777" not in html
    assert "\\u003ctitle>" in html
    data = html.split('type="application/json">')[1].split("</script>")[0]
    assert set(json.loads(data)["rows"][0]) == set(sj.SHOWN)


def test_the_page_loads_nothing_from_a_network():
    html = sj.TEMPLATE.read_text(encoding="utf-8")
    assert "default-src 'none'" in html
    for loader in ("src=", "<link", "@import", "url(", "fetch(", "XMLHttpRequest"):
        assert loader not in html


def test_the_page_and_the_key_are_ignored_by_git():
    for name in ("judge.html", "key.json", "raw/x.json.gz"):
        target = (sj.OUT / name).relative_to(ROOT).as_posix()
        assert subprocess.run(["git", "check-ignore", "-q", target], cwd=ROOT).returncode == 0


def test_wilson_matches_a_published_value():
    low, high = sj.wilson(8, 10)
    assert (round(low, 3), round(high, 3)) == (0.490, 0.943)


def test_two_lines_on_different_k_stop():
    r = sj.decide({1: (0, 15), 2: (22, 30), 3: (27, 30), 4: (28, 30), 5: (15, 15)}, BREADTH)
    assert (r["first"], r["second"], r["adopted"]) == (3, 2, None)
    assert "operator decides" in r["outcome"]


def test_one_k_for_both_lines_is_adopted_only_when_separated():
    apart = {1: (0, 1000), 2: (100, 1000), 3: (850, 1000), 4: (950, 1000), 5: (999, 1000)}
    r = sj.decide(apart, BREADTH)
    assert (r["first"], r["second"], r["adopted"]) == (3, 3, 3)
    assert "nothing to choose" in r["outcome"]

    r = sj.decide({1: (2, 15), 2: (18, 30), 3: (25, 30), 4: (27, 30), 5: (15, 15)}, BREADTH)
    assert (r["first"], r["second"], r["adopted"]) == (3, 3, None)
    assert "could not separate" in r["outcome"]


def test_below_the_preferred_line_is_said_so_and_too_few_traditions_stop():
    counts = {1: (0, 1000), 2: (100, 1000), 3: (300, 1000), 4: (500, 1000), 5: (750, 1000)}
    r = sj.decide(counts, BREADTH)
    assert (r["first"], r["second"], r["adopted"]) == (None, 5, 5)
    assert "below the preferred standard" in r["outcome"]
    assert sj.decide(counts, BREADTH | {5: 29})["adopted"] is None


def test_no_band_reaching_a_line_adopts_nothing():
    r = sj.decide({b: (1, 10) for b in sj.QUOTA}, BREADTH)
    assert (r["first"], r["second"], r["adopted"]) == (None, None, None)


def test_the_key_stays_closed_until_every_row_is_judged():
    key = {"sample": "s", "rows": [{"row": "a"}, {"row": "b"}]}
    yes = {"verdict": "in", "reason": None}
    with pytest.raises(SystemExit, match="1 of 2"):
        sj.check({"sample": "s", "rows": {"a": yes}}, key)
    with pytest.raises(SystemExit, match="another sample"):
        sj.check({"sample": "t", "rows": {"a": yes, "b": yes}}, key)
    with pytest.raises(SystemExit, match="no valid verdict"):
        sj.check({"sample": "s", "rows": {"a": yes, "b": {"verdict": "out", "reason": None}}}, key)
    sj.check({"sample": "s", "rows": {"a": yes, "b": yes}}, key)


def test_a_partial_translation_is_refused(tmp_path, monkeypatch):
    monkeypatch.setattr(sj, "OUT", tmp_path)
    assert sj.translations(["a", "b"]) == {}
    (tmp_path / "translate").mkdir()
    one = {"a": {"title_ko": "t", "abstract_ko": ""}}
    (tmp_path / "translate" / "out-1.json").write_text(json.dumps(one), encoding="utf-8")
    assert sj.translations(["a"]) == one
    with pytest.raises(SystemExit, match="1 rows have no translation"):
        sj.translations(["a", "b"])
