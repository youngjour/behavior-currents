"""The journals the service reads (issue #18): nothing dropped in silence, impact never the order."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import journal_whitelist as jw  # noqa: E402

LISTED = jw.titles(jw.rows(jw.LIST.read_text(encoding="utf-8")))


def source(name: str, publisher: str = "Sage", **more) -> dict:
    return {"id": "https://openalex.org/S1", "display_name": name, "alternate_titles": [],
            "abbreviated_title": None, "host_organization_name": publisher, **more}


def test_every_row_is_read_and_the_six_parts_are_six_journals():
    assert len(jw.rows(jw.LIST.read_text(encoding="utf-8"))) == 83
    assert len(LISTED) == 88
    assert sum(w["row"] == jw.PARTS for w in LISTED) == 6


def test_rows_settled_or_matched_by_hand_are_rows_of_the_list():
    names = {w["title"] for w in LISTED}
    assert set(jw.SETTLE) <= names and set(jw.BY_HAND) <= names


@pytest.mark.parametrize("title, record, on", [
    ("City & Community", source("City and Community"), "display_name"),
    ("The Social Science Journal", source("Social Science Journal"), "display_name"),
    ("Journal of Urban Health (Bulletin of the New York Academy of Medicine)",
     source("Journal of Urban Health"), "display_name"),
    ("Health & Place", source("Else", alternate_titles=["Health and place"]), "alternate_titles"),
    ("Health & Place", source("Else", abbreviated_title="Health Place"), None),
    ("Cities", source("Cities & Health"), None),
])
def test_a_match_is_exact_apart_from_spelling(title, record, on):
    assert jw.matched_on(title, record) == on


def test_of_several_hits_the_publisher_decides_and_no_publisher_stops():
    hits = [source("Urban studies", "Transcript") | {"on": "display_name", "id": "x/S2"},
            source("Urban Studies", "SAGE Publishing") | {"on": "display_name", "id": "x/S3"}]
    entry = {"title": "Urban Studies", "publisher": "Sage", "hits": hits}
    assert jw.choose(entry) == "S3"
    with pytest.raises(SystemExit):
        jw.choose(entry | {"publisher": "Wiley"})


def test_only_journals_off_the_list_are_candidates_and_former_titles_are_joined():
    old, new = next(iter(jw.FORMER.items()))
    data = {"corpus": {old: 5, new: 2, "S7": 3, "S8": 9}, "recent": [["W1", 0, old], ["W2", 1, "S9"]]}
    corpus, recent = jw.held(data)
    assert corpus[new] == 7 and recent[new] == 1 and old not in corpus
    about = {new: {"type": "journal", "display_name": "a"}, "S7": {"type": "journal", "display_name": "b"},
             "S8": {"type": "repository", "display_name": "c"}, "S9": {"type": "journal", "display_name": "d"}}
    assert sorted(jw.rest(data, about, {new})) == ["S7", "S9"]


def test_impact_does_not_order_the_page():
    def entry(name, corpus, cited, settle=False):
        return {"name": name, "corpus": corpus, "estimate": 0, "settle": settle, "cited": cited}
    entries = [entry("low", 9, 1.0), entry("high", 2, 90.0), entry("own", 0, 0.0, True)]
    assert [e["name"] for e in jw.order(entries)] == ["own", "low", "high"]


def test_the_estimate_scales_the_share_let_in():
    papers = [{"in": True}] * 5 + [{"in": False}] * 15
    assert jw.estimate(papers, 100) == 25
    assert jw.estimate([], 0) == 0


def test_papers_without_an_abstract_are_named_beside_the_count():
    papers = [{"in": True, "abstract": True}] * 2 + [{"in": False, "abstract": False}] * 18
    assert jw.passing(papers, 40) == "2 of 20 looked at, so about 4 of 40; 18 have no abstract to read"
    assert jw.passing(papers[:2], 2) == "2 of 2"


def test_the_page_loads_nothing_and_its_output_is_ignored():
    html = jw.TEMPLATE.read_text(encoding="utf-8")
    assert "default-src 'none'" in html and "http://" not in html and "https://" not in html
    done = subprocess.run(["git", "check-ignore", "-q", "runs/journal_whitelist/judge.html"], cwd=ROOT)
    assert done.returncode == 0
