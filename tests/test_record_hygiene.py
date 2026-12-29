"""Rules on records, and question C (issue #25). No abstract here is a real one."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

from pipeline import paper_kind, record_rules as rules  # noqa: E402
from pipeline.config import cfg  # noqa: E402
from pipeline.llm import LLMClient, LLMResponse  # noqa: E402

TEXT = " ".join(f"word{n}" for n in range(100))
OTHER = " ".join(f"else{n}" for n in range(100))


def rec(work: str, title: str = "A study of how people use one street", **more) -> rules.Record:
    return rules.Record(**{"id": work, "title": title, "authors": ("Ada Moss", "Bo Lind"), "abstract": TEXT} | more)


# ---- nothing but a title ---------------------------------------------------


@pytest.mark.parametrize("title, abstract, out", [
    ("Introduction", "", True),
    ("Water policy transfer", "", True),
    ("Neighborhood mismatch and visits", "", False),  # a paper, of four words
    ("Nature-Based Solutions", TEXT, False),  # short, but there is an abstract to judge
    ("単一ケースから意思決定集合への分析", "", False),  # no spaces, and not short
])
def test_a_record_goes_only_when_title_is_short_and_abstract_missing(title, abstract, out):
    assert rules.title_only(rec("1", title, abstract=abstract)) is out


# ---- titles ------------------------------------------------------------------


@pytest.mark.parametrize("dirty, clean", [
    ("Evaluación del campus de la ESPAM MFL. “El primer autor es de correspondencia”",
     "Evaluación del campus de la ESPAM MFL"),
    ("Driven to act? Beliefs and behaviours [Author Accepted Manuscript]", "Driven to act? Beliefs and behaviours"),
    ("Youth and Traditional Spatial Practices Author", "Youth and Traditional Spatial Practices"),
    ("Streets at night. Corresponding author: A. Moss, a.moss@example.org", "Streets at night"),
    ("Streets at night (a.moss@example.org)", "Streets at night"),
    ("Streets at night *", "Streets at night"),
])
def test_what_was_appended_is_cut(dirty, clean):
    assert rules.clean_title(dirty) == clean


@pytest.mark.parametrize("title", [
    "Weibo Sentiment in the Delta: Spatial Differentiation and Same-Grid Correspondence",
    "Central Fukuoka: Spatiotemporal correspondence across visitation patterns",
    "Sounds: Disparities in soundscapes and corresponding sense of place",
    "The City and the Death of the Author", "Green City Identity:", "“Now I’m here”",
    "MaaS bundle uptake among university students (a survey)", "*",
])
def test_a_title_that_only_uses_the_word_is_left_alone(title):
    assert rules.clean_title(title) == title


# ---- one paper twice ---------------------------------------------------------


def test_the_published_version_is_kept_whichever_comes_first():
    deposit = rec("1", published="2026-12-01", in_repository=True)
    journal = rec("2", published="2026-09-28")
    for some in ([deposit, journal], [journal, deposit]):
        assert [(k.id, d.id, why) for k, d, why in rules.duplicates(some)] == [("2", "1", "title")]


def test_a_new_title_on_the_same_abstract_is_one_paper():
    a, b = rec("1", "Common-Good Housing Pressure"), rec("2", "Measuring housing pressure in cities")
    assert rules.same_paper(a, b) == "abstract"


def test_two_papers_by_one_author_are_two_and_are_shown_when_alike():
    a = rec("1", "Ranking biophilic dimensions in four Ugandan schools")
    b = rec("2", "Rankings of biophilic dimensions in four Ugandan schools", abstract=OTHER)
    assert rules.duplicates([a, b]) == []
    assert rules.look_alikes([a, b]) == [(a, b)]


def test_one_title_by_strangers_and_two_introductions_are_not_one_paper():
    assert not rules.same_paper(rec("1"), rec("2", authors=("Cy Dahl",)))
    assert not rules.same_paper(rec("1", "Introduction", abstract=""), rec("2", "Introduction", abstract=""))


def test_three_versions_leave_one():
    some = [rec("1", in_repository=True), rec("2", in_repository=True, published="2026-09-01"), rec("3")]
    assert {(k.id, d.id) for k, d, _ in rules.duplicates(some)} == {("3", "1"), ("3", "2")}


# ---- question C --------------------------------------------------------------


@pytest.fixture(autouse=True)
def usage_elsewhere(tmp_path, monkeypatch):
    """The caps count in a file under `content/`, which a test must not write."""
    monkeypatch.setattr("pipeline.llm.UsageState.path", classmethod(lambda cls: tmp_path / "usage.json"))


def answer(**said) -> tuple[dict | None, list[str]]:
    seen = []

    def caller(system, user):
        seen.append(user)
        return LLMResponse(text=json.dumps(said))

    c = LLMClient(task="paper_kind", caller=caller, cache_enabled=False, max_calls_total=10 ** 9, max_spend_usd=1e9)
    return paper_kind.ask("Title", "Abstract", "W1", c)[0], seen


def test_c_sees_title_and_abstract_and_must_give_a_reason():
    got, seen = answer(kind="laboratory", reason="They sat in a chamber.")
    assert got == {"kind": "laboratory", "reason": "They sat in a chamber."}
    assert [json.loads(u) for u in seen] == [{"title": "Title", "abstract": "Abstract"}]
    assert answer(kind="laboratory", reason="")[0] is None
    assert answer(kind="fieldwork", reason="x")[0] is None


def test_c_has_its_own_version_and_the_scope_gate_keeps_its_own():
    assert cfg("llm.paper_kind.prompt_version") == "paper/kind@0.1.0"
    assert cfg("llm.scope_gate.prompt_version") == "scope/gate@1.0.0"


def test_the_prompt_is_filled_and_tells_field_from_laboratory():
    text = paper_kind.system_prompt()
    assert "{{" not in text and "field study" in text and "climate chamber" in text
