"""Where the abstracts the scope gate could not read can be had (issue #24).

    uv run python scripts/missing_abstracts.py fetch   # asks the three sources by DOI
    uv run python scripts/missing_abstracts.py cover   # coverage, overlap, what is left
    uv run python scripts/missing_abstracts.py gate    # the gate, on what was recovered
    uv run python scripts/missing_abstracts.py tally   # the weekly counts with it

The population is every paper of 26 weeks that cites three or more works of the
review, sits in a journal of the whitelist, and had no abstract to read in #18.
All of them, not a sample: a source that slows us down stops the run, and nothing
is cut down in silence.

Crossref had been asked already in #18, wherever OpenAlex had no abstract. So
what it "adds" here is nothing by construction, and what it did add is counted
over all the papers of the journals.

**No abstract leaves `runs/missing_abstracts/`**, which git ignores.
"""

from __future__ import annotations

import argparse
import json
import re
import statistics
import sys
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "runs" / "missing_abstracts"
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

import httpx  # noqa: E402

import journal_whitelist as listed18  # noqa: E402
import one_issue as issue13  # noqa: E402
import scope_gate as measured  # noqa: E402
import scope_judgement as papers6  # noqa: E402
import scope_volume_survey as survey  # noqa: E402
from pipeline import llm, scope_gate as gate  # noqa: E402
from pipeline.collectors.base import clean_text  # noqa: E402

S2 = "https://api.semanticscholar.org/graph/v1/paper/batch"
EPMC = "https://www.ebi.ac.uk/europepmc/webservices/rest/searchPOST"
S2_BATCH, EPMC_BATCH = 500, 50
MAX_USD = 4.0  # registered in the issue before the run
SOURCES = ("s2", "epmc", "crossref")
ELSEVIER = "Elsevier BV"
VERSION = "scope/gate@1.0.0"  # what #13 and #18 were counted with


class Slowed(RuntimeError):
    """A source refused for its rate limit. The run stops; the population is not cut."""


def bare_doi(value: str | None) -> str:
    return re.sub(r"^https?://(dx\.)?doi\.org/", "", value or "").strip().lower()


def post(url: str, tries: int = 4, wait: float = 10.0, **kw) -> dict | list:
    for attempt in range(tries):
        r = httpx.post(url, timeout=90, **kw)
        if r.status_code != 429:
            r.raise_for_status()
            return r.json()
        if attempt < tries - 1:
            time.sleep(wait)
    raise Slowed(f"{url} refused {tries} times")


def frame() -> dict[str, dict]:
    """Every paper of the whitelist's journals: week, journal, publisher, and #18's answer."""
    where = {j["id"]: j for j in listed18.whitelist()}
    done = json.loads((listed18.OUT / "all.json").read_text(encoding="utf-8"))["papers"]
    out = {}
    for work, week, source in listed18.frame()["recent"]:
        j = where.get(listed18.current(source))
        if j:
            out[work] = {"id": work, "week": week, "journal": j["name"], "publisher": j["publisher"],
                         "mega": j["megajournal"], **done[work]}
    return out


def records(papers: dict[str, dict]) -> dict[str, dict]:
    """The OpenAlex records #18 stored, in the batches it asked for."""
    papers6.OUT = listed18.OUT
    done = json.loads((listed18.OUT / "all.json").read_text(encoding="utf-8"))["papers"]
    found = issue13.records(sorted(done))
    papers6.OUT = OUT
    return {i: found[i] for i in papers if i in found}


def batches(dois: list[str], size: int) -> list[list[str]]:
    dois = sorted(set(dois))
    return [dois[n:n + size] for n in range(0, len(dois), size)]


def from_s2(dois: list[str], tries: int = 4, wait: float = 10.0) -> dict[str, dict]:
    found = {}
    for b in batches(dois, S2_BATCH):
        body = papers6.stored("s2-" + measured.digest("|".join(b))[:16], lambda: post(
            S2, tries=tries, wait=wait, params={"fields": "title,abstract,externalIds,openAccessPdf"},
            json={"ids": [f"DOI:{d}" for d in b]}))
        found.update({d: x for d, x in zip(b, body, strict=True) if x})
    return found


def from_epmc(dois: list[str]) -> dict[str, dict]:
    def one(b: list[str]) -> dict:
        query = " OR ".join(f'DOI:"{d}"' for d in b)
        return papers6.stored("epmc-" + measured.digest("|".join(b))[:16], lambda: post(
            EPMC, data={"query": query, "format": "json", "resultType": "core", "pageSize": 1000}))
    found: dict[str, dict] = {}
    with ThreadPoolExecutor(3) as pool:
        for body in pool.map(one, batches(dois, EPMC_BATCH)):
            for x in body["resultList"]["result"]:
                d = bare_doi(x.get("doi"))
                if d and (d not in found or not found[d].get("abstractText")):
                    found[d] = x
    return {d: x for d, x in found.items() if d in set(dois)}


def text_of(record: dict | None, field: str) -> str:
    return clean_text((record or {}).get(field)) or ""


def recovered(papers: list[dict]) -> list[dict]:
    """Each paper with what every source holds, whatever its length."""
    papers6.OUT = OUT
    dois = [p["doi"] for p in papers if p["doi"]]
    epmc = from_epmc(dois)
    try:
        s2 = from_s2(dois)
    except Slowed as e:
        print("NOT MEASURED, stopped by a rate limit:", e)
        s2 = None
    papers6.OUT = listed18.OUT
    out = []
    for p in papers:
        of_s2 = (s2 or {}).get(p["doi"])
        held = {"s2": None if s2 is None else text_of(of_s2, "abstract"), "epmc": text_of(epmc.get(p["doi"]), "abstractText"),
                "crossref": (papers6.crossref_abstract(p["raw_doi"]) or "") if p["raw_doi"] else ""}
        notice = ((of_s2 or {}).get("openAccessPdf") or {}).get("disclaimer") or ""
        out.append(p | {"text": held, "known": {"s2": bool(of_s2), "epmc": p["doi"] in epmc},
                        "elided": "elided by the publisher" in notice})
    papers6.OUT = OUT
    return out


def missing() -> list[dict]:
    papers = frame()
    works = records(papers)
    return [p | {"raw_doi": re.sub(r"^https?://(dx\.)?doi\.org/", "", works.get(i, {}).get("doi") or ""),
                 "doi": bare_doi(works.get(i, {}).get("doi"))}
            for i, p in papers.items() if not p["abstract"]]


def readable(text: str | None) -> bool:
    return len(text or "") >= measured.MIN_ABSTRACT


def fetch() -> None:
    rows = recovered(missing())
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "recovered.json").write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")
    print(len(rows), "papers,", sum(bool(p["doi"]) for p in rows), "with a DOI,",
          sum(any(readable(t) for t in p["text"].values()) for p in rows), "readable now")


def load() -> list[dict]:
    return json.loads((OUT / "recovered.json").read_text(encoding="utf-8"))


def overlap(rows: list[dict]) -> Counter:
    """How many papers each exact set of sources can fill; () is nowhere."""
    return Counter(tuple(s for s in SOURCES if readable(p["text"][s])) for p in rows)


def pct(part: int, whole: int) -> str:
    return f"{part / whole:.1%}" if whole else "-"


def cover() -> None:
    """Coverage by source and by exact overlap; what is left, by publisher and journal."""
    rows = load()
    groups = {"all": rows, "Elsevier": [p for p in rows if p["publisher"] == ELSEVIER]}
    names = {"s2": "Semantic Scholar", "epmc": "Europe PMC", "crossref": "Crossref"}
    counted = {g: overlap(some) for g, some in groups.items()}
    body = [[" + ".join(names[s] for s in key) + (" only" if len(key) == 1 else "") if key else "**nowhere**",
             *(f"{counted[g][key]} ({pct(counted[g][key], len(groups[g]))})" for g in groups)]
            for key in sorted(set().union(*counted.values()), key=lambda k: (not k, len(k), k))]
    print(survey.table(["filled by", *(f"{g}, {len(some)}" for g, some in groups.items())], body))
    for s in SOURCES:
        print(names[s], {g: f"{sum(readable(p['text'][s]) for p in some)} of {len(some)}" for g, some in groups.items()},
              "| has a record of", sum(p["known"].get(s, False) for p in rows),
              "| too short", sum(0 < len(p["text"][s] or "") < measured.MIN_ABSTRACT for p in rows))
    print("marked by Semantic Scholar as elided by the publisher", sum(p["elided"] for p in rows))
    left = [p for p in rows if not any(readable(t) for t in p["text"].values())]
    print("left", len(left), Counter(p["publisher"] for p in left).most_common())
    total, had = Counter(p["journal"] for p in rows), Counter(p["journal"] for p in frame().values())
    print(survey.table(["journal", "left", "papers of the journal", "filled here"], [
        [j, n, had[j], total[j] - n] for j, n in Counter(p["journal"] for p in left).most_common(25)]))
    print("journals with any left", len({p["journal"] for p in left}))


def run_gate() -> None:
    """The frozen gate, on Europe PMC's abstracts. See docs/missing-abstracts.md for
    why those that only Semantic Scholar holds are not sent to a model."""
    measured.OUT = OUT
    llm.UsageState = measured.Usage
    client = llm.LLMClient(task="scope_gate", max_spend_usd=MAX_USD)
    if client.prompt_version != VERSION:
        sys.exit(f"the counts of #18 were made with {VERSION}, not {client.prompt_version}")
    asked = [p for p in load() if readable(p["text"]["epmc"])]
    with ThreadPoolExecutor(measured.AT_ONCE) as pool:
        answers = list(pool.map(lambda p: gate.ask(p["title"], p["text"]["epmc"], p["id"], client)[0], asked))
    (OUT / "gate.json").write_text(json.dumps({p["id"]: a for p, a in zip(asked, answers)},
                                              ensure_ascii=False, indent=1), encoding="utf-8")
    print(len(asked), "asked,", client.calls_this_run, "calls,", sum(a is None for a in answers), "unusable,",
          sum(passes(a) for a in answers), "in")


def passes(answer: dict | None) -> bool:
    return bool(answer and answer["a"] and answer["b"])


def weekly(papers: list[dict]) -> list[int]:
    """Papers a week, one deposited twice in a week counted once, as in #18."""
    return [len(issue13.once_each([p for p in papers if p["week"] == n])) for n in range(survey.WEEKS)]


def share(some: list[dict]) -> str:
    yes = sum(p["in"] for p in some)
    low, high = papers6.wilson(yes, len(some))
    return f"{yes} of {len(some)}, {pct(yes, len(some))} ({low:.1%} to {high:.1%})"


def tally() -> None:
    """What #18's counts become. Asks nothing."""
    papers = frame()
    answers = json.loads((OUT / "gate.json").read_text(encoding="utf-8"))
    before = [p for p in papers.values() if p["abstract"]]
    now = [papers[i] | {"in": passes(a)} for i, a in answers.items()]
    held = [p for p in load() if readable(p["text"]["s2"]) and p["id"] not in answers]
    unread = {p["id"] for p in issue13.split(issue13.load())["unread"]}
    base = [p for p in before if p["in"]]
    for name, more in (("as in #18", []), ("with those recovered", [p for p in now if p["in"]]),
                       ("and if every one held back passed", [p for p in now if p["in"]] + held)):
        series = weekly(base + more)
        print(f"{name}: {sum(series)} in 26 weeks, median {statistics.median(series[:listed18.SETTLED])}, "
              f"range {min(series[:listed18.SETTLED])} to {max(series[:listed18.SETTLED])}, "
              f"that week +{sum(p['id'] in unread for p in more)}")
    print("held back", len(held), "| recovered in", sum(p["in"] for p in now), "of", len(now))
    print("pass, had an abstract:", share(before), "| recovered:", share(now))
    mine = {p["journal"] for p in now}
    rate = {j: [p["in"] for p in before if p["journal"] == j] for j in {p["journal"] for p in papers.values()}}
    comparable = [p for p in now if len(rate[p["journal"]]) >= 5]
    print("the same journals, had an abstract:", share([p for p in before if p["journal"] in mine]))
    print(f"expected of {len(comparable)} recovered at their own journals' rates:",
          round(sum(statistics.mean(rate[p["journal"]]) for p in comparable), 1),
          "| found", sum(p["in"] for p in comparable))
    for name, some in (("had", before), ("recovered", now)):
        print("Elsevier,", name, share([p for p in some if p["publisher"] == ELSEVIER]))
    left = [p for p in papers.values() if not p["abstract"] and p["id"] not in answers and p["publisher"] == ELSEVIER]
    whole = [p["in"] for p in before if p["publisher"] == ELSEVIER]
    guess = sum(statistics.mean(rate[p["journal"]] if len(rate[p["journal"]]) >= 5 else whole) for p in left)
    settled = [p for p in left if p["week"] < listed18.SETTLED]
    print(f"Elsevier still unread {len(left)}; at each journal's own rate about {guess:.0f} would pass, "
          f"{guess * len(settled) / len(left) / listed18.SETTLED:.0f} a week")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("step", choices=["fetch", "cover", "gate", "tally"])
    {"fetch": fetch, "cover": cover, "gate": run_gate, "tally": tally}[parser.parse_args().step]()


if __name__ == "__main__":
    main()
