"""The journals this service reads: the operator's list, matched, and what it lacks (issue #18).

    uv run python scripts/journal_whitelist.py match   # the list's rows to OpenAlex sources
    uv run python scripts/journal_whitelist.py count   # what the list keeps, against the predictions
    uv run python scripts/journal_whitelist.py gate    # asks the scope gate about a sample a journal
    uv run python scripts/journal_whitelist.py page    # the journals the list lacks, to be judged
    uv run python scripts/journal_whitelist.py build   # the whitelist, from the operator's answers
    uv run python scripts/journal_whitelist.py all     # asks the gate about every paper of 26 weeks
    uv run python scripts/journal_whitelist.py tally   # the counts of docs/journal-whitelist.md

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
import math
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
CORPUS = ROOT / "vocab" / "sources" / "journals.review_corpus.yaml"
ALIASES = ROOT / "vocab" / "sources" / "venue_aliases.yaml"
WHITELIST = ROOT / "vocab" / "sources" / "journals.whitelist.yaml"
LABELS = ROOT / "runs" / "labels" / "journal_whitelist.jsonl"
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

import httpx  # noqa: E402
import yaml  # noqa: E402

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
FROM_CORPUS, FROM_RECENT = 150, 30  # how many (a) and (b) each bring, before overlaps
TITLES = 5
ALIVE = 2025  # a journal with nothing since is one this service cannot read
SETTLED = issue13.SETTLED
# Rows whose title is no title OpenAlex records. Each was looked up and read.
BY_HAND = {
    "Journal of Urbanism": "S59829311",  # recorded with its subtitle
    "TeMA Journal of Land Use, Mobility and Environment": "S2765024721",  # recorded as "TeMA"
    "ISPRS Archives (International Archives of the Photogrammetry, Remote Sensing and Spatial "
    "Information Sciences)": "S2737215817",
}
# Earlier titles, or second ids, of a journal that `venue_aliases.yaml` does not
# hold yet. `issn_l` does not join these: a new title is given a new ISSN. Kept
# here because that file also feeds counts of the running pipeline.
MORE_FORMER = {
    "S5352200": "S4210204712",  # Environment and Planning C: Government and Policy
    "S25756285": "S159637997",  # Transportation Research Part A: General
    "S182208834": "S159637997",  # Transportation Research, before the parts
    "S4210212820": "S10201666",  # Health Education Quarterly
    "S4210188596": "S106822843",  # Social Science & Medicine (1967)
    "S2764939010": "S2737215817",  # ISPRS Archives, second id
    "S16273689": "S104597489",  # Landscape and Planning
    "S90493266": "S104597489",  # Urban Ecology, merged into Landscape and Urban Planning
    "S142973085": "S4210216782",  # Journal of Housing for the Elderly
    "S4210210174": "S189706386",  # Cartography and Geographic Information Systems
    "S4210179682": "S32670438",  # Urban Affairs Quarterly
    "S4210194109": "S4210178838",  # Journal of Transportation Engineering, now Part A: Systems
    "S35412551": "S4210235286",  # Physical Review E, print ISSN changed
    "S4210224030": "S4210235286",  # Physical Review E, under its longer first title
}
FORMER = MORE_FORMER | {p["previous"]: p["current"] for p in
                        yaml.safe_load(ALIASES.read_text(encoding="utf-8"))["pairs"]}
# The operator's second decision: no journal devoted to aging is added.
AGING = re.compile(r"geront|ag(e)?ing\b|geriat|elderly|dementia", re.I)
# The operator's fourth decision: these are in, and the gate has to deal with them.
MEGA = {"Sustainability", "PLoS ONE", "Scientific Reports", "Buildings", "Land",
        "ISPRS International Journal of Geo-Information"}
MEGA_FAMILIES = re.compile(r"(Frontiers in|BMC) ")
# Typed "journal" by OpenAlex, but proceedings or a series of working papers.
NOT_JOURNALS = {"Transportation research procedia", "Procedia Computer Science",
                "Arbeitsberichte Verkehrs- und Raumplanung"}
LABEL_NAMES = {"scie", "ssci", "ahci", "scopus"}  # the only lists that count as an index label (#21)
PUBLISHERS = {"ACS": "American Chemical Society", "BMC": "BioMed Central"}  # as OpenAlex spells them
PARTS = "Transportation Research Part A-F"
# Rows the operator has to confirm. Counted both ways until then; none is removed here.
SETTLE = [
    "Transportation Research Part B: Methodological",
    "Transportation Research Part E: Logistics and Transportation Review",
    "ISPRS Archives (International Archives of the Photogrammetry, Remote Sensing and Spatial "
    "Information Sciences)",
    "Journal of Architectural and Planning Research",
]
WHY = dict(zip(SETTLE, [
    "One of the six journals in your row \"Transportation Research Part A-F\". This part is about "
    "methods. Proposed: out.",
    "One of the six journals in your row \"Transportation Research Part A-F\". This part is about "
    "logistics. Proposed: out.",
    "Conference proceedings, not a journal. Proposed: out, as for the other conferences.",
    "Your list marks it as discontinued, so no new papers can come from it. Proposed: out.",
]))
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


def corpus_journals() -> dict[str, dict]:
    """The review's own list, earlier titles joined to the present one first."""
    out: dict[str, dict] = {}
    for x in yaml.load(CORPUS.read_text(encoding="utf-8"), getattr(yaml, "CSafeLoader", yaml.SafeLoader))["sources"]:
        e = out.setdefault(current(x["id"]), {"works": 0, "since": 0.0, "last": 0, "issn": set(), "parts": []})
        e["works"] += x["included_works"]
        e["since"] += x["included_works"] * (x["share_since_2015"] or 0)
        e["last"] = max(e["last"], x["last_year"] or 0)
        e["issn"] |= set(x["issn"])
        e["parts"].append((x["id"], x["name"], x["included_works"]))
    for e in out.values():
        e["since"] = round(e["since"] / e["works"], 2)
    return out


def index_source(source: dict) -> str:
    """Where the index label of an added journal stands: `none` or `checked_no_label`.

    `none` is "not measured": the record in hand does not say which lists the journal
    is on. `checked_no_label` is "measured, and no label came of it": the lists were
    read, and none is SCIE, SSCI, AHCI or Scopus. It does not say that the journal is
    in none of the four. A list that is one of them stops the build, because neither
    value would then be true.
    """
    lists = source.get("listed_in")
    if lists is None:
        return "none"
    label = [name for name in lists if LABEL_NAMES & set(re.split(r"\W+", name.lower()))]
    if label:
        sys.exit(f"{source['display_name']} has an index label to record: {label}")
    return "checked_no_label"


def is_mega(source: dict) -> bool:
    name = source["display_name"]
    return not AGING.search(name) and (name in MEGA or bool(MEGA_FAMILIES.match(name)))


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


def rest(about: dict[str, dict], listed: set[str]) -> list[str]:
    """Journals still to be judged: not on the list, not decided already, not
    ended, and a journal at all."""
    return [i for i, s in about.items()
            if s["type"] == "journal" and i not in listed and not is_mega(s)
            and not AGING.search(s["display_name"]) and s["display_name"] not in NOT_JOURNALS
            and (s["last_publication_year"] or 0) >= ALIVE]


def most(counts: dict[str, float], n: int) -> list[str]:
    return sorted(counts, key=lambda i: (-counts[i], i))[:n]


def drawn(data: dict, journal: str) -> list[str]:
    papers = sorted(work for work, _, s in data["recent"] if current(s) == journal)
    return random.Random(f"{SEED}:{journal}").sample(papers, min(SAMPLED, len(papers)))


def ask_gate() -> None:
    papers6.OUT = measured.OUT = OUT
    llm.UsageState = measured.Usage
    data, listed = frame(), listed_ids()
    _, recent = held(data)
    works = corpus_journals()
    about = sources([i for i in works | recent if i])
    others = rest(about, set(listed.values()))
    looked = set(most({i: works[i]["works"] for i in others if i in works}, FROM_CORPUS))
    looked |= {i for i, s in about.items() if recent[i] >= FEWEST and s["type"] == "journal"}
    looked |= {listed[t] for t in SETTLE}
    sample = {j: drawn(data, j) for j in sorted(looked)}
    ids = sorted({w for v in sample.values() for w in v})
    works = issue13.records(ids)
    # One after another: where OpenAlex has no abstract this asks Crossref's public pool.
    texts = {i: issue13.readable_text(w) for i, w in works.items()}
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


def order(entries: list[dict]) -> list[dict]:
    """The operator's own rows first, then by works in the corpus. Impact plays no part."""
    own = [e for e in entries if e["settle"]]
    return own + sorted((e for e in entries if not e["settle"]),
                        key=lambda e: (-e["corpus"], -e["estimate"], e["name"]))


def reference(s: dict) -> str:
    stats, lists = s["summary_stats"] or {}, set(s["listed_in"] or [])
    norway = next((n for n in "21" if f"norway-{n}" in lists), None)
    return "; ".join([
        f"CWTS core list: {'yes' if 'cwts-core' in lists else 'no'}",
        f"Norwegian register: {'level ' + norway if norway else 'not listed'}",
        f"2-year mean citedness {stats.get('2yr_mean_citedness') or 0:.1f}",
        "Scopus: not checked", f"h-index {stats.get('h_index')}", f"{s['works_count']:,} works in all"])


def interval(sampled: int, passed: int, population: int) -> tuple[int, int]:
    """The 95% interval for how many of `population` pass, exact for a draw
    without replacement: every total that would not make this sample a surprise."""
    if sampled >= population:
        return passed, passed
    draws = math.comb(population, sampled)

    def chance(total: int, low: int, high: int) -> float:
        return sum(math.comb(total, x) * math.comb(population - total, sampled - x)
                   for x in range(low, high + 1)) / draws

    fits = [t for t in range(passed, population - (sampled - passed) + 1)
            if chance(t, passed, sampled) > 0.025 and chance(t, 0, passed) > 0.025]
    return fits[0], fits[-1]


def passing(papers: list[dict], recent: int) -> str:
    """How the page puts it. Papers without an abstract are named, or a publisher
    that withholds them would read as a journal nothing of which is in scope."""
    n, unread = sum(p["in"] for p in papers), sum(not p["abstract"] for p in papers)
    if len(papers) < recent:
        low, high = interval(len(papers), n, recent)
        said = (f"estimated {round(estimate(papers, recent))} (95% interval {low} to {high}), "
                f"from {n} of {len(papers)} drawn")
    else:
        said = f"{n} (all counted)"
    return said + (f"; {unread} have no abstract to read" if unread else "")


def candidates() -> tuple[list[dict], dict]:
    """What the page shows, and how the candidates came about."""
    data, listed, works = frame(), listed_ids(), corpus_journals()
    asked = json.loads((OUT / "sampled.json").read_text(encoding="utf-8"))["journals"]
    _, recent = held(data)
    about = sources([i for i in works | recent if i])
    about |= sources([i for i in listed.values() if i not in about])
    others = set(rest(about, set(listed.values())))
    a = most({i: works[i]["works"] for i in others if i in works}, FROM_CORPUS)
    guess = {i: estimate(v, recent[i]) for i, v in asked.items() if i not in listed.values()}
    top = most(guess, FROM_RECENT)
    b = [i for i in top if i in others]
    title_of = {listed[t]: t for t in SETTLE}
    entries = []
    for i in dict.fromkeys([*title_of, *a, *b]):
        s, papers, held_ = about[i], asked[i], works.get(i, {"works": 0, "since": None, "last": None})
        passed = [p for p in papers if p["in"]]
        unread = [p for p in papers if not p["abstract"]]
        rng = random.Random(f"{SEED}:titles:{i}")
        shown = rng.sample(passed, min(TITLES, len(passed)))
        shown += rng.sample(unread, min(TITLES - len(shown), len(unread)))
        entries.append({
            "id": i, "name": title_of.get(i, s["display_name"]), "settle": i in title_of,
            "who": " · ".join(x for x in (s["host_organization_name"], f"ISSN {s['issn_l']}", s["type"]) if x),
            "corpus": held_["works"], "since": held_["since"], "recent": recent[i],
            "estimate": estimate(papers, recent[i]), "sampled": len(papers), "passed": len(passed),
            "unread": len(unread), "passing": passing(papers, recent[i]),
            "from": [n for n, ids in (("a", a), ("b", b)) if i in ids],
            "titles": [{"id": p["id"], "text": p["title"],
                        "venue": "" if p["abstract"] else "no abstract, so the gate has not read it"} for p in shown],
            "reference": reference(s)})
    mega = [i for i in dict.fromkeys(most({i: works[i]["works"] for i in works if i in about and is_mega(about[i])}, FROM_CORPUS) + top)
            if is_mega(about[i]) and (i in top or works[i]["works"] >= works[a[-1]]["works"])]
    facts = {"a": len(a), "b": len(b), "both": len(set(a) & set(b)), "last_a": works[a[-1]]["works"],
             "last_b": round(guess[top[-1]], 1),
             "mega": [(i, about[i]["display_name"], works.get(i, {}).get("works", 0), recent[i]) for i in mega]}
    return order(entries), facts


def page() -> None:
    papers6.OUT = OUT
    entries, facts = candidates()
    path = OUT / "korean.json"  # {work id or journal id: Korean}; made outside this script
    korean = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    of = {i: t for t, i in listed_ids().items()}
    texts = {}
    for e in entries:
        e["why"] = WHY.get(of.get(e["id"]), "")
        for key, text in [(e["id"], e["why"]), *((t["id"], t["text"]) for t in e["titles"])]:
            if text:
                texts[key] = text
        e["why_ko"] = korean.get(e["id"], "")
        for t in e["titles"]:
            t["ko"] = korean.get(t["id"], "")
    left = {k: v for k, v in texts.items() if k not in korean}
    (OUT / "to_translate.json").write_text(json.dumps(left, ensure_ascii=False, indent=0), encoding="utf-8")
    (OUT / "candidates.json").write_text(json.dumps(entries, ensure_ascii=False, indent=1), encoding="utf-8")
    shown = [[e["id"], [t["id"] for t in e["titles"]]] for e in entries]
    drop = {"estimate", "sampled", "passed", "unread", "from"}
    blob = json.dumps({"sample": measured.digest(json.dumps(shown))[:12],
                       "rows": [{k: v for k, v in e.items() if k not in drop} for e in entries]},
                      ensure_ascii=False).replace("<", "\\u003c")
    (OUT / "judge.html").write_text(TEMPLATE.read_text(encoding="utf-8").replace("__DATA__", blob),
                                    encoding="utf-8", newline="\n")
    print(facts, "| shown", len(entries), "of them on the list", sum(e["settle"] for e in entries),
          "| titles", sum(len(e["titles"]) for e in entries), "untranslated", len(left))
    print("open", OUT / "judge.html")


def verdicts() -> tuple[list[dict], dict[str, dict]]:
    """The rows as they were shown, and the operator's answer to each."""
    entries = json.loads((OUT / "candidates.json").read_text(encoding="utf-8"))
    given = json.loads((OUT / "journal-whitelist.json").read_text(encoding="utf-8"))
    shown = [[e["id"], [t["id"] for t in e["titles"]]] for e in entries]
    if given["sample"] != measured.digest(json.dumps(shown))[:12]:
        sys.exit("the answers belong to another page")
    if set(given["rows"]) != {e["id"] for e in entries}:
        sys.exit("some rows have no answer")
    return entries, given["rows"]


def build() -> None:
    """Write the whitelist and the record of the judgement. Asks nothing."""
    papers6.OUT = OUT
    entries, given = verdicts()
    _, facts = candidates()
    works, listed = corpus_journals(), titles(rows(LIST.read_text(encoding="utf-8")))
    ids = listed_ids()
    kept: dict[str, dict] = {}
    for t in listed:
        i = ids[t["title"]]
        if given.get(i, {}).get("verdict") != "out":
            kept[i] = {"from": "operator_list", "index": t["index"], "index_source": "jcr_notion"}
    for i, *_ in facts["mega"]:
        kept.setdefault(i, {"from": "operator_decision", "index": None})
    for e in entries:
        if not e["settle"] and given[e["id"]]["verdict"] == "in":
            kept[e["id"]] = {"from": "review_corpus" if "a" in e["from"] else "recent_papers",
                             "index": None}
    about = sources(list(kept))
    for i, k in kept.items():
        if k["from"] != "operator_list":  # the operator's own labels are never overwritten
            k["index_source"] = index_source(about[i])
    journals = [{
        "id": i, "name": about[i]["display_name"], "issn_l": about[i]["issn_l"], "issn": about[i]["issn"],
        "former_ids": sorted(old for old, new in FORMER.items() if new == i),
        "publisher": about[i]["host_organization_name"], **k, "wos_index": None,
        "megajournal": is_mega(about[i]), "corpus_works": works.get(i, {"works": 0})["works"],
    } for i, k in kept.items()]
    journals.sort(key=lambda j: (-j["corpus_works"], j["name"]))
    out = [{"id": e["id"], "name": e["name"], "from": "operator_list" if e["settle"] else
            "review_corpus" if "a" in e["from"] else "recent_papers"}
           for e in entries if given[e["id"]]["verdict"] == "out"]
    head = ("# Journals this service reads (issue #18). Written by `scripts/journal_whitelist.py build`.\n"
            "# The quality test is the operator's judgement of each journal. No indexing standard was\n"
            "# applied. `index_source` says where `index` comes from:\n"
            "#   jcr_notion        the label the operator's own list gives, from the JCR\n"
            "#   checked_no_label  checked, and no SCIE, SSCI, AHCI or Scopus label was obtained;\n"
            "#                     this does not mean that the journal is not indexed\n"
            "#   none              not checked\n"
            "# `wos_index` stays empty until it can be read from the source.\n"
            "# A paper also has to pass the scope gate. Nothing in the pipeline reads this file yet.\n")
    WHITELIST.write_text(head + yaml.safe_dump({"journals": journals, "judged_out": out}, sort_keys=False,
                                               allow_unicode=True, width=120), encoding="utf-8", newline="\n")
    with LABELS.open("w", encoding="utf-8", newline="\n") as f:
        for e in entries:
            g = given[e["id"]]
            f.write(json.dumps({"openalex_source": e["id"], "name": e["name"], "verdict": g["verdict"],
                                "at": g["at"], "seconds": g["seconds"], "seconds_wall": g["seconds_wall"]},
                               ensure_ascii=False, sort_keys=True) + "\n")
    print(len(journals), "journals", dict(Counter(j["from"] for j in journals)), "| judged out", len(out),
          "| megajournals", sum(j["megajournal"] for j in journals))


def whitelist() -> list[dict]:
    return yaml.safe_load(WHITELIST.read_text(encoding="utf-8"))["journals"]


def ask_all(at_most: int) -> None:
    """Every paper of 26 weeks in a journal of the whitelist or of the operator's
    own list, put to the gate. Answers already given come from the cache."""
    papers6.OUT = measured.OUT = OUT
    llm.UsageState = measured.Usage
    keep = {j["id"] for j in whitelist()} | set(listed_ids().values())
    ids = sorted({w for w, _, s in frame()["recent"] if current(s) in keep})
    found = issue13.records(ids)
    texts = {}
    for n, (i, w) in enumerate(found.items()):  # Crossref is asked one at a time
        texts[i] = issue13.readable_text(w)
        if n % 500 == 0:
            print("read", n, "of", len(found), flush=True)
    asked = [i for i in ids if texts.get(i)]
    # The operator allowed this one run to go past the cumulative call cap. The
    # configuration keeps its value, and the cap on spend stays as it is.
    client = llm.LLMClient(task="scope_gate", max_calls_this_run=at_most, max_calls_total=at_most)
    print(f"{len(keep)} journals, {len(ids)} papers, {len(asked)} with an abstract", flush=True)
    title = {i: clean_text(found[i].get("title")) or "(untitled)" for i in found}
    with ThreadPoolExecutor(measured.AT_ONCE) as pool:
        answers = dict(zip(asked, pool.map(lambda i: gate.ask(title[i], texts[i], i, client)[0], asked)))
    (OUT / "all.json").write_text(json.dumps({
        "prompt_version": client.prompt_version, "model": client.model,
        "papers": {i: {"title": title.get(i), "abstract": bool(texts.get(i)), "answered": answers.get(i) is not None,
                       "in": bool(answers.get(i) and answers[i]["a"] and answers[i]["b"])} for i in ids},
    }, ensure_ascii=False, indent=1), encoding="utf-8")
    print("no record", len(ids) - len(found), "| unusable answers", sum(a is None for a in answers.values()))


def lists_compared() -> dict[str, set[str]]:
    """The lists every count is given for."""
    chosen = whitelist()
    ids, mega = {j["id"] for j in chosen}, {j["id"] for j in chosen if j["megajournal"]}
    own = {j["id"] for j in chosen if j["from"] == "operator_list"}
    return {"the operator's list as written": set(listed_ids().values()),
            "the same without the four rows judged out": own,
            "with the additions, without megajournals": ids - mega,
            "with the additions and the megajournals": ids}


def tally() -> None:
    """Every number of the report, from what is stored. Asks nothing."""
    papers6.OUT = OUT
    done = json.loads((OUT / "all.json").read_text(encoding="utf-8"))["papers"]
    data = frame()
    cites = {r["id"]: r["k"] for r in traditions7.load_frame()}
    about = {i: s["display_name"] for i, s in sources([j["id"] for j in whitelist()]).items()}
    house = {j["id"]: j["publisher"] for j in whitelist()}
    papers = []
    for week in range(survey.WEEKS):  # a paper deposited twice in a week counts once, as in #13
        papers += issue13.once_each([
            {"id": w, "week": week, "journal": current(s), "k": cites[w], **done[w], "title": done[w]["title"] or ""}
            for w, n, s in data["recent"] if n == week and w in done])
    parts = issue13.split(issue13.load())
    where = {w: current(s) for w, _, s in data["recent"]}
    kept_in = {}
    for name, keep in lists_compared().items():
        mine = [p for p in papers if p["journal"] in keep]
        passed = kept_in[name] = [p for p in mine if p["in"]]
        series = [sum(p["week"] == n for p in passed) for n in range(survey.WEEKS)]
        week = [p for p in parts["in"] if where.get(p["id"]) in keep]
        unread = sum(where.get(p["id"]) in keep for p in parts["unread"])
        print(f"\n## {name}: {len(keep)} journals\n"
              f"that week {len(week)} of {len(parts['in'])}; without an abstract {unread} of {len(parts['unread'])}\n"
              f"26 weeks: {len(mine)} papers, {sum(not p['abstract'] for p in mine)} without an abstract, "
              f"{len(passed)} pass; median of {SETTLED} weeks {statistics.median(series[:SETTLED])}, "
              f"range {min(series[:SETTLED])} to {max(series[:SETTLED])}; weeks {series}\n"
              f"k of those that pass: {sorted(Counter(min(p['k'], 10) for p in passed).items())} (10 is 10 or more), "
              f"median {statistics.median(p['k'] for p in passed)}")
        for i, why in PREDICTED.items():
            if where.get(i) in keep:
                print("   suspect back in:", i, why, "|", about.get(where[i]))
    for name in list(lists_compared())[2:]:
        passed = kept_in[name]
        week_of = {p["id"] for p in parts["in"]}
        for label, some in (("26 weeks", passed), ("that week", [p for p in passed if p["id"] in week_of])):
            n = Counter(p["journal"] for p in some)
            print(f"\n## top 20, {label}, {name}: {len(some)} papers in {len(n)} journals; "
                  f"top 1 {n.most_common(1)[0][1] / len(some):.0%}, top 5 {sum(c for _, c in n.most_common(5)) / len(some):.0%}")
            for i, c in n.most_common(20):
                print(f"{c:4} {c / len(some):5.1%}  median k {statistics.median(p['k'] for p in some if p['journal'] == i):g}  {about[i]}")
            print("publishers", [(h, c, f"{c / len(some):.0%}") for h, c in Counter(house[p["journal"]] for p in some).most_common(6)])
        most_ = [max(Counter(p["journal"] for p in passed if p["week"] == n).values()) for n in range(SETTLED)]
        share = [m / sum(p["week"] == n for p in passed) for n, m in enumerate(most_)]
        print(f"largest journal of a week: median {statistics.median(most_)} papers and {statistics.median(share):.0%}, at most {max(share):.0%}")
    asked = json.loads((OUT / "sampled.json").read_text(encoding="utf-8"))["journals"]
    held_, right, total = held(data)[1], 0, 0
    for i in {j["id"] for j in whitelist()}:
        if i in asked and held_[i] > len(asked[i]):
            low, high = interval(len(asked[i]), sum(p["in"] for p in asked[i]), held_[i])
            true = sum(done[w]["in"] for w, _, s in data["recent"] if current(s) == i)
            total, right = total + 1, right + (low <= true <= high)
    print(f"\nestimates shown on the page: the count is inside the 95% interval for {right} of {total} journals")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("step", choices=["match", "count", "gate", "page", "build", "all", "tally"])
    parser.add_argument("--at-most", type=int, default=2500, help="cumulative calls `all` may reach")
    args = parser.parse_args()
    {"match": match, "count": count, "gate": ask_gate, "page": page, "build": build, "tally": tally,
     "all": lambda: ask_all(args.at_most)}[args.step]()


if __name__ == "__main__":
    main()
