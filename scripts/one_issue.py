"""One week as one issue, to be read and not published (issue #13).

    uv run python scripts/one_issue.py judge   # picks the week, fetches, asks the gate
    uv run python scripts/one_issue.py build   # draws ten, summarises, runs `uc site`
    uv run python scripts/one_issue.py lists   # prints every title, for docs/one-issue.md

Candidates are the census of #2 (three or more works of the review cited,
research types), not the inherited collector, which sees 21.3% of them. So this
is **not what the running service would produce**.

The ten are drawn at random from what the gate lets in, and nobody picks them:
the question is what an ordinary week looks like, not the best one. The seed was
committed before the gate was run.

Everything is written under `runs/one_issue/`, which git ignores. `content/` is
not touched, nothing is sent, and nothing is published. The editor's note is read
from `runs/one_issue/editor_note.txt` when that file exists.
"""

from __future__ import annotations

import argparse
import json
import os
import random
import re
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "runs" / "one_issue"
if __name__ == "__main__":
    # Before anything of the pipeline is imported: `pipeline.paths` reads these
    # once. Only as a script, so that importing this redirects nobody else.
    os.environ["UC_CONTENT"] = str(OUT / "content")
    os.environ["UC_RUNS"] = str(OUT / "pipeline-runs")
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

import httpx  # noqa: E402

import scope_gate as measured  # noqa: E402
import scope_judgement as papers6  # noqa: E402
import scope_volume_survey as survey  # noqa: E402
import tradition_scope as traditions7  # noqa: E402
from pipeline import llm, scope_gate as gate, store  # noqa: E402
from pipeline.collectors.base import clean_text, invert_abstract  # noqa: E402
from pipeline.collectors.openalex import work_to_item  # noqa: E402
from pipeline.metrics import Run  # noqa: E402
from pipeline.models import Headline, Issue, LlmProvenance, ScanMeta  # noqa: E402

SEED = 20261230
DRAWN = 10
REJECTED_SHOWN = 20
MEDIAN = 535  # research types, k>=3, over the 23 settled weeks (#2)
SETTLED = 23  # the last three weeks were still being indexed
SELECT = ("id,ids,doi,title,display_name,type,publication_date,authorships,primary_location,"
          "best_oa_location,locations,topics,primary_topic,referenced_works,related_works,"
          "cited_by_count,is_retracted,abstract_inverted_index")


def pick_week(rows: list[dict]) -> tuple[int, int]:
    """(week, papers): the settled week without a first of the month whose volume
    is nearest the median. The earliest wins a tie."""
    best = None
    for week, (start, _) in enumerate(survey.weeks()[:SETTLED]):
        if any((start + timedelta(days=d)).day == 1 for d in range(7)):
            continue
        n = sum(eligible(r, week) for r in rows)
        if best is None or abs(n - MEDIAN) < abs(best[1] - MEDIAN):
            best = (week, n)
    return best


def eligible(row: dict, week: int) -> bool:
    return row["week"] == week and row["research"] and row["k"] >= measured.CUT


def same_title(title: str) -> str:
    return re.sub(r"\W+", " ", title.lower()).strip()


def once_each(papers: list[dict]) -> list[dict]:
    """A paper deposited twice under one title is one candidate."""
    seen: dict[str, dict] = {}
    for p in papers:
        seen.setdefault(same_title(p["title"]) or p["id"], p)
    return list(seen.values())


def draw(ids: list[str], n: int, name: str) -> list[str]:
    ids = sorted(ids)
    return random.Random(f"{SEED}:{name}").sample(ids, min(n, len(ids)))


def records(ids: list[str]) -> dict[str, dict]:
    def fetch(batch: list[str]) -> dict:
        r = httpx.get(survey.API, timeout=60, params={
            "filter": f"ids.openalex:{'|'.join(batch)}", "per_page": 100, "select": SELECT,
        }, headers={"Authorization": f"Bearer {papers6.openalex_key()}"})
        r.raise_for_status()
        return r.json()

    found = {}
    for n in range(0, len(ids), 100):
        batch = ids[n:n + 100]
        name = "works-" + measured.digest("|".join(batch))[:16]
        found.update({survey.short(w["id"]): w for w in papers6.stored(name, lambda: fetch(batch))["results"]})
    return found


def readable_text(work: dict) -> str:
    """The abstract, from OpenAlex and then Crossref; "" when neither has one."""
    body = invert_abstract(work.get("abstract_inverted_index")) or ""
    if len(body) < measured.MIN_ABSTRACT and work.get("doi"):
        doi = re.sub(r"^https?://(dx\.)?doi\.org/", "", work["doi"])
        body = papers6.crossref_abstract(doi) or body
    return body if len(body) >= measured.MIN_ABSTRACT else ""


def judge() -> None:
    papers6.OUT = measured.OUT = OUT
    llm.UsageState = measured.Usage
    rows = traditions7.load_frame()
    week, n = pick_week(rows)
    ids = sorted(r["id"] for r in rows if eligible(r, week))
    works = records(ids)
    papers = once_each([{"id": i, "title": clean_text(works[i].get("title")) or "(untitled)"}
                        for i in ids if i in works])
    for p in papers:
        p["abstract"] = readable_text(works[p["id"]])
    client = llm.LLMClient(task="scope_gate")
    asked = [p for p in papers if p["abstract"]]
    with ThreadPoolExecutor(measured.AT_ONCE) as pool:
        replies = list(pool.map(lambda p: gate.ask(p["title"], p["abstract"], p["id"], client), asked))
    for p, (answer, _) in zip(asked, replies):
        p["answer"] = answer
    (OUT / "judged.json").write_text(json.dumps({
        "week": week, "candidates": n, "no_record": len(ids) - len(works), "distinct": len(papers),
        "prompt_version": client.prompt_version, "model": client.model, "papers": papers,
    }, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(counts(load()), indent=1))


def load() -> dict:
    return json.loads((OUT / "judged.json").read_text(encoding="utf-8"))


def split(judged: dict) -> dict[str, list[dict]]:
    """in / out / unusable / unread. An unusable answer is neither a yes nor a no."""
    parts: dict[str, list[dict]] = {"in": [], "out": [], "unusable": [], "unread": []}
    for p in judged["papers"]:
        if not p["abstract"]:
            parts["unread"].append(p)
        elif not p["answer"]:
            parts["unusable"].append(p)
        else:
            parts["in" if p["answer"]["a"] and p["answer"]["b"] else "out"].append(p)
    return parts


def counts(judged: dict) -> dict:
    start, end = survey.weeks()[judged["week"]]
    return {"week": f"{start} to {end}", "candidates": judged["candidates"],
            "no_record": judged["no_record"], "distinct": judged["distinct"],
            **{k: len(v) for k, v in split(judged).items()}, "seed": SEED,
            "prompt": judged["prompt_version"], "model": judged["model"]}


def build() -> None:
    from pipeline.linking.pipeline import link_items
    from pipeline.score.headline import best_candidate
    from pipeline.summarize.headline import write_headline
    from pipeline.summarize.run import summarize_items

    papers6.OUT = measured.OUT = OUT
    llm.UsageState = measured.Usage
    judged = load()
    parts = split(judged)
    works = records(sorted(r["id"] for r in traditions7.load_frame() if eligible(r, judged["week"])))
    start, end = survey.weeks()[judged["week"]]

    chosen = draw([p["id"] for p in parts["in"]], DRAWN, "issue")
    text = {p["id"]: p["abstract"] for p in judged["papers"]}
    items = []
    for i in chosen:
        item = work_to_item(works[i])
        item.bibliography.abstract = text[i]
        item.provenance.scope_gate = LlmProvenance(model=judged["model"],
                                                   prompt_version=judged["prompt_version"])
        items.append(item)
    unread = [x for p in parts["unread"] if (x := work_to_item(works[p["id"]]))]

    shutil.rmtree(OUT / "content", ignore_errors=True)
    run = Run.for_date(end)
    link_items(items, run)
    result = summarize_items(items, run)
    if result["summarized"] != len(items):
        sys.exit(f"{result}: not every paper was summarised; no issue written")
    lead = best_candidate(items)
    line, basis = write_headline(lead, others=items)
    note = OUT / "editor_note.txt"
    issue = Issue(
        date=end, covers_from=start, covers_to=end, backfilled=True,
        headline=Headline(present=True, work_key=lead.work_key, line=line, basis=basis),
        scan_meta=ScanMeta(candidates_scanned=judged["distinct"], candidates_after_gate=len(parts["in"]),
                           items_published=len(items), unreadable_count=len(unread)),
        items=sorted(i.work_key for i in items), unreadable=sorted(i.work_key for i in unread),
        editor_note=note.read_text(encoding="utf-8").strip() if note.exists() else None,
        trial=(f"A trial issue for {start} to {end}, not a published one. {judged['distinct']} papers "
               f"that week cite three or more works of our review. A model read the {len(parts['in']) + len(parts['out'])} "
               f"with an open abstract and found {len(parts['in'])} in scope. The {len(items)} below were drawn "
               "from those at random, not chosen."),
        run_id=run.run_id,
    )
    for item in items + unread:
        store.save_item(item, today=end)
    store.save_issue(issue)
    run.save()
    subprocess.run([sys.executable, "-m", "pipeline.cli", "site", "--no-review"], cwd=ROOT, check=True)
    shutil.rmtree(OUT / "site", ignore_errors=True)
    shutil.copytree(ROOT / "site", OUT / "site")
    print("headline", basis, "|", line)
    print("open", OUT / "site" / "issues" / f"{end}.html")


def lists() -> None:
    judged = load()
    parts = split(judged)
    chosen = set(draw([p["id"] for p in parts["in"]], DRAWN, "issue"))
    shown = set(draw([p["id"] for p in parts["out"]], REJECTED_SHOWN, "rejected"))
    rows = sorted(parts["in"], key=lambda p: p["title"].lower())
    print(f"### In scope: all {len(rows)}\n\nThe ten on the page are in bold.\n")
    for p in rows:
        print(f"- **{p['title']}**" if p["id"] in chosen else f"- {p['title']}")
    print(f"\n### Left out: {len(shown)} of {len(parts['out'])}, at random\n")
    print(survey.table(["title", "A", "B", "the model's reason"], [
        [measured.cell(p["title"]), measured.yn(p["answer"]["a"]), measured.yn(p["answer"]["b"]),
         measured.cell(p["answer"]["b_reason" if p["answer"]["a"] else "a_reason"])]
        for p in parts["out"] if p["id"] in shown]))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("step", choices=["judge", "build", "lists"])
    {"judge": judge, "build": build, "lists": lists}[parser.parse_args().step]()


if __name__ == "__main__":
    main()
