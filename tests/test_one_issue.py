"""One week as one issue (#13). No network, no model."""

from __future__ import annotations

import os
import sys
from datetime import date, timedelta
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import one_issue as one  # noqa: E402
from pipeline.models import (  # noqa: E402
    Bibliography, Headline, Issue, Item, LlmProvenance, ScanMeta, SummaryEn,
)
from pipeline.render.preview import render_issue  # noqa: E402

DAY = date(2026, 9, 27)


def _rows(volume: dict[int, int]) -> list[dict]:
    return [{"id": f"W{w}-{n}", "week": w, "research": True, "k": 3}
            for w, count in volume.items() for n in range(count)]


def test_the_week_is_settled_has_no_first_of_a_month_and_is_nearest_the_median():
    weeks = one.survey.weeks()
    with_first = next(w for w, (start, _) in enumerate(weeks)
                      if any((start + timedelta(days=d)).day == 1 for d in range(7)))
    rows = _rows({with_first: 535, 24: 535, 0: 530, 2: 541, 3: 400})
    assert one.pick_week(rows) == (0, 530)


def test_the_draw_repeats_and_does_not_depend_on_the_order():
    ids = [f"W{n}" for n in range(50)]
    got = one.draw(ids, 10, "issue")
    assert got == one.draw(ids[::-1], 10, "issue") and len(set(got)) == 10
    assert got != one.draw(ids, 10, "rejected")


def test_a_paper_deposited_twice_is_one_candidate():
    papers = [{"id": "W1", "title": "Walking: a study"}, {"id": "W2", "title": "Walking - A Study"},
              {"id": "W3", "title": "Other"}]
    assert [p["id"] for p in one.once_each(papers)] == ["W1", "W3"]


def test_papers_without_an_abstract_or_an_answer_are_neither_in_nor_out():
    yes, no = {"a": True, "b": True}, {"a": True, "b": False}
    papers = [{"id": "1", "abstract": "x", "answer": yes}, {"id": "2", "abstract": "x", "answer": no},
              {"id": "3", "abstract": "x", "answer": None}, {"id": "4", "abstract": ""}]
    got = {k: [p["id"] for p in v] for k, v in one.split({"papers": papers}).items()}
    assert got == {"in": ["1"], "out": ["2"], "unusable": ["3"], "unread": ["4"]}


def test_importing_the_script_redirects_nobody():
    assert "one_issue" not in os.environ.get("UC_CONTENT", "")


def _page(**fields) -> str:
    item = Item(work_key="doi:10.1/a", first_published=DAY,
                bibliography=Bibliography(title="A Paper", abstract="SECRET ABSTRACT"))
    item.summary.en = SummaryEn(what="What it did.", why="Why it matters.")
    if fields.pop("judged", False):
        item.provenance.scope_gate = LlmProvenance(model="m", prompt_version="scope/gate@1.0.0")
    issue = Issue(date=DAY, items=[item.work_key], headline=Headline(present=True, line="A line"),
                  scan_meta=ScanMeta(arxiv_categories=7, journals=96), **fields)
    return render_issue(issue, [item], [item], silent=[])


def test_a_trial_says_so_and_claims_no_journals():
    html = _page(trial="A trial issue.", editor_note="Why <these>.", judged=True)
    body = html.split("<body>")[1]
    assert "A trial issue." in body and "96 journals" not in body and "Not judged" in body
    assert "Why &lt;these&gt;." in body and "scope judged by a model" in body
    assert "SECRET ABSTRACT" not in html


def test_an_ordinary_issue_is_unchanged():
    body = _page().split("<body>")[1]
    assert "96 journals" in body and "Also published today" in body
    assert "uc-editor" not in body and "uc-card__judged" not in body


@pytest.mark.parametrize("model", [Issue, Item])
def test_the_new_fields_are_optional(model):
    assert not {"trial", "editor_note"} & set(model.model_json_schema().get("required", []))
