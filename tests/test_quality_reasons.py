"""The operator's reasons (issue #30): what the page holds, what stays sealed, what is counted."""

from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import quality_reasons as qr  # noqa: E402

LABELS = {"must": "a", "may": "b", "no": "c"}


def weeks(per_week: int = 30, thin: int = 13) -> dict[str, int]:
    return {f"W{w:02}{n:03}": w for w in range(26) for n in range(1 if w == thin else per_week)}


def card(row: str, **more) -> dict:
    return {"row": row, "title": f"Title {row}", "abstract": "Text </script> of " + row, "venue": "Cities",
            "authors": ["A", "B", "C"], "more_authors": True, "year": "2026", "type": "article",
            "doi": "https://doi.org/10.1/x", **more}


def korean(*rows: str) -> dict:
    return {"labels": LABELS, **{r: {"title_ko": "t", "abstract_ko": "x"} for r in rows}}


def data_of(html: str) -> dict:
    return json.loads(html.split('type="application/json">')[1].split("</script>")[0])


def test_the_draw_is_40_and_40_even_over_the_weeks_that_can_give():
    rows = qr.draw(weeks())
    assert rows == qr.draw(weeks()) != qr.draw(weeks(), seed=1)
    assert Counter(r["part"] for r in rows) == {"judged": 40, "sealed": 40}
    assert len({r["id"] for r in rows}) == len({r["row"] for r in rows}) == 80
    for part, least, most in (("judged", 1, 2), ("sealed", 1, 3)):
        count = Counter(r["week"] for r in rows if r["part"] == part)
        assert len(count) == 25 and 13 not in count
        assert least <= min(count.values()) and max(count.values()) <= most


def test_the_page_shows_the_venue_and_no_other_measure():
    extra = {"id": "W1", "week": 3, "k": 7, "traditions": ["SECRET"], "2yr_mean_citedness": 9.9,
             "kind": "SECRET", "publisher": "SECRET", "part": "judged"}
    html = qr.render([card("r1", **extra)], korean("r1"))
    data = data_of(html)
    assert set(data) == {"sample", "labels", "rows"}
    assert set(data["rows"][0]) == set(qr.SHOWN) and data["rows"][0]["authors"] == "A, B, C et al."
    assert "SECRET" not in html and "9.9" not in html and "W1" not in html


def test_the_page_loads_nothing():
    html = qr.render([card("r1")], korean("r1"))
    assert "default-src 'none'" in html
    assert not any(x in html for x in ("src=", "@import", "url(", "fetch(", "<link"))


def test_a_paper_without_a_translation_stops_the_page():
    with pytest.raises(SystemExit):
        qr.render([card("r1"), card("r2")], korean("r1"))


@pytest.mark.parametrize("bad", [{}, {"verdict": "must", "reason": "  "}, {"verdict": "maybe", "reason": "x"}])
def test_an_answer_without_a_reason_is_refused(bad):
    cards = [card("r1")]
    good = {"sample": qr.sample_id(cards), "rows": {"r1": {"verdict": "no", "reason": "too thin"}}}
    qr.check(good, cards)
    with pytest.raises(SystemExit):
        qr.check({**good, "rows": {"r1": bad} if bad else {}}, cards)


def test_a_journal_with_one_paper_tells_nothing():
    rows = [{"venue": v, "verdict": x} for v, x in (("A", "must"), ("A", "must"), ("A", "no"), ("B", "may"))]
    assert qr.guessed(rows, own=True) == 3  # B is right by construction
    # Each "must" has one of each beside it, worth a half; the "no" has two "must".
    assert qr.guessed(rows, own=False) == 1


def test_verdicts_that_follow_the_journal_beat_chance():
    rows = [{"venue": v, "verdict": x} for v, x in (("A", "must"), ("B", "no")) for _ in range(8)]
    chance, p = qr.by_chance(rows)
    assert chance < 14 and p < 0.01


def test_the_committed_seal_holds_a_hash_and_no_paper():
    seal = json.loads(qr.SEAL.read_text(encoding="utf-8"))
    assert seal["sealed"] == qr.EACH and seal["seed"] == qr.SEED and len(seal["sealed_ids_sha256"]) == 64
    assert "W" not in json.dumps(seal)
