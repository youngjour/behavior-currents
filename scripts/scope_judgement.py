"""Does a paper that cites k works of the review belong to its subject? (issue #6)

One calibration, not a routine: 120 papers are read once, by a person who is not
shown k, and the only thing that comes out is the k to cut at. The labels train
nothing.

    uv run python scripts/scope_judgement.py frame     # no calls; reads the #2 census once
    uv run python scripts/scope_judgement.py sample    # draws, fetches, writes the page
    uv run python scripts/scope_judgement.py score ~/Downloads/scope-judgement.json

`sample` writes two files under `runs/scope_judgement/`, which git ignores:
`judge.html`, which holds the abstracts and nothing from which k could be worked
out, and `key.json`, which maps its opaque row ids to k, traditions and clusters.
Only `score` reads the key, and only once every row has a verdict.

The decision rule in `decide` was registered in the issue before any label
existed. It is not to be edited in the light of a result.
"""

from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import math
import random
import re
import sys
import time
from collections import Counter
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

import httpx  # noqa: E402

import scope_volume_survey as survey  # noqa: E402
from pipeline.collectors.base import clean_text, invert_abstract  # noqa: E402
from pipeline.config import openalex_key  # noqa: E402

OUT = ROOT / "runs" / "scope_judgement"
LABELS = ROOT / "runs" / "labels" / "k_calibration.jsonl"
TEMPLATE = Path(__file__).with_name("scope_judgement.html")

SEED = 20261227
QUOTA = {1: 15, 2: 30, 3: 30, 4: 30, 5: 15}  # band 5 is "5 or more"
PREFERRED, FALLBACK = 0.80, 0.70
MIN_TRADITIONS = 30
SAMPLING = "k_band_week_stratified"
NOT_COMPARABLE = "any urban-currents label set: another subject and another question"

VERDICTS = ("in", "out", "unsure")
REASONS = ("not_the_field", "not_our_kind", "cannot_tell")
# The whole of what the page may know about a paper.
SHOWN = ("row", "title", "title_ko", "authors", "year", "venue", "type", "abstract",
         "abstract_ko", "doi")


def band_name(band: int) -> str:
    return "k>=5" if band == 5 else f"k={band}"


def frame() -> None:
    """Every eligible paper with its k, from the stored census of issue #2."""
    survey.STOP = 0  # a response missing from disk raises instead of being fetched
    ledger = survey.Ledger()
    pop = survey.load_population()
    now = survey.current_ids(ledger)
    traditions_of: dict[str, set[str]] = {}
    for w in pop["works"]:
        if now[w["id"]]:
            traditions_of.setdefault(now[w["id"]], set()).update(w["traditions"])
    papers, present4 = [], [set() for _ in range(survey.WEEKS)]
    volume4 = {"all": [0] * survey.WEEKS, "research": [0] * survey.WEEKS}
    for wid, w in survey.stored_census(ledger).items():
        hits = {survey.short(x) for x in w["referenced_works"]} & traditions_of.keys()
        week = (date.fromisoformat(w["publication_date"]) - survey.START).days // 7
        per = Counter(t for h in hits for t in traditions_of[h])
        research = w["type"] in survey.RESEARCH
        if len(hits) >= 4:  # the one cut the tables of #2 do not have
            present4[week] |= {t for t, n in per.items() if n >= 4}
            volume4["all"][week] += 1
            volume4["research"][week] += research
        if hits and research:
            papers.append({"id": wid, "k": len(hits), "week": week, "traditions": per})
    papers.sort(key=lambda p: p["id"])
    settled = survey.WEEKS - survey.LAGGED_WEEKS
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "frame.json").write_text(json.dumps({
        "papers": papers,
        "cut4": {"traditions": survey.spread([len(p) for p in present4[:settled]]),
                 **{n: survey.spread(v[:settled]) for n, v in volume4.items()}},
    }), encoding="utf-8")
    eligible = Counter(min(p["k"], 5) for p in papers)
    print("eligible:", {band_name(b): eligible[b] for b in QUOTA}, "total", len(papers))


def week_quota(n: int, rng: random.Random, weeks: int = survey.WEEKS) -> list[int]:
    """n papers over the weeks as evenly as n allows; the odd ones are spaced
    out from a random start instead of falling on neighbouring weeks."""
    each, extra = divmod(n, weeks)
    quota = [each] * weeks
    start = rng.random()
    for j in range(extra):
        quota[int((j + start) * weeks / extra)] += 1
    return quota


def draw(papers: list[dict], seed: int = SEED) -> list[dict]:
    """The sample in the order it is shown. Same papers and seed, same result."""
    cells: dict[tuple[int, int], list[dict]] = {}
    for p in sorted(papers, key=lambda p: p["id"]):
        cells.setdefault((min(p["k"], 5), p["week"]), []).append(p)
    chosen = []
    for band, n in QUOTA.items():
        rng = random.Random(f"{seed}:band:{band}")
        for week, want in enumerate(week_quota(n, rng)):
            chosen += [p | {"band": band} for p in rng.sample(cells.get((band, week), []), want)]
    rng = random.Random(f"{seed}:order")
    rng.shuffle(chosen)
    tokens = rng.sample(range(16 ** 7, 16 ** 8), len(chosen))
    return [p | {"row": f"{t:x}"} for p, t in zip(chosen, tokens)]


def stored(name: str, fetch) -> dict:
    """A response kept verbatim under raw/, and never asked for twice."""
    target = OUT / "raw" / f"{name}.json.gz"
    if not target.exists():
        body = fetch()
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(gzip.compress(json.dumps(body).encode()))
    return json.loads(gzip.decompress(target.read_bytes()))


def openalex_records(ids: list[str]) -> dict[str, dict]:
    def fetch(batch: list[str]) -> dict:
        r = httpx.get(survey.API, timeout=60, params={
            "filter": f"ids.openalex:{'|'.join(batch)}", "per_page": 100,
            "select": "id,doi,title,publication_year,type,authorships,primary_location,"
                      "abstract_inverted_index",
        }, headers={"Authorization": f"Bearer {openalex_key()}"})
        r.raise_for_status()
        return r.json()

    found = {}
    for i in range(0, len(ids), 100):
        batch = ids[i:i + 100]
        name = "openalex-" + hashlib.sha256("|".join(batch).encode()).hexdigest()[:16]
        for w in stored(name, lambda: fetch(batch))["results"]:
            found[survey.short(w["id"])] = w
    return found


def crossref_abstract(doi: str) -> str | None:
    """Where OpenAlex has none. No contact address is sent, so this is Crossref's
    public pool: one request at a time, and a wait when it says to slow down."""
    def fetch() -> dict:
        for attempt in range(5):
            time.sleep(0.5 if attempt == 0 else 2.0 ** attempt)
            r = httpx.get(f"https://api.crossref.org/works/{doi}", timeout=60, follow_redirects=True)
            if r.status_code != 429:
                break
        if r.status_code == 404:
            return {}
        r.raise_for_status()
        return r.json()

    body = stored("crossref-" + hashlib.sha256(doi.encode()).hexdigest()[:16], fetch)
    return clean_text((body.get("message") or {}).get("abstract"))


def page(rows: list[dict]) -> str:
    """The judging page. Copies only the SHOWN fields, so nothing else a row
    carries can reach the file."""
    data = {"sample": sample_id([r["row"] for r in rows]),
            "rows": [{f: r[f] for f in SHOWN} for r in rows]}
    # "<" escaped so that no title or abstract can close the script element.
    text = json.dumps(data, ensure_ascii=False).replace("<", "\\u003c")
    return TEMPLATE.read_text(encoding="utf-8").replace("__DATA__", text)


def sample_id(row_ids: list[str]) -> str:
    return hashlib.sha256("|".join(row_ids).encode()).hexdigest()[:12]


def translations(row_ids: list[str]) -> dict[str, dict]:
    """Korean titles and abstracts for the judge, from `translate/out-*.json`.

    Made outside this script from row id, title and abstract alone. All or none:
    a page translated in part would be read unevenly.
    """
    found: dict[str, dict] = {}
    for path in sorted((OUT / "translate").glob("out-*.json")):
        found |= json.loads(path.read_text(encoding="utf-8"))
    if found and (lost := set(row_ids) - set(found)):
        sys.exit(f"{len(lost)} rows have no translation; nothing written")
    return found


def sample() -> None:
    papers = json.loads((OUT / "frame.json").read_text(encoding="utf-8"))["papers"]
    chosen = draw(papers)
    records = openalex_records([p["id"] for p in chosen])
    if lost := [p["id"] for p in chosen if p["id"] not in records]:
        sys.exit(f"OpenAlex no longer answers for {lost}; nothing written")
    dois = {i: re.sub(r"^https?://(dx\.)?doi\.org/", "", w["doi"])
            for i, w in records.items() if w.get("doi")}
    abstracts = {i: invert_abstract(w.get("abstract_inverted_index")) for i, w in records.items()}
    source = {i: "openalex" for i, a in abstracts.items() if a}
    gaps = [i for i, a in abstracts.items() if not a and i in dois]
    for i in gaps:
        if text := crossref_abstract(dois[i]):
            abstracts[i], source[i] = text, "crossref"

    pop = survey.load_population()
    cluster_of = {t["id"]: t["cluster"] for t in pop["traditions"]}
    korean = translations([p["row"] for p in chosen])
    rows, key = [], []
    for p in chosen:
        w = records[p["id"]]
        names = [a["author"]["display_name"] for a in w["authorships"]]
        rows.append({
            "row": p["row"], "title": clean_text(w["title"]) or "(untitled)",
            "authors": ", ".join(names[:3]) + (" et al." if len(names) > 3 else ""),
            "year": w["publication_year"], "type": w["type"],
            "venue": survey.source_of(w).get("display_name") or "",
            "title_ko": korean.get(p["row"], {}).get("title_ko", ""),
            "abstract_ko": korean.get(p["row"], {}).get("abstract_ko", ""),
            "abstract": abstracts[p["id"]] or "", "doi": dois.get(p["id"], ""),
        })
        key.append({
            "row": p["row"], "openalex_id": p["id"], "k": p["k"], "band": p["band"],
            "week": p["week"], "traditions": p["traditions"],
            "clusters": sorted({cluster_of[t] for t in p["traditions"]}),
            "abstract_source": source.get(p["id"], "none"),
        })
    eligible = Counter(min(p["k"], 5) for p in papers)
    (OUT / "judge.html").write_text(page(rows), encoding="utf-8", newline="\n")
    key_text = json.dumps({
        "seed": SEED, "sample": sample_id([r["row"] for r in rows]),
        "eligible": {str(b): eligible[b] for b in QUOTA}, "rows": key}, indent=1)
    (OUT / "key.json").write_text(key_text, encoding="utf-8", newline="\n")
    # Counts only: whoever judges may be reading this terminal.
    print("sample", sample_id([r["row"] for r in rows]), "rows", len(rows), "seed", SEED)
    print("key sha256", hashlib.sha256(key_text.encode()).hexdigest())
    print("papers per week", sorted(Counter(p["week"] for p in chosen).items()))
    print("abstracts", dict(Counter(k["abstract_source"] for k in key)))
    print("translated", len(korean))
    print("open", OUT / "judge.html")


def wilson(yes: int, n: int, z: float = 1.959964) -> tuple[float, float]:
    if n == 0:
        return 0.0, 1.0
    p, d = yes / n, 1 + z * z / n
    mid = (p + z * z / (2 * n)) / d
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return max(0.0, mid - half), min(1.0, mid + half)


def decide(counts: dict[int, tuple[int, int]], traditions: dict[int, float]) -> dict:
    """The registered rule. `counts` is band -> (yes, yes + no).

    Read strictly where the issue leaves room, and fixed before any label: a k
    is adopted only when its band is separated from every band next to it.
    """
    def lowest(line: float) -> int | None:
        return next((b for b in sorted(counts)
                     if counts[b][1] and counts[b][0] / counts[b][1] >= line), None)

    ci = {b: wilson(*counts[b]) for b in counts}
    order = sorted(counts)
    unseparated = [(a, b) for a, b in zip(order, order[1:])
                   if ci[a][0] <= ci[b][1] and ci[b][0] <= ci[a][1]]
    first, second = lowest(PREFERRED), lowest(FALLBACK)
    out = {"first": first, "second": second, "unseparated": unseparated, "adopted": None}
    if second is None:
        return out | {"outcome": "no band reaches either line"}
    if first is not None and first != second:
        return out | {"outcome": "the two lines point to different k: the operator decides"}
    note = ("both lines point to the same k: there was nothing to choose" if first is not None
            else "no band reaches 0.80; this k is a gate below the preferred standard")
    stops = []
    if traditions[second] < MIN_TRADITIONS:
        stops.append(f"only {traditions[second]:g} traditions a week, under {MIN_TRADITIONS}")
    if touching := [p for p in unseparated if second in p]:
        stops.append("could not separate " + ", ".join(
            f"{band_name(a)} from {band_name(b)}" for a, b in touching))
    if stops:
        return out | {"outcome": f"{note}; not adopted: " + "; ".join(stops)}
    return out | {"outcome": note, "adopted": second}


def check(export: dict, key: dict) -> None:
    """Refuse anything but a finished pass over this very sample."""
    if export.get("sample") != key["sample"]:
        sys.exit("this export belongs to another sample")
    rows = export["rows"]
    wanted = {r["row"] for r in key["rows"]}
    if set(rows) != wanted:
        sys.exit(f"{len(set(rows) & wanted)} of {len(wanted)} rows judged; "
                 "k stays closed until all are")
    for i, r in rows.items():
        if r["verdict"] not in VERDICTS or (r["verdict"] == "out") != (r.get("reason") in REASONS):
            sys.exit(f"row {i} has no valid verdict")


def score(path: Path) -> None:
    export = json.loads(path.read_text(encoding="utf-8"))
    key = json.loads((OUT / "key.json").read_text(encoding="utf-8"))
    check(export, key)
    rows = [k | export["rows"][k["row"]] for k in key["rows"]]
    breadth = json.loads((survey.OUT / "result.json").read_text(encoding="utf-8"))["breadth"]
    cut4 = json.loads((OUT / "frame.json").read_text(encoding="utf-8"))["cut4"]
    traditions = {int(k): v["present"]["settled"]["p50"] for k, v in breadth.items()}
    traditions[4] = cut4["traditions"]["p50"]

    counts, body = {}, []
    for band in QUOTA:
        mine = [r for r in rows if r["band"] == band]
        n = Counter(r["verdict"] for r in mine)
        why = Counter(r["reason"] for r in mine if r["verdict"] == "out")
        counts[band] = (n["in"], n["in"] + n["out"])
        low, high = wilson(*counts[band])
        rate = f"{n['in'] / counts[band][1]:.3f}" if counts[band][1] else "-"
        times = sorted(r["seconds"] for r in mine)
        body.append([band_name(band), f"{key['eligible'][str(band)]:,}", len(mine), n["in"], n["out"],
                     n["unsure"], rate, f"{low:.3f}-{high:.3f}", *(why[x] for x in REASONS),
                     sum(r["abstract_source"] == "none" for r in mine), f"{times[len(times) // 2]:.0f}"])
    print(survey.table(["band", "eligible", "judged", "yes", "no", "unsure", "yes share",
                        "95% Wilson", *REASONS, "no abstract", "median s"], body))
    names = {t["id"]: t["name"] for t in survey.load_population()["traditions"]}
    for title, field, label in (("cluster", "clusters", str), ("tradition", "traditions", names.get)):
        tally: dict[str, Counter] = {}
        for r in rows:
            for g in r[field]:
                tally.setdefault(label(g), Counter())[r["verdict"]] += 1
        print(survey.table([f"{title} (thin; for reference only)", *VERDICTS],
                           [[g, *(tally[g][v] for v in VERDICTS)] for g in sorted(tally)]))
    result = decide(counts, traditions)
    for line, k in ((PREFERRED, result["first"]), (FALLBACK, result["second"])):
        print(f"line {line:.2f} points to:", band_name(k) if k else "no band")
    print("intervals overlap:", [f"{band_name(a)} / {band_name(b)}" for a, b in result["unseparated"]])
    print("outcome:", result["outcome"], "| adopted k:", result["adopted"])
    print("traditions a week by cut:", traditions)

    # Ids, verdicts and times. No abstract, no title.
    kept = ("row", "openalex_id", "k", "band", "week", "abstract_source", "verdict", "reason",
            "seconds", "seconds_wall", "at")
    LABELS.write_text("".join(json.dumps(
        {f: r.get(f) for f in kept} | {"sampling": SAMPLING, "seed": key["seed"],
                                       "not_comparable_with": NOT_COMPARABLE},
        sort_keys=True) + "\n" for r in rows), encoding="utf-8", newline="\n")
    print("wrote", LABELS)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    steps = parser.add_subparsers(dest="step", required=True)
    steps.add_parser("frame")
    steps.add_parser("sample")
    steps.add_parser("score").add_argument("export", type=Path)
    args = parser.parse_args()
    if args.step == "score":
        score(args.export)
    else:
        {"frame": frame, "sample": sample}[args.step]()


if __name__ == "__main__":
    main()
