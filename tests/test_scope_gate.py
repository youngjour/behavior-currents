"""The paper gate (issue #9): two questions, a fitted half and a sealed one."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import scope_gate as sg  # noqa: E402
from pipeline import scope_gate as gate  # noqa: E402
from pipeline.config import cfg  # noqa: E402
from pipeline.llm import LLMClient, LLMResponse  # noqa: E402

GOOD = {"a_reason": "It studies streets.", "a": "yes", "b_reason": "It only proposes a model.", "b": "no"}


def paper(row: str, part: str) -> dict:
    return {"row": row, "part": part, "id": f"W{row}", "week": 3, "title": f"Title {row}",
            "title_ko": "", "abstract": "Text </script> of " + row, "abstract_ko": "", "k": 7,
            "venue": "SECRET", "traditions": ["SECRET"]}


@pytest.fixture
def folder(tmp_path, monkeypatch):
    monkeypatch.setattr(sg, "OUT", tmp_path)
    monkeypatch.setattr(sg, "FREEZE", tmp_path / "freeze.json")
    monkeypatch.setattr(sg, "LABELS", tmp_path / "labels.jsonl")
    papers = [paper("1", "tuning"), paper("2", "sealed")]
    (tmp_path / "papers.json").write_text(json.dumps(papers), encoding="utf-8")
    (tmp_path / "key.json").write_text(json.dumps({"rows": papers}), encoding="utf-8")
    # #9 is a closed measurement; its steps are tested as of its last prompt version.
    monkeypatch.setattr(LLMClient, "prompt_version", sg.VERSIONS[-1])
    asked = []

    def caller(system, user):
        asked.append(user)
        return LLMResponse(text=json.dumps(GOOD), input_tokens=10, output_tokens=5)

    monkeypatch.setattr(sg, "LLMClient", lambda task: LLMClient(
        task=task, caller=caller, cache_enabled=False, max_calls_total=10 ** 9, max_spend_usd=1e9))
    monkeypatch.setattr("pipeline.llm.UsageState", sg.llm.UsageState)  # restored after the test
    return tmp_path, asked


def test_the_model_sees_the_title_and_abstract_only(folder):
    _, asked = folder
    sg.run("tuning")
    assert [json.loads(u) for u in asked] == [{"title": "Title 1", "abstract": "Text </script> of 1"}]


def test_spend_is_counted_beside_the_run_and_not_under_content(folder):
    path, _ = folder
    service = sg.llm.UsageState.path()
    before = service.read_bytes() if service.exists() else None
    sg.run("tuning")
    assert json.loads((path / "llm_usage.json").read_text())["calls"] == 1
    assert (service.read_bytes() if service.exists() else None) == before


def test_calls_side_by_side_lose_no_spend(folder):
    path, _ = folder
    many = [paper(str(i), "tuning") for i in range(40)]
    (path / "papers.json").write_text(json.dumps(many), encoding="utf-8")
    sg.run("tuning")
    spent = json.loads((path / "llm_usage.json").read_text())
    assert spent["calls"] == spent["by_task"]["scope_gate"]["calls"] == 40
    assert spent["input_tokens"] == 400 and spent["output_tokens"] == 200


def test_the_criteria_are_the_same_on_the_page_and_in_the_prompt():
    html = sg.page([paper("1", "tuning")], {})
    data = json.loads(html.split('type="application/json">')[1].split("</script>")[0])
    prompt = gate.system_prompt()
    assert [c["text"] for c in data["criteria"]] == list(gate.CRITERIA.values())
    assert all(c in prompt for c in gate.CRITERIA.values()) and "{{" not in prompt


def test_the_settled_prompt_asks_about_behavior_before_outcomes():
    """#11, B-2. The other order drops environment-behavior-health studies whole."""
    prompt = gate.system_prompt()
    assert all(c in prompt for c in gate.READINGS.values())
    assert prompt.index("something people did, or on an opinion") < prompt.index("no such finding, only")
    assert "stays yes when the paper also reports a disease" in " ".join(prompt.split())


def test_the_settled_prompt_is_not_one_that_was_measured():
    assert cfg("llm.scope_gate.prompt_version") not in sg.VERSIONS
    doc = (sg.ROOT / "docs" / "scope-gate.md").read_text(encoding="utf-8")
    assert "Adopted on the operator's authority · κ not measured" in doc
    assert "0.215" in doc and "-0.100 to 0.514" in doc


def test_two_preferences_are_kept_out_of_the_gate():
    text = gate.system_prompt().lower()
    assert not any(w in text for w in ("qualitative", "education", "cognitive"))


def test_the_page_carries_no_k_tradition_or_venue_and_loads_nothing():
    html = sg.page([paper("1", "tuning"), paper("2", "sealed")], {})
    data = json.loads(html.split('type="application/json">')[1].split("</script>")[0])
    assert all(set(r) == set(sg.SHOWN) for r in data["rows"])
    assert "SECRET" not in html and "W1" not in html
    assert "default-src 'none'" in html and "http://" not in html and "https://" not in html


@pytest.mark.parametrize("change", [{"a": "maybe"}, {"b": None}, {"a_reason": " "}])
def test_an_answer_without_yes_or_no_or_a_reason_is_unusable(change):
    assert gate.normalize(GOOD)["a"] is True and gate.normalize(GOOD)["b"] is False
    assert gate.normalize(GOOD | change) is None


def test_the_sealed_half_is_refused_until_the_freeze_and_runs_once(folder):
    path, asked = folder
    with pytest.raises(SystemExit, match="sealed until"):
        sg.run("sealed")
    with pytest.raises(SystemExit, match="sealed until"):
        sg.score("sealed", path / "none.json")
    with pytest.raises(SystemExit, match="has not been run"):
        sg.freeze()
    sg.run("tuning")
    sg.freeze()
    assert json.loads(sg.FREEZE.read_text())["sealed_ids_sha256"] == sg.ids_hash(["W2"])
    sg.run("sealed")
    assert len(asked) == 2
    with pytest.raises(SystemExit, match="run once"):
        sg.run("sealed")
    with pytest.raises(SystemExit, match="tuning half is closed"):
        sg.run("tuning")


def test_an_edited_prompt_cannot_open_the_sealed_half(folder, monkeypatch):
    sg.run("tuning")
    sg.freeze()
    monkeypatch.setattr(gate, "system_prompt", lambda: "another prompt")
    with pytest.raises(SystemExit, match="not the frozen"):
        sg.run("sealed")


def test_a_third_edit_is_refused(folder, monkeypatch):
    assert len(sg.VERSIONS) == 3
    monkeypatch.setattr(LLMClient, "prompt_version", "scope/gate@0.4.0")
    with pytest.raises(SystemExit, match="two edits is the limit"):
        sg.run("tuning")


def test_the_draw_repeats_skips_seen_papers_and_fills_both_halves():
    rows = [{"id": f"W{w}-{n}", "week": w, "research": n != 0, "k": 2 if n == 1 else 3}
            for w in range(sg.survey.WEEKS) for n in range(12)]
    got = sg.queues(rows, {"W0-5"})
    assert got == sg.queues(list(reversed(rows)), {"W0-5"})
    assert len(got[0]) == 9 and len(got[1]) == 10
    assert not any(i.endswith(("-0", "-1")) for q in got for i in q)
    quota = sg.quotas()
    assert [sum(x) for x in zip(*quota)] == [40, 40]
    assert {sum(x) for x in quota} == {3, 4} and min(map(min, quota)) >= 1
    assert sg.take(["a", "b", "c", "d"], 2, lambda i: i != "b") == (["a", "c"], ["b"])


def test_kappa():
    t, f = True, False
    assert sg.kappa([(t, t)] * 20 + [(t, f)] * 5 + [(f, t)] * 10 + [(f, f)] * 15) == pytest.approx(0.4)
    assert sg.kappa([(t, t), (f, f)]) == 1
    assert sg.kappa([(t, t), (t, t)]) is None


def test_the_overall_verdict_is_derived_and_the_operators_view_is_apart():
    rows = [{"a": True, "b": True, "run": False, "model": {"a": True, "b": False}}]
    got = dict(sg.comparisons(rows))
    assert got["A and B"] == [(True, False)] and got["question A"] == [(True, True)]
    assert got["would run it (operator) against A and B (model)"] == [(False, False)]


def test_an_unfinished_export_or_the_other_half_is_refused():
    row = {"a": True, "b": False, "run": True}
    good = {"sample": "s", "part": "tuning", "rows": {"1": row}}
    sg.check(good, ["1"], "s", "tuning")
    for bad in (good | {"part": "sealed"}, good | {"sample": "x"}, good | {"rows": {}},
                good | {"rows": {"1": row | {"run": None}}}):
        with pytest.raises(SystemExit):
            sg.check(bad, ["1"], "s", "tuning")
