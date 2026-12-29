"""What the rules of issue #25 take out, rule by rule.

    uv run python scripts/record_hygiene.py fetch   # the 14,921 records, from OpenAlex
    uv run python scripts/record_hygiene.py rules   # the three rules without a model
    uv run python scripts/record_hygiene.py pilot   # question C, on 100 papers
    uv run python scripts/record_hygiene.py ask     # question C, on every paper that passed
    uv run python scripts/record_hygiene.py tally   # the counts of docs/record-hygiene.md

Two populations: the 159 papers the scope gate let in for the week of #13, whatever
their journal, and the 2,007 of 26 weeks that pass the gate and the whitelist (#18).

Abstracts stay under `runs/record_rules/`, which git ignores.
"""

from __future__ import annotations

import argparse
import json
import random
import re
import statistics
import sys
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "runs" / "record_rules"
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

import journal_whitelist as listed18  # noqa: E402
import one_issue as issue13  # noqa: E402
import scope_gate as measured  # noqa: E402
import scope_judgement as papers6  # noqa: E402
import scope_volume_survey as survey  # noqa: E402
import tradition_scope as traditions7  # noqa: E402
from pipeline import llm, paper_kind, record_rules as rules  # noqa: E402
from pipeline.collectors.base import clean_text, invert_abstract  # noqa: E402

EXPERIMENT = re.compile(r"experiment|randomi[sz]ed|trial|virtual reality|immersive|\bVR\b", re.I)
SAID = re.compile(r"protocol|psychometr|validation|validity|laborator|chamber", re.I)
SEED = 20270102
SHOWN = 20  # of what each rule takes out, to look for mistakes
PILOT = 100
MAX_USD = 6.0  # registered in the issue before the run
KINDS = paper_kind.KINDS[:3]
# Titles likely to touch C, so that a pilot of 100 meets its boundary at all.
PLAIN = re.compile(r"protocol|psychometr|validat|validity|reliab|scale|laborator|chamber|virtual|simulat|"
                   r"experiment|trial|immersive|eye.?track|EEG", re.I)


def frame() -> dict[str, int]:
    """{work: week} of every research paper citing three or more works of the review."""
    return {r["id"]: r["week"] for r in traditions7.load_frame()
            if r["research"] and r["k"] >= measured.CUT}


def fetch() -> dict[str, dict]:
    papers6.OUT = OUT
    ids = sorted(frame())
    found: dict[str, dict] = {}
    with ThreadPoolExecutor(5) as pool:
        for some in pool.map(issue13.records, [ids[n:n + 100] for n in range(0, len(ids), 100)]):
            found.update(some)
    return found


def record(work: dict) -> rules.Record:
    source = (work.get("primary_location") or {}).get("source") or {}
    return rules.Record(
        id=survey.short(work["id"]), title=clean_text(work.get("title")) or "",
        abstract=invert_abstract(work.get("abstract_inverted_index")) or "", doi=work.get("doi") or "",
        authors=tuple(a["author"].get("display_name") or "" for a in work.get("authorships") or []),
        published=work.get("publication_date") or "", in_repository=source.get("type") == "repository")


def populations() -> tuple[list[str], list[str], dict[str, bool]]:
    """(the 159, the 2,007, {work in the whitelist's journals: had an abstract})."""
    week = [p["id"] for p in issue13.split(issue13.load())["in"]]
    keep = {j["id"] for j in listed18.whitelist()}
    done = json.loads((listed18.OUT / "all.json").read_text(encoding="utf-8"))["papers"]
    listed = {w: done[w]["abstract"] for w, _, s in listed18.frame()["recent"] if listed18.current(s) in keep}
    return week, [w for w in listed if done[w]["in"]], listed


def drawn(ids: list[str], name: str, n: int = SHOWN) -> list[str]:
    ids = sorted(ids)
    return random.Random(f"{SEED}:{name}").sample(ids, min(n, len(ids)))


def show_rules() -> None:
    works = fetch()
    records = {i: record(w) for i, w in works.items()}
    week, passed, listed = populations()
    judged = [p["id"] for p in issue13.load()["papers"]]
    groups = {"14,921 records": list(records), "534 of that week, before the gate": judged,
              "5,198 of the whitelist, before the gate": list(listed), "159": week, "2,007": passed}
    for name, ids in groups.items():
        some = [records[i] for i in ids]
        print(f"{name}: title only {sum(map(rules.title_only, some))}, titles cleaned "
              f"{sum(rules.clean_title(r.title) != r.title for r in some)}, dropped as duplicates "
              f"{len(rules.duplicates(some))}")
    print("\n## title only, drawn from all records")
    out = [i for i, r in records.items() if rules.title_only(r)]
    print(Counter(works[i]["type"] for i in out))
    for i in drawn(out, "title-only"):
        print("-", records[i].title, "|", works[i]["type"])
    print("\nkept, no abstract and four words:")
    for r in records.values():
        if len(r.abstract) < rules.MIN_ABSTRACT and rules.words(r.title) == 4 and works[r.id]["type"] != "book-chapter":
            print("-", r.title, "|", works[r.id]["type"])
    print("\n## titles cleaned")
    for r in records.values():
        if rules.clean_title(r.title) != r.title:
            print("-", r.title, "\n  ->", rules.clean_title(r.title))
    print("\n## merged, kept <- dropped")
    for kept, gone, why in rules.duplicates(list(records.values())):
        a, b = (("repository" if r.in_repository else "published") for r in (kept, gone))
        print(f"- [{why}] {kept.title} ({kept.id}, {a}, {kept.published}) <- {gone.title} ({gone.id}, {b}, {gone.published})")
    print("\n## alike and not merged")
    for a, b in rules.look_alikes(list(records.values())):
        print(f"- {a.title} ({a.id}) | {b.title} ({b.id}) | text {rules.shared_text(a, b) or 0:.2f}")


def client(calls: int) -> llm.LLMClient:
    measured.OUT = OUT
    llm.UsageState = measured.Usage
    # One deliberate batch of about 2,100, held by the registered spend; the cap per
    # run in the configuration is a guard against loops and keeps its value.
    return llm.LLMClient(task="paper_kind", max_calls_this_run=calls, max_spend_usd=MAX_USD)


def ask(ids: list[str], name: str) -> dict[str, dict | None]:
    works = fetch()
    texts = {i: record(works[i]) for i in ids}
    for p in issue13.load()["papers"]:  # #13 took a few abstracts from Crossref
        if p["id"] in texts and p["abstract"]:
            texts[p["id"]] = replace(texts[p["id"]], abstract=p["abstract"])
    short = [i for i in ids if len(texts[i].abstract) < measured.MIN_ABSTRACT]
    ids = [i for i in ids if i not in set(short)]
    c = client(len(ids))
    with ThreadPoolExecutor(measured.AT_ONCE) as pool:
        answers = dict(zip(ids, pool.map(
            lambda i: paper_kind.ask(texts[i].title or "(untitled)", texts[i].abstract, i, c)[0], ids)))
    (OUT / f"{name}.json").write_text(json.dumps(
        {"prompt_version": c.prompt_version, "model": c.model, "answers": answers}, ensure_ascii=False, indent=1),
        encoding="utf-8")
    print(len(ids), "papers,", c.calls_this_run, "calls,", len(short), "without a text,",
          sum(a is None for a in answers.values()), "unusable,", Counter(a["kind"] for a in answers.values() if a))
    return answers


def pilot() -> None:
    week, passed, _ = populations()
    works = fetch()
    everyone = sorted({*week, *passed})
    told = [i for i in everyone if PLAIN.search(clean_text(works[i].get("title")) or "")]
    ids = drawn(told, "pilot-told", PILOT // 2)
    ids += drawn([i for i in everyone if i not in set(told)], "pilot-rest", PILOT - len(ids))
    for i, a in ask(ids, "pilot").items():
        print(f"\n[{a and a['kind']}] {clean_text(works[i].get('title'))}\n   {a and a['reason']}")


def ask_all() -> None:
    week, passed, _ = populations()
    ask(sorted({*week, *passed}), "kinds")


def tally() -> None:
    """Every number of the report, from what is stored. Asks nothing."""
    works, weeks = fetch(), frame()
    records = {i: record(w) for i, w in works.items()}
    title = {i: rules.clean_title(r.title) for i, r in records.items()}
    kinds = json.loads((OUT / "kinds.json").read_text(encoding="utf-8"))["answers"]
    week, passed, _ = populations()
    mega = {j["id"] for j in listed18.whitelist() if j["megajournal"]}
    where = {w: listed18.current(s) for w, _, s in listed18.frame()["recent"]}
    kind = {i: (kinds.get(i) or {}).get("kind") for i in {*week, *passed}}
    print("no answer", sum(k is None for k in kind.values()))
    for name, ids in (("the 159", week), ("the 2,007", passed)):
        n = Counter(kind[i] for i in ids)
        print(f"{name}: title only {sum(rules.title_only(records[i]) for i in ids)}, duplicates "
              f"{len(rules.duplicates([records[i] for i in ids]))}, {dict(n)}, C {sum(n[k] for k in KINDS)}")

    def line(name: str, ids: list[str]) -> None:
        series = [len(issue13.once_each([{"id": i, "title": records[i].title} for i in ids if weeks[i] == w]))
                  for w in range(survey.WEEKS)]
        settled = series[:listed18.SETTLED]
        print(f"{name}: {sum(series)}, median {statistics.median(settled)}, range {min(settled)} to {max(settled)}, "
              f"that week {len(set(ids) & set(week))}")
    line("before", passed)
    for k in KINDS:
        line(f"without {k}", [i for i in passed if kind[i] != k])
    left = [i for i in passed if kind[i] not in KINDS]
    line("without all of them", left)
    line("the same, without megajournals", [i for i in left if where[i] not in mega])
    line("before, without megajournals", [i for i in passed if where[i] not in mega])
    print("\n## suspects of #13")
    twins = {gone.id for _, gone, _ in rules.duplicates([records[i] for i in week])}
    for i, why in listed18.PREDICTED.items():
        print("-", i, why, "|", title[i], "| title only", rules.title_only(records[i]), "| title cleaned",
              title[i] != records[i].title, "| duplicate", i in twins, "|", kind[i], "|", works[i]["type"],
              "|", (kinds[i] or {}).get("reason"))
    for k in KINDS:
        some = [i for i in passed if kind[i] == k]
        print(f"\n## {k}: {min(SHOWN, len(some))} of {len(some)}, at random")
        for i in drawn(some, k):
            print("-", title[i], "|", kinds[i]["reason"])
        print("that week:", [title[i] for i in week if kind[i] == k])
    near = [i for i in passed if kind[i] == "none" and EXPERIMENT.search(records[i].title)]
    print(f"\n## kept, though the title speaks of an experiment, a trial or VR: {SHOWN} of {len(near)}")
    for i in drawn(near, "near"):
        print("-", title[i], "|", kinds[i]["reason"])
    missed = [i for i in passed if kind[i] == "none" and SAID.search(records[i].title)]
    print("\n## kept, though the title says protocol, validation or laboratory:", len(missed))
    for i in missed:
        print("-", title[i], "|", kinds[i]["reason"])


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("step", choices=["fetch", "rules", "pilot", "ask", "tally"])
    {"fetch": lambda: print(len(fetch())), "rules": show_rules, "pilot": pilot,
     "ask": ask_all, "tally": tally}[parser.parse_args().step]()


if __name__ == "__main__":
    main()
