"""Does the model answer the two scope questions as the operator does? (issue #9)

    uv run python scripts/scope_gate.py sample            # draws 80, fetches, writes the page
    uv run python scripts/scope_gate.py run tuning        # asks the model about the first 40
    uv run python scripts/scope_gate.py score tuning <export.json>
    uv run python scripts/scope_gate.py freeze            # no prompt edit after this
    uv run python scripts/scope_gate.py run sealed        # once
    uv run python scripts/scope_gate.py score sealed <export.json>

The 80 papers are split 40 / 40. The prompt may be fitted to the tuning half,
in two edits at most. The sealed half is refused to every step until `freeze`
has recorded the prompt, the model and a hash of the sealed ids.

Titles, abstracts and translations stay under `runs/scope_gate/`, which git ignores.
"""

from __future__ import annotations

import argparse
import copy
import dataclasses
import hashlib
import json
import random
import re
import sys
import threading
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

import scope_judgement as papers6  # noqa: E402
import scope_volume_survey as survey  # noqa: E402
import tradition_scope as traditions7  # noqa: E402
from pipeline import llm, scope_gate as gate  # noqa: E402
from pipeline.collectors.base import clean_text, invert_abstract  # noqa: E402
from pipeline.llm import LLMClient, UsageState  # noqa: E402

OUT = ROOT / "runs" / "scope_gate"
LABELS = ROOT / "runs" / "labels" / "scope_gate.jsonl"
FREEZE = ROOT / "runs" / "labels" / "scope_gate_freeze.json"
TEMPLATE = Path(__file__).with_name("scope_gate.html")

SEED = 20261229
HALVES = ("tuning", "sealed")
EACH = 40
CUT = 3
AT_ONCE = 8  # calls to the model side by side
MIN_ABSTRACT = 200  # characters; anything shorter is a stub, not an abstract
AHEAD = 10  # candidates fetched per week, enough to pass over those without an abstract
VERSIONS = ("scope/gate@0.1.0", "scope/gate@0.2.0", "scope/gate@0.3.0")  # first and two edits
SHOWN = ("row", "part", "title", "title_ko", "abstract", "abstract_ko")


def digest(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()


def ids_hash(ids: list[str]) -> str:
    return digest("\n".join(sorted(ids)))


# ---- sample -----------------------------------------------------------------


def seen_before(rows: list[dict]) -> set[str]:
    """The 120 papers of #6 and every paper whose title was shown in #7."""
    judged = {r["id"] for r in traditions7.judged_papers(rows)}
    names = [t["id"] for t in survey.load_population()["traditions"]]
    return judged | {i for ids in traditions7.draw(rows, names, judged).values() for i in ids}


def queues(rows: list[dict], skip: set[str], seed: int = SEED) -> list[list[str]]:
    """Per week, the eligible papers in the random order they are taken in."""
    out = []
    for week in range(survey.WEEKS):
        pool = sorted(r["id"] for r in rows
                      if r["week"] == week and r["research"] and r["k"] >= CUT and r["id"] not in skip)
        random.Random(f"{seed}:week:{week}").shuffle(pool)
        out.append(pool)
    return out


def quotas(seed: int = SEED) -> list[tuple[int, int]]:
    """(tuning, sealed) papers per week; both halves and their sum are spread."""
    rng = random.Random(f"{seed}:quota")
    total = papers6.week_quota(2 * EACH, rng)
    first = papers6.week_quota(EACH, rng)
    return [(a, t - a) for a, t in zip(first, total)]


def take(queue: list[str], want: int, readable) -> tuple[list[str], list[str]]:
    """The first `want` papers that have an abstract, and those passed over."""
    got: list[str] = []
    passed: list[str] = []
    for i in queue:
        if len(got) == want:
            break
        (got if readable(i) else passed).append(i)
    return got, passed


def sample() -> None:
    path = OUT / "key.json"
    old = json.loads(path.read_text(encoding="utf-8")) if path.exists() else None
    rows = traditions7.load_frame()
    skip = seen_before(rows)
    order = queues(rows, skip)
    papers6.OUT = OUT  # its response store, so that #6's folder is left alone
    records = papers6.openalex_records([i for q in order for i in q[:AHEAD]])
    text: dict[str, str] = {}

    def readable(i: str) -> bool:
        w = records.get(i)
        if w is None:
            sys.exit(f"no record for {i}; nothing written")
        body = invert_abstract(w.get("abstract_inverted_index")) or ""
        if len(body) < MIN_ABSTRACT and w.get("doi"):
            doi = re.sub(r"^https?://(dx\.)?doi\.org/", "", w["doi"])
            body = papers6.crossref_abstract(doi) or body
        text[i] = body
        return len(body) >= MIN_ABSTRACT

    chosen, passed = [], []
    for week, (queue, (first, second)) in enumerate(zip(order, quotas())):
        got, without = take(queue, first + second, readable)
        if len(got) < first + second:
            sys.exit(f"week {week} ran short; nothing written")
        passed += without
        chosen += [{"id": i, "week": week, "part": HALVES[n >= first]} for n, i in enumerate(got)]
    rng = random.Random(f"{SEED}:order")
    rng.shuffle(chosen)
    for p, t in zip(chosen, rng.sample(range(16 ** 7, 16 ** 8), len(chosen))):
        p["row"] = f"{t:x}"
    if old and old["rows"] != chosen:
        sys.exit("the draw no longer gives the sample already written; nothing changed")

    path = OUT / "korean.json"  # criteria and texts in Korean; made outside this script
    korean = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    papers = [{**p, "title": clean_text(records[p["id"]]["title"]) or "(untitled)",
               "abstract": text[p["id"]], "title_ko": korean.get(p["row"], {}).get("title_ko", ""),
               "abstract_ko": korean.get(p["row"], {}).get("abstract_ko", "")} for p in chosen]
    if korean and any(not p["title_ko"] or not p["abstract_ko"] for p in papers):
        sys.exit("some papers have no translation; nothing written")
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "judge.html").write_text(page(papers, korean.get("criteria", {})),
                                    encoding="utf-8", newline="\n")
    (OUT / "papers.json").write_text(json.dumps(papers, ensure_ascii=False), encoding="utf-8")
    (OUT / "key.json").write_text(json.dumps({"seed": SEED, "rows": chosen}), encoding="utf-8")
    # Counts only. Nobody who tunes the prompt is to read the sealed half here.
    eligible = sum(len(q) for q in order)
    print("eligible", eligible, "| left out as seen in #6 or #7:",
          sum(r["research"] and r["k"] >= CUT and r["id"] in skip for r in rows), "| seed", SEED)
    print("drawn", len(chosen), dict(Counter(p["part"] for p in chosen)),
          "| passed over for want of an abstract", len(passed))
    print("per week", sorted(Counter(p["week"] for p in chosen).items()))
    print("sample", sample_id(chosen))
    print("sealed ids sha256", ids_hash([p["id"] for p in chosen if p["part"] == "sealed"]))
    print("translated", bool(korean), "| open", OUT / "judge.html")


def sample_id(rows: list[dict]) -> str:
    return digest("|".join(f"{r['row']}{r['part']}" for r in rows))[:12]


def page(papers: list[dict], criteria_ko: dict[str, str]) -> str:
    data = {"sample": sample_id(papers), "halves": HALVES,
            "criteria": [{"id": q, "text": c, "ko": criteria_ko.get(q, "")}
                         for q, c in gate.CRITERIA.items()],
            "rows": [{f: p[f] for f in SHOWN} for p in papers]}
    text = json.dumps(data, ensure_ascii=False).replace("<", "\\u003c")
    return TEMPLATE.read_text(encoding="utf-8").replace("__DATA__", text)


# ---- the model --------------------------------------------------------------


def load_half(half: str) -> list[dict]:
    papers = json.loads((OUT / "papers.json").read_text(encoding="utf-8"))
    return [p for p in papers if p["part"] == half]


class Usage(UsageState):
    """The spend caps count here. The service's own tally is under `content/`,
    which this measurement must not touch. Calls run side by side, so each adds
    what it spent to the file under a lock instead of writing back what it read."""

    lock = threading.RLock()

    @classmethod
    def path(cls) -> Path:
        return OUT / "llm_usage.json"

    @classmethod
    def load(cls) -> "Usage":
        with cls.lock:
            state = super().load()
        state.__dict__["_read"] = copy.deepcopy(state)
        return state

    def save(self) -> None:
        read = self.__dict__.pop("_read")
        with self.lock:
            now = UsageState.load.__func__(type(self))
            for f in ("calls", "input_tokens", "output_tokens", "thinking_tokens", "cost_usd"):
                setattr(now, f, round(getattr(now, f) + getattr(self, f) - getattr(read, f), 6))
            for name, spent in self.by_task.items():
                for f, value in spent.items():
                    now.task(name)[f] = round(now.task(name)[f] + value - read.task(name)[f], 6)
            UsageState.save(now)


def prompt_now(client: LLMClient) -> dict:
    return {"version": client.prompt_version, "model": client.model,
            "prompt_sha256": digest(gate.system_prompt())}


def require_open(half: str, now: dict) -> None:
    """The sealed half opens only to the prompt and model that were frozen."""
    if half != "sealed":
        if FREEZE.exists():
            sys.exit("the prompt is frozen; the tuning half is closed")
        return
    if not FREEZE.exists():
        sys.exit("sealed until the prompt is frozen")
    frozen = json.loads(FREEZE.read_text(encoding="utf-8"))
    if {k: frozen[k] for k in now} != now:
        sys.exit("this is not the frozen prompt and model")
    if frozen["sealed_ids_sha256"] != ids_hash([p["id"] for p in load_half("sealed")]):
        sys.exit("these are not the sealed papers")


def answers_path(half: str, version: str) -> Path:
    return OUT / f"answers-{half}-{version.split('@')[1]}.json"


def run(half: str) -> None:
    llm.UsageState = Usage
    client = LLMClient(task="scope_gate")
    now = prompt_now(client)
    if now["version"] not in VERSIONS:
        sys.exit(f"{now['version']}: two edits is the limit, and #9 is closed. Stop and report.")
    require_open(half, now)
    target = answers_path(half, now["version"])
    if target.exists():
        sys.exit(f"{target.name} exists; a version is run once")
    answers, usd, tokens = {}, 0.0, Counter()
    papers = load_half(half)
    with ThreadPoolExecutor(AT_ONCE) as pool:
        replies = list(pool.map(lambda p: gate.ask(p["title"], p["abstract"], p["id"], client), papers))
    for p, (got, resp) in zip(papers, replies):
        if got is None:
            sys.exit(f"unusable answer for {p['id']}; nothing written")
        answers[p["row"]] = got
        # Priced whether or not it was cached, so that a resumed run adds up.
        usd += dataclasses.replace(resp, cached=False).cost_usd
        tokens.update({"in": resp.input_tokens, "out": resp.output_tokens + resp.thinking_tokens})
    target.write_text(json.dumps({**now, "calls": len(answers), "usd": round(usd, 6),
                                  "tokens": tokens, "answers": answers}, ensure_ascii=False, indent=1),
                      encoding="utf-8")
    print(half, now["version"], now["model"], "| calls", len(answers), "| usd", round(usd, 4), dict(tokens))


def freeze() -> None:
    if FREEZE.exists():
        sys.exit("already frozen")
    now = prompt_now(LLMClient(task="scope_gate"))
    if not answers_path("tuning", now["version"]).exists():
        sys.exit("this prompt has not been run on the tuning half")
    sealed = [p["id"] for p in load_half("sealed")]
    FREEZE.write_text(json.dumps({**now, "sealed_ids_sha256": ids_hash(sealed), "sealed": len(sealed),
                                  "at": datetime.now(timezone.utc).isoformat(timespec="seconds")},
                                 indent=1) + "\n", encoding="utf-8", newline="\n")
    print(FREEZE.read_text(encoding="utf-8"))


# ---- scoring ----------------------------------------------------------------


def kappa(pairs: list[tuple[bool, bool]]) -> float | None:
    """Cohen's kappa. None when chance alone already gives full agreement."""
    n = len(pairs)
    same = sum(a == b for a, b in pairs) / n
    p, q = sum(a for a, _ in pairs) / n, sum(b for _, b in pairs) / n
    chance = p * q + (1 - p) * (1 - q)
    return None if chance == 1 else (same - chance) / (1 - chance)


def kappa_interval(pairs: list[tuple[bool, bool]], seed: int = SEED) -> tuple[float, float]:
    rng = random.Random(f"{seed}:bootstrap")
    draws = [kappa(rng.choices(pairs, k=len(pairs))) for _ in range(5000)]
    draws = sorted(d for d in draws if d is not None)
    if not draws:
        return -1.0, 1.0
    return draws[int(0.025 * len(draws))], draws[int(0.975 * len(draws))]


def check(export: dict, wanted: list[str], sample: str, half: str) -> None:
    if export.get("sample") != sample or export.get("part") != half:
        sys.exit("this export belongs to another sample or the other half")
    rows = export["rows"]
    if set(rows) != set(wanted):
        sys.exit(f"{len(set(rows) & set(wanted))} of {len(wanted)} papers judged")
    if bad := [i for i, r in rows.items() if any(type(r.get(q)) is not bool for q in ("a", "b", "run"))]:
        sys.exit(f"unanswered questions in {bad}")


def comparisons(rows: list[dict]) -> list[tuple[str, list[tuple[bool, bool]]]]:
    """(name, [(operator, model)]). The first line is the headline."""
    return [("A and B", [(r["a"] and r["b"], r["model"]["a"] and r["model"]["b"]) for r in rows]),
            ("question A", [(r["a"], r["model"]["a"]) for r in rows]),
            ("question B", [(r["b"], r["model"]["b"]) for r in rows]),
            ("would run it (operator) against A and B (model)",
             [(r["run"], r["model"]["a"] and r["model"]["b"]) for r in rows])]


def yn(x: bool) -> str:
    return "yes" if x else "no"


def cell(text: str) -> str:
    return text.replace("|", "\\|")


def score(half: str, path: Path) -> None:
    if half == "sealed" and not FREEZE.exists():
        sys.exit("sealed until the prompt is frozen")
    export = json.loads(path.read_text(encoding="utf-8"))
    key = json.loads((OUT / "key.json").read_text(encoding="utf-8"))["rows"]
    papers = load_half(half)
    check(export, [p["row"] for p in papers], sample_id(key), half)
    for version in VERSIONS:
        if not answers_path(half, version).exists():
            continue
        got = json.loads(answers_path(half, version).read_text(encoding="utf-8"))
        rows = [{**p, **export["rows"][p["row"]], "model": got["answers"][p["row"]]} for p in papers]
        report(half, got, rows)
    if half == "sealed":
        LABELS.write_text("".join(json.dumps({
            "openalex_id": r["id"], "week": r["week"], "part": half, "seed": SEED,
            **{f: r[f] for f in ("a", "b", "run", "seconds", "seconds_wall", "at")},
            "model": {"a": r["model"]["a"], "b": r["model"]["b"], "prompt_version": got["version"]},
        }, sort_keys=True) + "\n" for r in rows), encoding="utf-8", newline="\n")
        print("wrote", LABELS)


def report(half: str, got: dict, rows: list[dict]) -> None:
    fitted = " (the sample the prompt was fitted to)" if half == "tuning" else ""
    print(f"\n## {half}{fitted}: {got['version']}, {got['model']}, {got['calls']} calls, ${got['usd']:.4f}\n")
    body = []
    for name, pairs in comparisons(rows):
        n, same, k = len(pairs), sum(a == b for a, b in pairs), kappa(pairs)
        low, high = papers6.wilson(same, n)
        cells = Counter(pairs)
        body.append([name, f"{same}/{n}", f"{same / n:.3f}", f"{low:.3f}-{high:.3f}",
                     "-" if k is None else f"{k:.3f}", "{:.3f} to {:.3f}".format(*kappa_interval(pairs)),
                     cells[True, True], cells[False, False], cells[True, False], cells[False, True]])
    print(survey.table(["", "agree", "share", "95% Wilson", "kappa", "95% bootstrap", "both yes",
                        "both no", "operator yes, model no", "operator no, model yes"], body))
    print("disagreements on A or B\n")
    print(survey.table(["title", "operator A/B", "model A/B", "model on A", "model on B"], [
        [cell(r["title"]), f"{yn(r['a'])}/{yn(r['b'])}", f"{yn(r['model']['a'])}/{yn(r['model']['b'])}",
         cell(r["model"]["a_reason"]), cell(r["model"]["b_reason"])]
        for r in rows if (r["a"], r["b"]) != (r["model"]["a"], r["model"]["b"])]))
    print("the operator's own A and B against whether they would run it\n")
    print(survey.table(["title", "A", "B", "would run it"], [
        [cell(r["title"]), yn(r["a"]), yn(r["b"]), yn(r["run"])]
        for r in rows if (r["a"] and r["b"]) != r["run"]]))
    times = sorted(r["seconds"] for r in rows)
    print("seconds: median", times[len(times) // 2], "| under 5:", sum(t < 5 for t in times))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    steps = parser.add_subparsers(dest="step", required=True)
    steps.add_parser("sample")
    steps.add_parser("freeze")
    steps.add_parser("run").add_argument("half", choices=HALVES)
    scoring = steps.add_parser("score")
    scoring.add_argument("half", choices=HALVES)
    scoring.add_argument("export", type=Path)
    args = parser.parse_args()
    if args.step == "run":
        run(args.half)
    elif args.step == "score":
        score(args.half, args.export)
    else:
        {"sample": sample, "freeze": freeze}[args.step]()


if __name__ == "__main__":
    main()
