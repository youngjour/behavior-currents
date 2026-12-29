"""Which papers the operator would run, and in their own words why (issue #30).

    uv run python scripts/quality_reasons.py sample    # draws 80, seals 40, says what to translate
    uv run python scripts/quality_reasons.py page      # writes the page, once translated
    uv run python scripts/quality_reasons.py score <export.json>

This collects the material for a criterion. It does not make one, and nothing here
measures agreement: no share of "must" would be a success or a failure.

The 80 papers are split 40 / 40. The page holds the first half only. Of the sealed
half nothing is written but its ids, no step here prints or translates it, and
`runs/labels/quality_seal.json` keeps a hash of it.

Abstracts and translations stay under `runs/quality_reasons/`, which git ignores.
"""

from __future__ import annotations

import argparse
import json
import random
import statistics
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

import journal_whitelist as listed18  # noqa: E402
import missing_abstracts as found24  # noqa: E402
import one_issue as issue13  # noqa: E402
import record_hygiene as hygiene25  # noqa: E402
import scope_gate as measured  # noqa: E402
import scope_judgement as papers6  # noqa: E402
import scope_volume_survey as survey  # noqa: E402
import tradition_scope as traditions7  # noqa: E402
from pipeline import record_rules as rules  # noqa: E402

OUT = ROOT / "runs" / "quality_reasons"
LABELS = ROOT / "runs" / "labels" / "quality_reasons.jsonl"
SEAL = ROOT / "runs" / "labels" / "quality_seal.json"
TEMPLATE = Path(__file__).with_name("quality_reasons.html")

SEED = 20270103
EACH = 40
HALVES = ("judged", "sealed")
VERDICTS = ("must", "may", "no")
SHUFFLES = 10_000
# All that reaches the page. The venue is there by the operator's decision; no
# other measure of a journal or a paper is.
SHOWN = ("row", "title", "title_ko", "abstract", "abstract_ko", "authors", "year", "venue", "type", "doi")


# ---- the population and the draw --------------------------------------------


def population() -> dict[str, dict]:
    """The papers of 26 weeks that pass the gate and the whitelist, with those whose
    abstract #24 recovered and without those question C of #25 takes out."""
    papers = found24.frame()
    _, passed, _ = hygiene25.populations()
    answers = json.loads((found24.OUT / "gate.json").read_text(encoding="utf-8"))
    kinds = json.loads((hygiene25.OUT / "kinds.json").read_text(encoding="utf-8"))["answers"]
    recovered = [i for i, a in answers.items() if found24.passes(a)]
    kept = [i for i in passed if kinds[i]["kind"] not in hygiene25.KINDS]
    print(f"population: {len(passed)} + {len(recovered)} recovered (#24) - {len(passed) - len(kept)} "
          f"taken out (#25) = {len(kept) + len(recovered)}")
    return {i: papers[i] for i in [*kept, *recovered]}


def seen_before() -> dict[str, set[str]]:
    rows = traditions7.load_frame()
    judged = {r["id"] for r in traditions7.judged_papers(rows)}
    gate = json.loads((measured.OUT / "key.json").read_text(encoding="utf-8"))["rows"]
    return {"#6, judged": judged, "#7, titles shown": measured.seen_before(rows) - judged,
            "#9, judged": {r["id"] for r in gate},
            "#13, passed that week": {p["id"] for p in issue13.split(issue13.load())["in"]}}


def titles_shown_in_18() -> set[str]:
    """Shown beside a journal, five a journal. Counted, not left out: see the document."""
    text = (listed18.OUT / "judge.html").read_text(encoding="utf-8")
    data = json.loads(text.split('type="application/json">')[1].split("</script>")[0])
    return {t["id"] for e in data["rows"] for t in e.get("titles") or []}


def draw(weeks: dict[str, int], seed: int = SEED) -> list[dict]:
    """80 papers in the order shown, halves marked. A week too thin to give its
    share gives none, and the others share it."""
    pools: dict[int, list[str]] = {}
    for i in sorted(weeks):
        pools.setdefault(weeks[i], []).append(i)
    most = -(-2 * EACH // survey.WEEKS)
    open_weeks = sorted(w for w, p in pools.items() if len(p) >= most)
    rng = random.Random(f"{seed}:quota")
    total = papers6.week_quota(2 * EACH, rng, len(open_weeks))
    first = papers6.week_quota(EACH, rng, len(open_weeks))
    out = []
    for w, n, a in zip(open_weeks, total, first):
        got = random.Random(f"{seed}:week:{w}").sample(pools[w], n)
        out += [{"id": i, "week": w, "part": HALVES[k >= a]} for k, i in enumerate(got)]
    rng = random.Random(f"{seed}:order")
    rng.shuffle(out)
    for p, t in zip(out, rng.sample(range(16 ** 7, 16 ** 8), len(out))):
        p["row"] = f"{t:x}"
    return out


def abstract(paper: dict, work: dict) -> str:
    """The text the gate read: OpenAlex, then Crossref, then Europe PMC (#24)."""
    papers6.OUT = listed18.OUT  # its stored responses
    text = issue13.readable_text(work)
    if not text:
        text = next((p["text"]["epmc"] for p in found24.load() if p["id"] == paper["id"]), "")
    if not found24.readable(text):
        sys.exit(f"no abstract for {paper['id']}; nothing written")
    return text


def card(row: dict, paper: dict, work: dict) -> dict:
    return {"row": row["row"], "title": rules.clean_title(hygiene25.record(work).title) or "(untitled)",
            "abstract": abstract(paper, work), "venue": paper["journal"],
            "authors": [a["author"].get("display_name") or "" for a in work.get("authorships") or []][:3],
            "more_authors": len(work.get("authorships") or []) > 3,
            "year": (work.get("publication_date") or "")[:4], "type": work["type"], "doi": work.get("doi") or ""}


def sample() -> None:
    papers = population()
    seen = seen_before()
    for name, ids in seen.items():
        print("seen in", name, len(ids & set(papers)))
    left = {i: p for i, p in papers.items() if i not in set().union(*seen.values())}
    thin = {w: n for w, n in Counter(p["week"] for p in left.values()).items() if n < 4}
    print("left out", len(papers) - len(left), "| drawn from", len(left), "| weeks too thin", thin,
          "| title shown in #18", len(titles_shown_in_18() & set(left)))
    rows = draw({i: p["week"] for i, p in left.items()})
    OUT.mkdir(parents=True, exist_ok=True)
    key = OUT / "key.json"
    if key.exists() and json.loads(key.read_text(encoding="utf-8"))["rows"] != rows:
        sys.exit("the draw no longer gives the sample already written; nothing changed")
    sealed = [r["id"] for r in rows if r["part"] == "sealed"]
    if SEAL.exists():
        if json.loads(SEAL.read_text(encoding="utf-8"))["sealed_ids_sha256"] != measured.ids_hash(sealed):
            sys.exit("these are not the papers that were sealed; nothing changed")
    else:
        SEAL.write_text(json.dumps({
            "at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "seed": SEED,
            "population": len(papers), "drawn_from": len(left), "sealed": len(sealed),
            "sealed_ids_sha256": measured.ids_hash(sealed)}, indent=1) + "\n", encoding="utf-8", newline="\n")
    key.write_text(json.dumps({"seed": SEED, "rows": rows}), encoding="utf-8")
    works = hygiene25.fetch()
    cards = [card(r, left[r["id"]], works[r["id"]]) for r in rows if r["part"] == "judged"]
    (OUT / "papers.json").write_text(json.dumps(cards, ensure_ascii=False, indent=1), encoding="utf-8")
    # Counts only: what the 40 are made of is reported after they are judged.
    print("seed", SEED, dict(Counter(r["part"] for r in rows)), "| a week",
          sorted(Counter(Counter(r["week"] for r in rows).values()).items()))
    print("sealed ids sha256", measured.ids_hash(sealed))


# ---- the page ---------------------------------------------------------------


def sample_id(cards: list[dict]) -> str:
    return measured.digest("|".join(c["row"] for c in cards))[:12]


def render(cards: list[dict], korean: dict) -> str:
    """`korean` is made outside this script: {row: {title_ko, abstract_ko}, "labels": {verdict: ...}}."""
    rows = []
    for c in cards:
        ko = korean.get(c["row"], {})
        if not ko.get("title_ko") or not ko.get("abstract_ko"):
            sys.exit(f"{c['row']} has no translation; nothing written")
        authors = ", ".join(c["authors"]) + (" et al." if c["more_authors"] else "")
        rows.append({f: ({**c, **ko, "authors": authors})[f] for f in SHOWN})
    data = {"sample": sample_id(cards), "labels": korean["labels"], "rows": rows}
    text = json.dumps(data, ensure_ascii=False).replace("<", "\\u003c")
    return TEMPLATE.read_text(encoding="utf-8").replace("__DATA__", text)


def load_cards() -> list[dict]:
    return json.loads((OUT / "papers.json").read_text(encoding="utf-8"))


def page() -> None:
    korean = json.loads((OUT / "korean.json").read_text(encoding="utf-8"))
    (OUT / "judge.html").write_text(render(load_cards(), korean), encoding="utf-8", newline="\n")
    print("open", OUT / "judge.html")


# ---- after the judging ------------------------------------------------------


def check(export: dict, cards: list[dict]) -> None:
    if export.get("sample") != sample_id(cards):
        sys.exit("this export belongs to another sample")
    rows, wanted = export["rows"], {c["row"] for c in cards}
    if set(rows) != wanted:
        sys.exit(f"{len(set(rows) & wanted)} of {len(wanted)} papers judged")
    if bad := [i for i, r in rows.items() if r.get("verdict") not in VERDICTS or not (r.get("reason") or "").strip()]:
        sys.exit(f"no verdict or no reason in {bad}")


def guessed(rows: list[dict], own: bool) -> float:
    """How many verdicts the journal's most common verdict gets right. `own` counts the
    paper itself, which makes every journal with one paper right. Without it, the guess
    comes from the journal's other papers. A tie is worth its share."""
    by: dict[str, Counter] = {}
    for r in rows:
        by.setdefault(r["venue"], Counter())[r["verdict"]] += 1
    right = 0.0
    for r in rows:
        votes = by[r["venue"]] if own else by[r["venue"]] - Counter([r["verdict"]])
        top = [v for v, n in votes.items() if n == max(votes.values())]
        right += (r["verdict"] in top) / len(top) if top else 0
    return right


def by_chance(rows: list[dict], seed: int = SEED) -> tuple[float, float]:
    """(mean of `guessed` with the verdicts dealt out at random over the same papers,
    share of those deals at least as good as the real one)."""
    rng, verdicts, real = random.Random(f"{seed}:shuffle"), [r["verdict"] for r in rows], guessed(rows, True)
    deals = []
    for _ in range(SHUFFLES):
        rng.shuffle(verdicts)
        deals.append(guessed([{"venue": r["venue"], "verdict": v} for r, v in zip(rows, verdicts)], True))
    return statistics.mean(deals), sum(d >= real - 1e-9 for d in deals) / SHUFFLES


def venue_effect(rows: list[dict]) -> None:
    many = {v: n for v, n in Counter(r["venue"] for r in rows).items() if n > 1}
    shared = [r for r in rows if r["venue"] in many]
    print(f"journals {len({r['venue'] for r in rows})} | with two papers or more {len(many)}, holding {len(shared)}")
    print(survey.table(["journal", "papers", "same verdict", "verdicts"], [
        [v, n, measured.yn(len({r["verdict"] for r in rows if r["venue"] == v}) == 1),
         ", ".join(r["verdict"] for r in rows if r["venue"] == v)] for v, n in sorted(many.items())]))
    top = Counter(r["verdict"] for r in rows).most_common(1)[0]
    print(f"always '{top[0]}' is right for {top[1]}/{len(rows)}")
    chance, p = by_chance(rows)
    print(f"the journal's most common verdict: {guessed(rows, True):.1f}/{len(rows)}, of which "
          f"{len(rows) - len(shared)} right by construction | verdicts dealt at random {chance:.1f}, as good or better {p:.3f}")
    if shared:
        alone = Counter(r["verdict"] for r in shared).most_common(1)[0][1]
        print(f"within the {len(shared)}: from the journal's other papers {guessed(shared, False):.1f}, "
              f"counting the paper itself {guessed(shared, True):.1f}, one verdict for all {alone}")


def score(path: Path) -> None:
    export, cards = json.loads(path.read_text(encoding="utf-8")), load_cards()
    check(export, cards)
    key = {r["row"]: r for r in json.loads((OUT / "key.json").read_text(encoding="utf-8"))["rows"]}
    where = {j["name"]: j["publisher"] for j in listed18.whitelist()}
    rows = [{**c, **key[c["row"]], **export["rows"][c["row"]]} for c in cards]
    shown18 = titles_shown_in_18()
    print("verdicts", dict(Counter(r["verdict"] for r in rows)))
    for f in ("seconds_to_verdict", "seconds"):
        t = sorted(r[f] for r in rows)
        print(f, "min", t[0], "median", statistics.median(t), "max", t[-1], "| under 2:", sum(x < 2 for x in t),
              "| under 5:", sum(x < 5 for x in t))
    print("\n## reasons, as written\n")
    print(survey.table(["verdict", "reason", "journal", "title", "s to verdict", "s in all"], [
        [r["verdict"], measured.cell(r["reason"]), r["venue"], measured.cell(r["title"]), r["seconds_to_verdict"],
         r["seconds"]] for v in VERDICTS for r in rows if r["verdict"] == v]))
    print("\n## the venue\n")
    venue_effect(rows)
    print("\n## what the 40 are\n")
    print(Counter(where[r["venue"]] for r in rows).most_common(), sorted(Counter(r["week"] for r in rows).items()),
          Counter(r["type"] for r in rows), "| title shown in #18", sum(r["id"] in shown18 for r in rows))
    LABELS.write_text("".join(json.dumps({
        "openalex_id": r["id"], "week": r["week"], "seed": SEED, "venue": r["venue"],
        **{f: r[f] for f in ("verdict", "reason", "seconds_to_verdict", "seconds", "seconds_wall", "at")},
    }, sort_keys=True, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8", newline="\n")
    print("wrote", LABELS)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    steps = parser.add_subparsers(dest="step", required=True)
    steps.add_parser("sample")
    steps.add_parser("page")
    steps.add_parser("score").add_argument("export", type=Path)
    args = parser.parse_args()
    if args.step == "score":
        score(args.export)
    else:
        {"sample": sample, "page": page}[args.step]()


if __name__ == "__main__":
    main()
