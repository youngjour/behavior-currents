"""The journals this service reads: the operator's list, matched, and what it lacks (issue #18).

    uv run python scripts/journal_whitelist.py match   # the list's rows to OpenAlex sources
    uv run python scripts/journal_whitelist.py count   # what the list keeps, against the predictions
    uv run python scripts/journal_whitelist.py gate    # asks the scope gate about a sample a journal
    uv run python scripts/journal_whitelist.py page    # the journals the list lacks, to be judged

Candidates come from two places: (a) the journals the review's corpus sits in, and
(b) the journals that papers the scope gate lets in have appeared in over the last
26 weeks. (a) alone would miss journals founded since the review's history was
written. (b) is estimated: at most `SAMPLED` papers a journal are put to the gate.

**No measure of impact orders or selects anything here.** The page shows
`2yr_mean_citedness` and sorts by the works the review's corpus holds.

Everything but this script and the page's template stays under `runs/`, which git
ignores. The scope gate is used as it is.
"""

from __future__ import annotations

import argparse
import json
import random
import re
import statistics
import sys
import unicodedata
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "runs" / "journal_whitelist"
LIST = ROOT / "vocab" / "sources" / "journals.notion_list.md"
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

import httpx  # noqa: E402

import one_issue as issue13  # noqa: E402
import scope_gate as measured  # noqa: E402
import scope_judgement as papers6  # noqa: E402
import scope_volume_survey as survey  # noqa: E402
import tradition_scope as traditions7  # noqa: E402
from pipeline import llm, scope_gate as gate  # noqa: E402
from pipeline.collectors.base import clean_text  # noqa: E402

SOURCES = "https://api.openalex.org/sources"
FIELDS = ("id,display_name,alternate_titles,abbreviated_title,issn_l,issn,type,host_organization_name,"
          "works_count,first_publication_year,last_publication_year,summary_stats,listed_in")
TEMPLATE = Path(__file__).with_name("journal_whitelist.html")
SEED = 20261231
SAMPLED = 20  # papers put to the gate for one journal
FEWEST = 10  # k>=3 papers a journal needs before (b) looks at it
FROM_CORPUS, FROM_RECENT = 50, 30  # how many (a) and (b) each bring
TITLES = 5
SETTLED = issue13.SETTLED
# Rows whose title is no title OpenAlex records. Each was looked up and read.
BY_HAND = {
    "Journal of Urbanism": "S59829311",  # recorded with its subtitle
    "TeMA Journal of Land Use, Mobility and Environment": "S2765024721",  # recorded as "TeMA"
    "ISPRS Archives (International Archives of the Photogrammetry, Remote Sensing and Spatial "
    "Information Sciences)": "S2737215817",
}
# Ids of an earlier title, or a second id, of the same journal. `issn_l` does not
# join these: a new title is given a new ISSN.
FORMER = {
    "S4210169418": "S4210191690",  # Environment and Planning B: Planning and Design
    "S5352200": "S4210204712",  # Environment and Planning C: Government and Policy
    "S25756285": "S159637997",  # Transportation Research Part A: General
    "S182208834": "S159637997",  # Transportation Research, before the parts
    "S4210212820": "S10201666",  # Health Education Quarterly
    "S4210188596": "S106822843",  # Social Science & Medicine (1967)
    "S2764939010": "S2737215817",  # ISPRS Archives, second id
    "S16273689": "S104597489",  # Landscape and Planning
    "S90493266": "S104597489",  # Urban Ecology, merged into Landscape and Urban Planning
    "S4210179328": "S79990064",  # Journal of the American Institute of Planners
    "S152953893": "S2764498735",  # Annals of the Association of American Geographers
    "S142973085": "S4210216782",  # Journal of Housing for the Elderly
}
# Typed "journal" by OpenAlex, but proceedings or a series of working papers.
NOT_JOURNALS = {"Transportation research procedia", "Procedia Computer Science",
                "Arbeitsberichte Verkehrs- und Raumplanung"}
PUBLISHERS = {"ACS": "American Chemical Society", "BMC": "BioMed Central"}  # as OpenAlex spells them
PARTS = "Transportation Research Part A-F"
# Rows the operator has to confirm. Counted both ways until then; none is removed here.
SETTLE = [
    "International Journal of Environmental Research and Public Health",
    "Transportation Research Part B: Methodological",
    "Transportation Research Part E: Logistics and Transportation Review",
    "ISPRS Archives (International Archives of the Photogrammetry, Remote Sensing and Spatial "
    "Information Sciences)",
    "Journal of Architectural and Planning Research",
]
PREDICTED = {  # docs/journal-whitelist.md, registered before anything was matched
    "W7203815826": "1 marijuana", "W7214133985": "1 acoustics", "W7214110220": "1 playlist",
    "W7214398303": "1 nature-based", "W7214519417": "1 ESPAM", "W7214036677": "1 Bali campus",
    "W7214318797": "1 Plateau campus", "W7214328813": "2 Uganda", "W7214337817": "2 Uganda",
    "W7214096462": "2 Enugu", "W7214118273": "2 Enugu",
}
PART_TITLES = {
    "A": "Transportation Research Part A: Policy and Practice",
    "B": "Transportation Research Part B: Methodological",
    "C": "Transportation Research Part C: Emerging Technologies",
    "D": "Transportation Research Part D: Transport and Environment",
    "E": "Transportation Research Part E: Logistics and Transportation Review",
    "F": "Transportation Research Part F: Traffic Psychology and Behaviour",
}


def rows(text: str) -> list[dict]:
    """The table of the operator's list, one dict a row, nothing dropped."""
    table = [[c.strip() for c in line.strip().strip("|").split("|")]
             for line in text.splitlines() if line.startswith("|")]
    head, body = table[0], table[2:]
    assert all(len(r) == len(head) for r in body)
    return [dict(zip(head, r)) for r in body]


def titles(listed: list[dict]) -> list[dict]:
    """One entry a journal: the row that names six becomes six."""
    out = []
    for r in listed:
        name = r["Journal Title"]
        for title in PART_TITLES.values() if name == PARTS else [name]:
            out.append({"row": name, "title": title, "publisher": r["Publisher"],
                        "category": r["Category"], "index": r["Index"]})
    return out


def plain(name: str | None) -> str:
    text = unicodedata.normalize("NFKD", (name or "").lower().replace("&", " and "))
    text = "".join(c for c in text if not unicodedata.combining(c))
    return re.sub(r"^the ", "", re.sub(r"[^a-z0-9]+", " ", text).strip())


def variants(title: str) -> list[str]:
    """The title, and the name inside and outside a parenthesis."""
    inside = re.findall(r"\(([^)]*)\)", title)
    return list(dict.fromkeys([title, re.sub(r"\s*\([^)]*\)", "", title), *inside]))


def matched_on(title: str, source: dict) -> str | None:
    """Which field carries the title exactly, or None. Similar is not a match."""
    wanted = {plain(v) for v in variants(title)}
    if plain(source["display_name"]) in wanted:
        return "display_name"
    if wanted & {plain(a) for a in source.get("alternate_titles") or []}:
        return "alternate_titles"
    if plain(source.get("abbreviated_title")) in wanted:
        return "abbreviated_title"
    return None


def ask(name: str, params: dict) -> dict:
    def fetch() -> dict:
        r = httpx.get(SOURCES, timeout=60, params=params,
                      headers={"Authorization": f"Bearer {papers6.openalex_key()}"})
        r.raise_for_status()
        return r.json()
    return papers6.stored(name, fetch)


def search(title: str) -> list[dict]:
    found: dict[str, dict] = {}
    for v in variants(title):
        words = re.sub(r"[^\w\s]", " ", v)
        slug = re.sub(r"\W+", "-", plain(v))[:80]
        for s in ask(f"search-{slug}", {"search": words, "per_page": 50, "select": FIELDS})["results"]:
            found[s["id"].rsplit("/", 1)[1]] = s
    return list(found.values())


def match() -> None:
    papers6.OUT = OUT
    wanted = titles(rows(LIST.read_text(encoding="utf-8")))
    with ThreadPoolExecutor(5) as pool:
        answers = list(pool.map(lambda w: search(w["title"]), wanted))
    for w, sources in zip(wanted, answers):
        hits = [(matched_on(w["title"], s), s) for s in sources]
        w["hits"] = [{"on": on, **s} for on, s in hits if on]
        w["near"] = [s["display_name"] for on, s in hits if not on][:5]
    (OUT / "match.json").write_text(json.dumps(wanted, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{len({w['row'] for w in wanted})} rows, {len(wanted)} journals; "
          f"one hit {sum(len(w['hits']) == 1 for w in wanted)}, "
          f"several {sum(len(w['hits']) > 1 for w in wanted)}, none {sum(not w['hits'] for w in wanted)}")
    for w in wanted:
        if len(w["hits"]) != 1 or w["hits"][0]["on"] != "display_name" or w["hits"][0]["type"] != "journal":
            print("-", w["title"], "|", w["publisher"], "| near:" if not w["hits"] else "", "" if w["hits"] else w["near"])
            for h in w["hits"]:
                print("     ", h["on"], h["id"].rsplit("/", 1)[1], h["display_name"], h["issn_l"], h["type"],
                      h["host_organization_name"], h["works_count"], h["first_publication_year"], h["last_publication_year"])


def choose(entry: dict) -> str:
    """The id of a matched row. Of several exact hits, the one under its own name
    and the operator's publisher."""
    if entry["title"] in BY_HAND:
        return BY_HAND[entry["title"]]
    first = plain(PUBLISHERS.get(entry["publisher"], entry["publisher"])).split()[0]
    hits = sorted(entry["hits"], key=lambda h: (
        h["on"] != "display_name", first not in plain(h["host_organization_name"])))
    if len(hits) > 1 and first not in plain(hits[0]["host_organization_name"]):
        sys.exit(f"{entry['title']}: several hits and none with the publisher {entry['publisher']}")
    return survey.short(hits[0]["id"])


def listed_ids() -> dict[str, str]:
    """title -> OpenAlex id, for every journal on the operator's list."""
    return {w["title"]: choose(w) for w in json.loads((OUT / "match.json").read_text(encoding="utf-8"))}


def current(source: str | None) -> str | None:
    return FORMER.get(source, source)


def frame() -> dict:
    """{corpus: {journal: works}, recent: [[work, week, journal]]}, from the answers #2 stored."""
    path = OUT / "frame.json"
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    ledger = survey.Ledger()
    corpus = Counter(survey.short(survey.source_of(w).get("id")) for b in survey.batches()
                     for w in ledger.get("corpus", survey.corpus_params(b))["results"])
    census = survey.stored_census(ledger)
    recent = [[r["id"], r["week"], survey.short(survey.source_of(census[r["id"]]).get("id"))]
              for r in traditions7.load_frame() if r["research"] and r["k"] >= measured.CUT]
    out = {"corpus": corpus, "recent": recent}
    path.write_text(json.dumps(out), encoding="utf-8")
    return out


def sources(ids: list[str]) -> dict[str, dict]:
    found = {}
    ids = sorted(ids)
    batches = [ids[n:n + 100] for n in range(0, len(ids), 100)]
    with ThreadPoolExecutor(5) as pool:
        for body in pool.map(lambda b: ask("sources-" + measured.digest("|".join(b))[:16], {
                "filter": f"ids.openalex:{'|'.join(b)}", "per_page": 100, "select": FIELDS}), batches):
            found.update({survey.short(s["id"]): s for s in body["results"]})
    return found


def held(data: dict) -> tuple[Counter, Counter]:
    """(works in the corpus, k>=3 papers in 26 weeks) by journal, former titles joined."""
    corpus, recent = Counter(), Counter()
    for source, n in data["corpus"].items():
        corpus[current(source)] += n
    for _, _, source in data["recent"]:
        recent[current(source)] += 1
    return corpus, recent


def weekly(data: dict, journals: set[str]) -> list[int]:
    n = Counter(week for _, week, s in data["recent"] if current(s) in journals)
    return [n[i] for i in range(survey.WEEKS)]


def count() -> None:
    papers6.OUT = OUT
    data, listed = frame(), listed_ids()
    where = {work: current(s) for work, _, s in data["recent"]}
    parts = issue13.split(issue13.load())
    unsettled = {listed[t] for t in SETTLE if t in listed}
    print(f"{len(listed)} journals under {len(set(listed.values()))} ids")
    for name, keep in (("as written", set(listed.values())), ("without the rows to settle", set(listed.values()) - unsettled)):
        series = weekly(data, keep)
        print(f"{name}: of 159 in scope {sum(where.get(p['id']) in keep for p in parts['in'])}; "
              f"of {len(parts['unread'])} without an abstract {sum(where.get(p['id']) in keep for p in parts['unread'])}; "
              f"k>=3 before the gate {sum(series)} in 26 weeks, median {statistics.median(series[:SETTLED])}")
    keep = set(listed.values())
    for i, why in PREDICTED.items():
        print("  ", i, why, "STAYS" if where.get(i) in keep else "drops")
    for t in SETTLE:
        series = weekly(data, {listed[t]})
        print("  ", t[:60], "26 weeks:", sum(series), "median", statistics.median(series[:SETTLED]), "most", max(series))


def rest(data: dict, about: dict[str, dict], listed: set[str]) -> list[str]:
    """Journals that are not on the list. Repositories, preprint servers, book
    platforms, book series and conferences are not journals."""
    corpus, recent = held(data)
    return [i for i in corpus | recent
            if i in about and about[i]["type"] == "journal" and i not in listed
            and about[i]["display_name"] not in NOT_JOURNALS]


def most(counts: dict[str, float], n: int) -> list[str]:
    return sorted(counts, key=lambda i: (-counts[i], i))[:n]


def drawn(data: dict, journal: str) -> list[str]:
    papers = sorted(work for work, _, s in data["recent"] if current(s) == journal)
    return random.Random(f"{SEED}:{journal}").sample(papers, min(SAMPLED, len(papers)))


def ask_gate() -> None:
    papers6.OUT = measured.OUT = OUT
    llm.UsageState = measured.Usage
    data, listed = frame(), listed_ids()
    corpus, recent = held(data)
    about = sources([i for i in corpus | recent if i])
    others = rest(data, about, set(listed.values()))
    looked = set(most({i: corpus[i] for i in others}, FROM_CORPUS)) | {i for i in others if recent[i] >= FEWEST}
    looked |= {listed[t] for t in SETTLE}
    sample = {j: drawn(data, j) for j in sorted(looked)}
    ids = sorted({w for v in sample.values() for w in v})
    works = issue13.records(ids)
    with ThreadPoolExecutor(measured.AT_ONCE) as pool:
        texts = dict(zip(works, pool.map(issue13.readable_text, works.values())))
    asked = [i for i in ids if texts.get(i)]
    # One deliberate batch, so the per-run stop is lifted to the cumulative one, which stays.
    client = llm.LLMClient(task="scope_gate", max_calls_this_run=llm.cfg("llm.max_calls_total"))
    print(f"{len(looked)} journals, {len(ids)} papers, {len(asked)} with an abstract", flush=True)
    if len(asked) > client.max_calls_total:
        sys.exit("more than the cumulative cap allows; nothing asked")
    title = {i: clean_text(works[i].get("title")) or "(untitled)" for i in works}
    with ThreadPoolExecutor(measured.AT_ONCE) as pool:
        answers = dict(zip(asked, pool.map(
            lambda i: gate.ask(title[i], texts[i], i, client)[0], asked)))
    (OUT / "sampled.json").write_text(json.dumps({
        "seed": SEED, "prompt_version": client.prompt_version, "model": client.model,
        "journals": {j: [{"id": i, "title": title.get(i), "abstract": bool(texts.get(i)),
                          "in": bool(answers.get(i) and answers[i]["a"] and answers[i]["b"])}
                         for i in v] for j, v in sample.items()},
    }, ensure_ascii=False, indent=1), encoding="utf-8")
    print("unusable answers", sum(a is None for a in answers.values()))


def estimate(papers: list[dict], recent: int) -> float:
    """Papers of 26 weeks the gate would let in, from the share it let in."""
    return recent * sum(p["in"] for p in papers) / len(papers) if papers else 0.0


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("step", choices=["match", "count", "gate"])
    {"match": match, "count": count, "gate": ask_gate}[parser.parse_args().step]()


if __name__ == "__main__":
    main()
