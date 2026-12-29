"""The journals the service reads (issue #18): nothing dropped in silence, impact never the order."""

from __future__ import annotations

import json
import math
import subprocess
import sys
from collections import Counter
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


def test_former_titles_are_joined_before_anything_is_counted():
    old, new = "S4210169418", "S4210191690"  # Environment and Planning B, from venue_aliases.yaml
    corpus, recent = jw.held({"corpus": {old: 5, new: 2}, "recent": [["W1", 0, old]]})
    assert corpus[new] == 7 and recent[new] == 1 and old not in corpus
    works = jw.corpus_journals()
    assert works[new]["works"] == 270 and old not in works
    assert works["S2764498735"]["works"] == 112  # Annals of the AAG
    assert not set(jw.FORMER) & set(jw.FORMER.values())


def test_what_is_decided_already_is_not_asked_again():
    def journal(name, **more):
        return {"type": "journal", "display_name": name, "last_publication_year": 2026} | more
    about = {"listed": journal("a"), "open": journal("Facilities"), "repo": journal("c", type="repository"),
             "ended": journal("d", last_publication_year=2015), "aging": journal("Ageing and Society"),
             "geriatrics": journal("BMC Geriatrics"), "mega": journal("Land"), "family": journal("Frontiers in Psychology"),
             "not": journal("Frontiers of Architectural Research"), "policy": journal("Land Use Policy")}
    assert jw.rest(about, {"listed"}) == ["open", "not", "policy"]


def test_the_interval_holds_the_truth_as_often_as_it_says():
    assert jw.interval(20, 7, 20) == (7, 7)
    low, high = jw.interval(20, 6, 200)
    assert 20 < low < 60 < high < 110
    for total in (0, 13, 60, 200):
        covered = 0.0
        for x in range(max(0, 20 - (200 - total)), min(20, total) + 1):
            chance = math.comb(total, x) * math.comb(200 - total, 20 - x) / math.comb(200, 20)
            covered += chance * (jw.interval(20, x, 200)[0] <= total <= jw.interval(20, x, 200)[1])
        assert covered >= 0.95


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
    assert jw.passing(papers, 40) == (
        "estimated 4 (95% interval 2 to 10), from 2 of 20 drawn; 18 have no abstract to read")
    assert jw.passing(papers[:2], 2) == "2 (all counted)"


def test_the_page_loads_nothing_and_its_output_is_ignored():
    html = jw.TEMPLATE.read_text(encoding="utf-8")
    assert "default-src 'none'" in html and "http://" not in html and "https://" not in html
    done = subprocess.run(["git", "check-ignore", "-q", "runs/journal_whitelist/judge.html"], cwd=ROOT)
    assert done.returncode == 0


def test_the_whitelist_is_the_operators_list_and_verdicts_and_nothing_else():
    labels = [json.loads(line) for line in jw.LABELS.read_text(encoding="utf-8").splitlines()]
    said = {x["openalex_source"]: x["verdict"] for x in labels}
    journals = jw.whitelist()
    ids = {j["id"] for j in journals}
    assert len(ids) == len(journals)
    assert {i for i, v in said.items() if v == "in"} <= ids
    assert not {i for i, v in said.items() if v == "out"} & ids
    # What was not put to the operator was on the list or decided by name.
    assert {j["from"] for j in journals if j["id"] not in said} == {"operator_list", "operator_decision"}
    assert not ids & set(jw.FORMER)


def test_not_measured_and_measured_without_a_label_are_two_values():
    """`none`: nobody looked. `checked_no_label`: somebody did, and got no label."""
    assert jw.index_source(source("A")) == "none"
    assert jw.index_source(source("A", listed_in=None)) == "none"
    assert jw.index_source(source("A", listed_in=[])) == "checked_no_label"


def test_other_lists_are_not_an_index_label():
    lists = ["cwts-core", "erih-plus", "anvur-class-a", "norway-1", "scielo"]
    assert jw.index_source(source("A", listed_in=lists)) == "checked_no_label"


@pytest.mark.parametrize("label", ["scopus", "SSCI", "wos-scie", "ahci"])
def test_a_label_that_does_turn_up_is_not_passed_over(label):
    with pytest.raises(SystemExit, match="index label to record"):
        jw.index_source(source("A", listed_in=["cwts-core", label]))


def test_every_entry_says_where_its_index_label_stands():
    journals = jw.whitelist()
    # `jcr_notion` is the operator's own label, kept as written; the rest was checked.
    assert Counter(j["index_source"] for j in journals) == {"jcr_notion": 84, "checked_no_label": 140}
    for j in journals:
        assert j["wos_index"] is None
        assert (j["index_source"] == "jcr_notion") == (j["from"] == "operator_list")
        # Only the operator's list brings a label. The other two values never do.
        assert (j["index"] is None) == (j["index_source"] in {"none", "checked_no_label"})
