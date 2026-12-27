"""Which of the review's traditions belong in the digest, and what does dropping
one do? (issue #7)

A person judges the 35 traditions once. A paper carries several, so the list
means nothing until a composition rule says when a paper is in; the rule is
picked here by an order of preference registered before any tradition was judged.

    uv run python scripts/tradition_scope.py frame     # no calls; the #2 census
    uv run python scripts/tradition_scope.py ratio     # no calls; the aside on k / references
    uv run python scripts/tradition_scope.py sample --review ../behavior-architecture-review
    uv run python scripts/tradition_scope.py score ~/Downloads/tradition-scope.json

The paper labels of #6 are only compared against. Nothing is fitted to them and
the page does not hold them. Everything with a paper's title in it stays under
`runs/tradition_scope/`, which git ignores.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import random
import sys
from collections import Counter
from datetime import date
from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

import httpx  # noqa: E402
import yaml  # noqa: E402

import scope_judgement as papers6  # noqa: E402
import scope_volume_survey as survey  # noqa: E402
from pipeline.collectors.base import clean_text  # noqa: E402
from pipeline.config import openalex_key  # noqa: E402

OUT = ROOT / "runs" / "tradition_scope"
LABELS = ROOT / "runs" / "labels" / "tradition_scope.jsonl"
TEMPLATE = Path(__file__).with_name("tradition_scope.html")

SEED = 20261228
TITLES = 10
CUT = 3
VERDICTS = ("in", "out", "part")
# The whole of what the page may know about a tradition.
SHOWN = ("id", "name", "name_ko", "cluster", "cluster_ko", "scope_note", "scope_note_ko",
         "screening_debates", "debates", "weekly", "pool", "sole_own", "sole_any", "titles")

# Simplest first. This order and the margin were fixed in the issue.
RATIOS = (Fraction(1, 4), Fraction(1, 3), Fraction(1, 2), Fraction(2, 3), Fraction(3, 4))
MARGIN = Fraction(1, 10)


def frame() -> None:
    """Every paper of the census: k, linked references, and how many works of
    each tradition it cites."""
    survey.STOP = 0  # a response missing from disk raises instead of being fetched
    ledger = survey.Ledger()
    now = survey.current_ids(ledger)
    traditions_of: dict[str, set[str]] = {}
    for w in survey.load_population()["works"]:
        if now[w["id"]]:
            traditions_of.setdefault(now[w["id"]], set()).update(w["traditions"])
    rows = []
    for wid, w in survey.stored_census(ledger).items():
        refs = {survey.short(x) for x in w["referenced_works"]}
        hits = refs & traditions_of.keys()
        if hits:
            rows.append({
                "id": wid, "k": len(hits), "refs": len(refs),
                "week": (date.fromisoformat(w["publication_date"]) - survey.START).days // 7,
                "research": w["type"] in survey.RESEARCH,
                "traditions": Counter(t for h in hits for t in traditions_of[h])})
    rows.sort(key=lambda r: r["id"])
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "frame.json").write_text(json.dumps(rows), encoding="utf-8")
    print("papers", len(rows), "research types", sum(r["research"] for r in rows))


def load_frame() -> list[dict]:
    return json.loads((OUT / "frame.json").read_text(encoding="utf-8"))


def judged_papers(rows: list[dict]) -> list[dict]:
    """The 120 papers of #6 with their verdicts, joined to the frame."""
    by_id = {r["id"]: r for r in rows}
    labels = [json.loads(x) for x in papers6.LABELS.read_text(encoding="utf-8").splitlines()]
    return [by_id[x["openalex_id"]] | {"verdict": x["verdict"], "reason": x["reason"]}
            for x in labels]


# ---- the page ---------------------------------------------------------------


def lineages(review: Path) -> dict[str, dict]:
    """tradition id -> its entry in the review's taxonomy, whatever the nesting."""
    doc = yaml.safe_load((review / "config/taxonomy.yaml").read_text(encoding="utf-8"))
    found: dict[str, dict] = {}

    def walk(node: dict) -> None:
        for name, value in node.items():
            if isinstance(value, dict):
                if "debates" in value:
                    found[name] = value
                else:
                    walk(value)
    walk(doc["part1_topic_families"])
    walk(doc["part2_method_lineages"])
    return found


def draw(rows: list[dict], traditions: list[str], skip: set[str], seed: int = SEED) -> dict:
    """tradition -> ids of its title sample. Uniform over the tradition's papers,
    never by citations. Papers judged in #6 are left out, not to prompt memory."""
    out = {}
    for t in traditions:
        pool = sorted(r["id"] for r in rows if r["research"] and r["id"] not in skip
                      and r["traditions"].get(t, 0) >= CUT)
        out[t] = random.Random(f"{seed}:{t}").sample(pool, min(TITLES, len(pool)))
    return out


def openalex_titles(ids: list[str]) -> dict[str, dict]:
    found = {}
    for i in range(0, len(ids), 100):
        params = {"filter": f"ids.openalex:{'|'.join(ids[i:i + 100])}", "per_page": 100,
                  "select": "id,title,primary_location"}
        target = OUT / "raw" / (hashlib.sha256(json.dumps(params).encode()).hexdigest()[:16] + ".json")
        if not target.exists():
            r = httpx.get(survey.API, params=params, timeout=60,
                          headers={"Authorization": f"Bearer {openalex_key()}"})
            r.raise_for_status()
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(r.text, encoding="utf-8")
        for w in json.loads(target.read_text(encoding="utf-8"))["results"]:
            found[survey.short(w["id"])] = w
    return found


def content_id(entries: list[dict]) -> str:
    """Names what was shown. Translations are left out: adding them is no new page."""
    shown = [[e["id"], [t["id"] for t in e["titles"]]] for e in entries]
    return hashlib.sha256(json.dumps(shown).encode()).hexdigest()[:12]


def page(entries: list[dict]) -> str:
    data = {"sample": content_id(entries),
            "rows": [{f: e[f] for f in SHOWN} for e in entries]}
    text = json.dumps(data, ensure_ascii=False).replace("<", "\\u003c")
    return TEMPLATE.read_text(encoding="utf-8").replace("__DATA__", text)


def sample(review: Path) -> None:
    rows, pop = load_frame(), survey.load_population()
    ids = [t["id"] for t in pop["traditions"]]
    clusters = {c["number"]: c["name"] for c in pop["clusters"]}
    entry_of = lineages(review)
    debates = yaml.safe_load((review / "config/debates.yaml").read_text(encoding="utf-8"))
    weekly = json.loads((survey.OUT / "result.json").read_text(encoding="utf-8"))["traditions"]
    chosen = draw(rows, ids, {r["id"] for r in judged_papers(rows)})
    works = openalex_titles(sorted({i for v in chosen.values() for i in v}))
    if lost := {i for v in chosen.values() for i in v} - set(works):
        sys.exit(f"OpenAlex no longer answers for {sorted(lost)}; nothing written")
    path = OUT / "korean.json"  # {source text or work id: Korean}; made outside this script
    korean = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    texts: dict[str, str] = {}

    def ko(text: str, key: str | None = None) -> str:
        if text:
            texts[key or text] = text
        return korean.get(key or text, "")

    entries = []
    for t in pop["traditions"]:
        entry, name = entry_of[t["id"]], t["id"]
        pool = [r for r in rows if r["research"] and r["traditions"].get(name, 0) >= CUT]
        any_ = [r for r in rows if r["research"] and r["k"] >= CUT and name in r["traditions"]]
        note = entry.get("scope_note") or ""
        asked = [d for d in entry.get("screening_debates") or [] if d != "TBD"]
        entries.append({
            "id": name, "name": t["name"], "name_ko": ko(t["name"]),
            "cluster": clusters[t["cluster"]], "cluster_ko": ko(clusters[t["cluster"]]),
            "scope_note": note, "scope_note_ko": ko(note),
            "screening_debates": [{"text": d, "ko": ko(d)} for d in asked],
            "debates": [{"text": d["debate"], "ko": ko(d["debate"])} for d in debates[name]],
            "weekly": {str(k): weekly[str(k)][name]["p50"] for k in survey.KS},
            "pool": len(pool),
            "sole_own": sum(len(r["traditions"]) == 1 for r in pool) / len(pool),
            "sole_any": sum(len(r["traditions"]) == 1 for r in any_) / len(any_),
            "titles": [{"id": i, "text": clean_text(works[i]["title"]) or "(untitled)",
                        "venue": survey.source_of(works[i]).get("display_name") or "",
                        "ko": ko(clean_text(works[i]["title"]) or "(untitled)", i)}
                       for i in chosen[name]]})
    random.Random(f"{SEED}:order").shuffle(entries)
    (OUT / "to_translate.json").write_text(
        json.dumps({k: v for k, v in texts.items() if k not in korean}, ensure_ascii=False, indent=0),
        encoding="utf-8")
    missing = len(texts.keys() - korean.keys())
    if korean and missing:
        sys.exit(f"{missing} texts have no translation; nothing written")
    (OUT / "judge.html").write_text(page(entries), encoding="utf-8", newline="\n")
    print("sample", content_id(entries), "traditions", len(entries), "seed", SEED)
    print("titles", sum(len(e["titles"]) for e in entries), "distinct", len(works),
          "fewest per tradition", min(len(e["titles"]) for e in entries))
    print("texts", len(texts), "untranslated", missing)
    print("open", OUT / "judge.html")


# ---- the rule ---------------------------------------------------------------


def rules() -> list[tuple[str, str, object]]:
    """(tier, name, test on (IN traditions, all traditions) of one paper)."""
    return [("any", "any-in", lambda n, of: n > 0),
            *(("ratio", f"ratio >= {r}", lambda n, of, r=r: Fraction(n, of) >= r) for r in RATIOS),
            ("all", "all-in", lambda n, of: n == of)]


def admits(test, row: dict, inside: set[str]) -> bool:
    ts = row["traditions"]
    return test(sum(t in inside for t in ts), len(ts))


def choose(right: dict[str, int], n: int) -> str:
    """The registered preference: a more complex rule replaces a simpler one only
    when it agrees on at least 10 points more of the n papers."""
    tier = {name: t for t, name, _ in rules()}
    ratios = [r for r in right if tier[r] == "ratio"]
    now = "any-in"
    # max() keeps the first, so equal ratios fall to the lowest threshold.
    for candidate in (max(ratios, key=lambda r: right[r]), "all-in"):
        if Fraction(right[candidate] - right[now], n) >= MARGIN:
            now = candidate
    return now


def agreement(judged: list[dict], inside: set[str]) -> dict[str, dict]:
    out = {}
    for _, name, test in rules():
        got = [(admits(test, r, inside), r["verdict"] == "in") for r in judged]
        out[name] = {"right": sum(a == b for a, b in got), "admitted": sum(a for a, _ in got),
                     "wrongly_out": sum(b and not a for a, b in got),
                     "wrongly_in": sum(a and not b for a, b in got)}
    return out


def mismatches(judged: list[dict], verdict: dict[str, str]) -> list[dict]:
    """Traditions judged one way whose papers in #6 mostly went the other."""
    out = []
    for t, v in verdict.items():
        mine = [r["verdict"] == "in" for r in judged if t in r["traditions"]]
        yes, n = sum(mine), len(mine)
        against = n > 0 and ((v == "in" and yes * 2 < n) or (v == "out" and yes * 2 > n))
        out.append({"id": t, "verdict": v, "yes": yes, "no": n - yes, "against": against})
    return out


def reach(rows: list[dict], verdict: dict[str, str]) -> dict[str, int]:
    """What the list can still change under any-in: papers it drops, papers that
    enter only through a tradition judged "part", and papers that no condition
    can touch because they also carry one judged "in"."""
    strongest = ("in", "part", "out")
    got = Counter(min((verdict[t] for t in r["traditions"]), key=strongest.index) for r in rows)
    return {"papers": len(rows), "in": got["in"], "part": got["part"], "out": got["out"]}


def check(export: dict, wanted: list[str], sample_id: str) -> None:
    if export.get("sample") != sample_id:
        sys.exit("this export belongs to another page")
    rows = export["rows"]
    if set(rows) != set(wanted):
        sys.exit(f"{len(set(rows) & set(wanted))} of {len(wanted)} traditions judged")
    for t, r in rows.items():
        if r["verdict"] not in VERDICTS:
            sys.exit(f"{t} has no valid verdict")
        if r["verdict"] == "part" and not (r.get("condition") or "").strip():
            sys.exit(f"{t} is 'only in part' without a condition; that is on hold, not judged")


def weekly_line(rows: list[dict]) -> list[str]:
    n = Counter(r["week"] for r in rows)
    return series_line([n[i] for i in range(survey.WEEKS)])


def series_line(series: list[int]) -> list[str]:
    settled = survey.WEEKS - survey.LAGGED_WEEKS
    q = survey.spread(series[:settled])
    num = survey.num
    return [num(q["p50"]), f"{num(q['p25'])}-{num(q['p75'])}", f"{num(q['min'])}-{num(q['max'])}",
            *map(num, series[settled:])]


def score(path: Path) -> None:
    export = json.loads(path.read_text(encoding="utf-8"))
    html = (OUT / "judge.html").read_text(encoding="utf-8")
    shown = json.loads(html.split('type="application/json">')[1].split("</script>")[0])
    order = [r["id"] for r in shown["rows"]]
    check(export, order, shown["sample"])
    verdict = {t: export["rows"][t]["verdict"] for t in order}
    names = {r["id"]: r["name"] for r in shown["rows"]}
    rows = load_frame()
    judged = judged_papers(rows)
    n = len(judged)
    carried = [len(r["traditions"]) for r in judged]
    print("verdicts", dict(Counter(verdict.values())))
    print(f"traditions carried by the {n} papers: {sum(carried)}, mean {sum(carried) / n:.3f}\n")

    # "Only in part" counts as IN: its condition is for a later gate to apply.
    readings = {"part counts as IN (registered)": {t for t, v in verdict.items() if v != "out"},
                "part counts as OUT": {t for t, v in verdict.items() if v == "in"}}
    picked = {}
    for title, inside in readings.items():
        got = agreement(judged, inside)
        picked[title] = choose({k: v["right"] for k, v in got.items()}, n)
        print(title, "| IN:", len(inside), "| rule by the registered order:", picked[title])
        print(survey.table(["rule", "agrees", "share", "admitted", "wrongly left out", "wrongly let in"],
                           [[k, v["right"], f"{v['right'] / n:.3f}", v["admitted"], v["wrongly_out"],
                             v["wrongly_in"]] for k, v in got.items()]))
    yes = sum(r["verdict"] == "in" for r in judged)
    print(f"for scale: letting all in agrees on {yes / n:.3f}, letting none in on {1 - yes / n:.3f}\n")

    title, inside = next(iter(readings.items()))
    print(survey.table(["papers a week, median, research types", *(f"k>={k}" for k in survey.KS)], [
        [name, *(weekly_line([r for r in rows if r["research"] and r["k"] >= k
                              and admits(test, r, inside)])[0] for k in survey.KS)]
        for name, test in [("no tradition gate", lambda a, b: True), *((x, y) for _, x, y in rules())]]))
    test = next(y for _, x, y in rules() if x == picked[title])
    head = ["", "median", "p25-p75", "min-max", "w24*", "w25*", "w26*"]
    volume, breadth = [], []
    for k in survey.KS:
        kept = [r for r in rows if r["k"] >= k and admits(test, r, inside)]
        volume += [[f"k>={k}, all types", *weekly_line(kept)],
                   [f"k>={k}, research types", *weekly_line([r for r in kept if r["research"]])]]
        # As in #2: a tradition is present when a paper cites k of its own works.
        present = [set() for _ in range(survey.WEEKS)]
        for r in kept:
            present[r["week"]] |= {t for t, c in r["traditions"].items() if c >= k}
        breadth += [[f"k>={k}, of 35", *series_line([len(p) for p in present])],
                    [f"k>={k}, of the {len(inside)} IN", *series_line([len(p & inside) for p in present])]]
    print(f"chosen rule: {picked[title]}\n\n" + survey.table([f"papers a week{head[0]}", *head[1:]], volume))
    print(survey.table(["traditions with a paper that week", *head[1:]], breadth))

    # Written after the verdicts were in; it describes the list and picks nothing.
    groups = [("the papers of #6", judged),
              *((f"#6, judged {v}", [r for r in judged if (r["verdict"] == "in") == (v == "yes")])
                for v in ("yes", "no")),
              *((f"26 weeks, research types, k>={k}",
                 [r for r in rows if r["research"] and r["k"] >= k]) for k in survey.KS)]
    print(survey.table(["papers under any-in", "all", "carry one judged in", "only part (or part and out)",
                        "dropped"],
                       [[name, *(f"{x:,}" for x in reach(group, verdict).values())]
                        for name, group in groups]))

    found = mismatches(judged, verdict)
    found.sort(key=lambda m: (not m["against"], VERDICTS.index(m["verdict"]), names[m["id"]]))
    print(survey.table(["tradition", "judged", "#6 yes", "#6 no", "against"],
                       [[names[m["id"]], m["verdict"], m["yes"], m["no"], "yes" if m["against"] else ""]
                        for m in found]))
    LABELS.write_text("".join(json.dumps({
        "tradition": t, **{f: export["rows"][t].get(f) for f in
                           ("verdict", "condition", "seconds", "seconds_wall", "at")},
        "sample": shown["sample"], "seed": SEED}, ensure_ascii=False, sort_keys=True) + "\n"
        for t in sorted(order)), encoding="utf-8", newline="\n")
    print("wrote", LABELS)


# ---- the aside --------------------------------------------------------------


def auc(yes: list, no: list) -> float:
    """How often a "yes" paper has the higher value; a tie counts half."""
    return sum((a > b) + 0.5 * (a == b) for a in yes for b in no) / (len(yes) * len(no))


def ratio() -> None:
    """Does k / linked references tell yes from no better than k? For reference."""
    judged = judged_papers(load_frame())
    yes = [(r["k"], r["k"] / r["refs"]) for r in judged if r["verdict"] == "in"]
    no = [(r["k"], r["k"] / r["refs"]) for r in judged if r["verdict"] == "out"]

    def both(a: list, b: list) -> tuple[float, float]:
        return tuple(auc([x[i] for x in a], [x[i] for x in b]) for i in (0, 1))

    rng, runs = random.Random(SEED), []
    for _ in range(2000):
        runs.append(both(rng.choices(yes, k=len(yes)), rng.choices(no, k=len(no))))

    def interval(values: list[float]) -> str:
        s = sorted(values)
        return f"{s[int(0.025 * len(s))]:.3f} to {s[int(0.975 * len(s)) - 1]:.3f}"

    k, share = both(yes, no)
    print(survey.table(["separates yes from no", "AUC", "95% bootstrap"], [
        ["k", f"{k:.3f}", interval([r[0] for r in runs])],
        ["k / references", f"{share:.3f}", interval([r[1] for r in runs])],
        ["difference", f"{share - k:+.3f}", interval([r[1] - r[0] for r in runs])]]))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    steps = parser.add_subparsers(dest="step", required=True)
    steps.add_parser("frame")
    steps.add_parser("ratio")
    steps.add_parser("sample").add_argument("--review", type=Path, required=True)
    steps.add_parser("score").add_argument("export", type=Path)
    args = parser.parse_args()
    if args.step == "sample":
        sample(args.review)
    elif args.step == "score":
        score(args.export)
    else:
        {"frame": frame, "ratio": ratio}[args.step]()


if __name__ == "__main__":
    main()
