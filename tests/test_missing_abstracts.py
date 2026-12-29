"""Abstracts from other sources (issue #24): all of them asked, none cut, none committed."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import httpx
import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import missing_abstracts as ma  # noqa: E402
from pipeline.config import cfg  # noqa: E402

LONG = "x" * 200


def paper(**text) -> dict:
    return {"text": {"s2": "", "epmc": "", "crossref": ""} | text}


def test_each_paper_is_in_one_exact_overlap():
    rows = [paper(s2=LONG), paper(s2=LONG, epmc=LONG), paper(epmc="too short"), paper(s2=None)]
    assert ma.overlap(rows) == {("s2",): 1, ("s2", "epmc"): 1, (): 2}


def test_every_doi_is_asked_for_once():
    dois = [f"10.1/{n}" for n in range(1129)]
    split = ma.batches(dois + dois[:3], 500)
    assert [len(b) for b in split] == [500, 500, 129]
    assert sorted(d for b in split for d in b) == sorted(dois)


def test_a_rate_limit_stops_the_source_and_keeps_nothing(monkeypatch, tmp_path):
    monkeypatch.setattr(ma.papers6, "OUT", tmp_path)
    monkeypatch.setattr(ma.time, "sleep", lambda s: None)
    asked = []

    def refuse(url, **kw):
        asked.append(len(kw["json"]["ids"]))
        return httpx.Response(429, request=httpx.Request("POST", url))

    monkeypatch.setattr(ma.httpx, "post", refuse)
    with pytest.raises(ma.Slowed):
        ma.from_s2([f"10.1/{n}" for n in range(7)])
    assert set(asked) == {7}  # never a smaller batch
    assert not list(tmp_path.rglob("*.gz"))


def test_a_paper_semantic_scholar_does_not_know_is_not_shifted_onto_the_next(monkeypatch, tmp_path):
    monkeypatch.setattr(ma.papers6, "OUT", tmp_path)
    monkeypatch.setattr(ma, "post", lambda *a, **kw: [{"abstract": "first"}, None, {"abstract": "third"}])
    found = ma.from_s2(["10.1/c", "10.1/a", "10.1/b"])
    assert found == {"10.1/a": {"abstract": "first"}, "10.1/c": {"abstract": "third"}}


def test_only_europe_pmcs_text_goes_to_the_model(monkeypatch, tmp_path):
    monkeypatch.setattr(ma, "OUT", tmp_path)
    monkeypatch.setattr(ma.measured, "OUT", tmp_path)
    monkeypatch.setattr(ma.llm, "UsageState", ma.llm.UsageState)
    rows = [{"id": "W1", "title": "One", **paper(s2="S2 " + LONG)},
            {"id": "W2", "title": "Two", **paper(s2="S2 " + LONG, epmc="EPMC " + LONG)}]
    (tmp_path / "recovered.json").write_text(json.dumps(rows), encoding="utf-8")
    sent = []
    monkeypatch.setattr(ma.gate, "ask", lambda title, text, key, client: (sent.append((key, text[:4])), (None, None))[1])
    ma.run_gate()
    assert sent == [("W2", "EPMC")]


def test_the_gate_is_the_frozen_one():
    assert cfg("llm.scope_gate.prompt_version") == ma.VERSION


def test_what_holds_abstracts_is_ignored_by_git():
    for name in ("recovered.json", "raw/x.json.gz"):
        done = subprocess.run(["git", "check-ignore", "-q", f"runs/missing_abstracts/{name}"], cwd=ROOT)
        assert done.returncode == 0
