"""How many papers a week fall inside the review's scope? (issue #2)

Measures, it does not decide: volume per week under several definitions of "in
scope", so that the definition is chosen on numbers instead of producing them.

Every OpenAlex call goes through `Ledger.get`, which stores the response under
`runs/scope_survey/raw/` (gitignored) and counts it. A response already on disk
is never requested again, so re-running a step is free. Calls stop at 2,400 of a
3,000 ceiling. There are no LLM calls.

The population is read from a checkout of the review repository, which is only
ever read. Its work ids are not written anywhere that is committed.

    uv run python scripts/scope_volume_survey.py population --review ../behavior-architecture-review
    uv run python scripts/scope_volume_survey.py first-pages
    uv run python scripts/scope_volume_survey.py collect
    uv run python scripts/scope_volume_survey.py venues
    uv run python scripts/scope_volume_survey.py arxiv
    uv run python scripts/scope_volume_survey.py analyse    # no calls
    uv run python scripts/scope_volume_survey.py tables     # no calls
"""

from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import re
import sqlite3
import statistics
import sys
import threading
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import httpx  # noqa: E402
import yaml  # noqa: E402
from xml.etree import ElementTree  # noqa: E402

from pipeline.config import openalex_key  # noqa: E402

OUT = ROOT / "runs" / "scope_survey"
RAW = OUT / "raw"
API = "https://api.openalex.org/works"

CEILING = 3000
STOP = 2400
BATCH = 100  # OpenAlex's documented maximum of OR'd values in one filter

# 26 complete ISO weeks, Monday to Sunday. The week in progress is left out: a
# part-week would read as a drop.
WEEKS = 26
LAST_SUNDAY = date(2026, 12, 20)
START = LAST_SUNDAY - timedelta(days=7 * WEEKS - 1)
PER_PAGE = 200  # documented as still accepted; 100 is the supported figure
RESERVE = 250  # held back for venues, the collector's view and the id check
WORKERS = 12  # a free key is allowed 30 requests a second
LAGGED_WEEKS = 3  # still filling in; reported apart

# A record in the review's database titled with a journal's name.
JOURNAL_TITLED = "W2516321972"


class BudgetStop(RuntimeError):
    pass


class Ledger:
    """Stored responses and a running count of the calls that produced them."""

    def __init__(self) -> None:
        RAW.mkdir(parents=True, exist_ok=True)
        self.path = OUT / "calls.jsonl"
        self.calls = 0
        self.cost = 0.0
        if self.path.exists():
            for line in self.path.read_text(encoding="utf-8").splitlines():
                row = json.loads(line)
                self.calls += 1
                self.cost += row["cost_usd"]
        self._client: httpx.Client | None = None
        self._lock = threading.Lock()

    def _http(self) -> httpx.Client:
        if self._client is None:
            key = openalex_key()
            if not key:
                sys.exit("no OpenAlex key in .env; stopping")
            # In a header, so no URL, log line or exception text can carry it.
            self._client = httpx.Client(
                timeout=60, headers={"Authorization": f"Bearer {key}"}
            )
        return self._client

    def get(self, step: str, params: dict) -> dict:
        digest = hashlib.sha256(json.dumps(params, sort_keys=True).encode()).hexdigest()[:20]
        target = RAW / f"{step}-{digest}.json.gz"
        if target.exists():
            return json.loads(gzip.decompress(target.read_bytes()))
        for attempt in range(4):
            with self._lock:
                if self.calls >= STOP:
                    raise BudgetStop(f"{self.calls} calls made; the stop line is {STOP}")
                self.calls += 1  # counted when sent, so workers cannot overrun
                client = self._http()
            response = client.get(API, params=params)
            body = response.json() if "json" in response.headers.get("content-type", "") else {}
            cost = float((body.get("meta") or {}).get("cost_usd") or 0.0)
            with self._lock, self.path.open("a", encoding="utf-8") as f:
                self.cost += cost
                f.write(json.dumps({
                    "step": step, "file": target.name,
                    "status": response.status_code, "cost_usd": cost,
                }) + "\n")
            if response.status_code == 200:
                target.write_bytes(gzip.compress(json.dumps(body).encode()))
                return body
            if response.status_code not in (429, 500, 502, 503, 504):
                break
            time.sleep(min(30.0, float(response.headers.get("retry-after") or 2 ** attempt)))
        raise RuntimeError(f"HTTP {response.status_code}: {str(body)[:400]}")


def window_filter() -> str:
    return f"from_publication_date:{START},to_publication_date:{LAST_SUNDAY}"


def population(review: Path) -> None:
    """Included works minus inactive seeds, review records and a journal title.

    The same exclusions as the review's `pipeline.layers.review_set`, recomputed
    here rather than imported so that nothing is written into that checkout.
    """
    works = {w["id"]: w for w in json.loads(
        (review / "viz/package/works.json").read_text(encoding="utf-8"))}
    traditions = json.loads((review / "viz/package/traditions.json").read_text(encoding="utf-8"))
    clusters = json.loads((review / "viz/package/clusters.json").read_text(encoding="utf-8"))

    listed = set(re.findall(
        r"^\| (W\d+) \|",
        (review / "analysis/review_records.md").read_text(encoding="utf-8"), re.M))
    rules = yaml.safe_load((review / "config/core_removals.yaml").read_text(encoding="utf-8"))
    listed |= {r["work_id"] for r in rules["removals"] if r["reason"] == "removed: review record"}
    db = sqlite3.connect(f"file:{(review / 'data/review.db').as_posix()}?mode=ro&immutable=1", uri=True)
    listed |= {w for (w,) in db.execute("SELECT work_id FROM works WHERE type='book-review'")}
    db.close()
    listed -= {r["work_id"] for r in rules.get("restorations") or []}

    inactive = {i for i, w in works.items() if w.get("inactive_seed")}
    kept = set(works) - inactive - listed - {JOURNAL_TITLED}
    # Grouped by tradition so that works cited together share a batch, which
    # keeps the double counting between batches small.
    ordered = sorted(kept, key=lambda i: (sorted(works[i]["traditions"])[0], i))
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "population.json").write_text(json.dumps({
        "works": [{"id": i, "traditions": works[i]["traditions"]} for i in ordered],
        "traditions": [{k: t[k] for k in ("id", "name", "cluster")} for t in traditions],
        "clusters": [{k: c[k] for k in ("number", "name")} for c in clusters],
    }), encoding="utf-8")
    print(f"included {len(works)}; inactive {len(inactive)}; review records "
          f"{len(listed & set(works))} (overlap {len(listed & inactive)}); "
          f"{JOURNAL_TITLED} among included: {JOURNAL_TITLED in works}")
    print(f"POPULATION {len(kept)}; batches of {BATCH}: {-(-len(kept) // BATCH)}")


def load_population() -> dict:
    return json.loads((OUT / "population.json").read_text(encoding="utf-8"))


def batches() -> list[list[str]]:
    ids = [w["id"] for w in load_population()["works"]]
    return [ids[i:i + BATCH] for i in range(0, len(ids), BATCH)]


FIELDS = ("id,ids,type,publication_date,publication_date_precision,created_date,"
          "primary_location,locations,primary_topic,referenced_works")


def census_params(batch: list[str], cursor: str = "*") -> dict:
    """Records, not counts: `group_by` refuses dates (HTTP 400, "Cannot group by
    date, number, or search fields"), so weeks have to come from the works."""
    return {
        "filter": f"cites:{'|'.join(batch)},{window_filter()}",
        "select": FIELDS, "sort": "publication_date:asc",
        "per_page": PER_PAGE, "cursor": cursor,
    }


def first_pages(ledger: Ledger) -> bool:
    """Page one of every batch, which is also the exact size of the census.

    True when the whole census plus the reserve fits under the stop line.
    """
    todo = batches()
    # Alone first: if 100 ids or 200 a page is refused, one call says so.
    head = ledger.get("census", census_params(todo[0]))
    print("batch 0:", {k: head["meta"].get(k) for k in ("count", "per_page", "cost_usd")},
          "records", len(head["results"]), flush=True)
    if head["meta"]["per_page"] != PER_PAGE:
        sys.exit("per_page was not honoured; stopping")
    with ThreadPoolExecutor(WORKERS) as pool:
        pages = list(pool.map(lambda b: ledger.get("census", census_params(b)), todo))
    counts = [p["meta"]["count"] for p in pages]
    remaining = sum(max(0, -(-c // PER_PAGE) - 1) for c in counts)
    projected = ledger.calls + remaining + RESERVE
    print(f"citing works summed over {len(counts)} batches (double counted): {sum(counts)}; "
          f"per batch min {min(counts)}, median {sorted(counts)[len(counts) // 2]}, max {max(counts)}")
    print(f"pages left {remaining}; projected total {projected} of {STOP} "
          f"(includes {RESERVE} reserved)")
    return projected <= STOP


def batch_pages(ledger: Ledger, batch: list[str]) -> list[dict]:
    """Every page of one batch, following the cursor. Free where already stored."""
    pages, cursor = [], "*"
    while cursor:
        page = ledger.get("census", census_params(batch, cursor))
        if not page["results"]:
            break
        pages.append(page)
        if sum(len(q["results"]) for q in pages) >= page["meta"]["count"]:
            break
        cursor = page["meta"].get("next_cursor")
    return pages


def corpus_params(batch: list[str]) -> dict:
    return {"filter": f"ids.openalex:{'|'.join(batch)}",
            "select": "id,primary_location", "per_page": BATCH}


def collect(ledger: Ledger) -> None:
    """The rest of the census, and the population looked up by id.

    The lookup answers two questions at once: which ids OpenAlex has merged or
    deleted since the review was built, and which venues the corpus sits in.
    """
    if not first_pages(ledger):
        sys.exit("the census does not fit under the stop line; report before going on")
    todo = batches()
    with ThreadPoolExecutor(WORKERS) as pool:
        lookups = [pool.submit(ledger.get, "corpus", corpus_params(b)) for b in todo]
        census = [pool.submit(batch_pages, ledger, b) for b in todo]
        found = {w["id"].rsplit("/", 1)[1] for f in lookups for w in f.result()["results"]}
        short = 0
        for f in census:
            pages = f.result()
            got = {w["id"] for q in pages for w in q["results"]}
            short += abs(pages[0]["meta"]["count"] - len(got))
    wanted = {i for b in todo for i in b}
    print(f"population ids answered under their own id: {len(found & wanted)} of {len(wanted)}; "
          f"answered under another id: {len(found - wanted)}")
    print(f"records missing against the counts OpenAlex stated: {short}")


def short(url: str | None) -> str:
    return (url or "").rsplit("/", 1)[-1]


def source_of(work: dict) -> dict:
    return (work.get("primary_location") or {}).get("source") or {}


def stored_census(ledger: Ledger) -> dict[str, dict]:
    """Every distinct citing work, once, with the number of batches that
    returned it: the size of the double count this removes."""
    census: dict[str, dict] = {}
    for b in batches():
        for q in batch_pages(ledger, b):
            for w in q["results"]:
                census.setdefault(short(w["id"]), w | {"batches": 0})["batches"] += 1
    return census


def current_ids(ledger: Ledger) -> dict[str, str | None]:
    """population id -> the id OpenAlex uses for it now, None when it has none.

    A merged work is cited under its new id, so counting overlaps with the old
    one would score every paper that cites it too low.
    """
    now: dict[str, str | None] = {}
    lost = []
    for b in batches():
        answered = {short(w["id"]) for w in ledger.get("corpus", corpus_params(b))["results"]}
        now.update({i: i for i in b if i in answered})
        lost += [i for i in b if i not in answered]
    with ThreadPoolExecutor(WORKERS) as pool:
        for i, body in zip(lost, pool.map(
                lambda i: ledger.get("corpus", corpus_params([i])), lost)):
            now[i] = short(body["results"][0]["id"]) if body["results"] else None
    return now


def ranked_venues(ledger: Ledger) -> list[tuple[str, str, int]]:
    """Venues of the review's corpus, most works first. Repositories are left
    out: arXiv is a place papers are deposited, not a venue that selects them."""
    n: Counter = Counter()
    names = {}
    for b in batches():
        for w in ledger.get("corpus", corpus_params(b))["results"]:
            src = source_of(w)
            if src and src.get("type") != "repository":
                n[short(src["id"])] += 1
                names[short(src["id"])] = src["display_name"]
    return [(i, names[i], c) for i, c in sorted(n.items(), key=lambda x: (-x[1], x[0]))]


def collector_journals() -> list[str]:
    doc = yaml.safe_load((ROOT / "vocab/sources/journals.yaml").read_text(encoding="utf-8"))
    return [j["id"] for j in doc["sources"] if j.get("include", True)]


def weeks() -> list[tuple[date, date]]:
    return [(START + timedelta(days=7 * i), START + timedelta(days=7 * i + 6)) for i in range(WEEKS)]


def venue_sets(ledger: Ledger) -> dict[str, list[str]]:
    ranked = [i for i, _, _ in ranked_venues(ledger)]
    return {"top30": ranked[:30], "top100": ranked[:100], "collector": collector_journals()}


def volume_params(ids: list[str], week: tuple[date, date]) -> dict:
    return {"filter": f"primary_location.source.id:{'|'.join(ids)},"
                      f"from_publication_date:{week[0]},to_publication_date:{week[1]}",
            "select": "id", "per_page": 1}


def venues(ledger: Ledger) -> None:
    """How much each set of venues publishes a week, whatever it cites."""
    sets = venue_sets(ledger)
    jobs = [(name, w) for name in sets for w in weeks()]
    with ThreadPoolExecutor(WORKERS) as pool:
        got = list(pool.map(lambda j: ledger.get(
            "volume", volume_params(sets[j[0]], j[1]))["meta"]["count"], jobs))
    for name in sets:
        print(name, len(sets[name]), [c for (n, _), c in zip(jobs, got) if n == name])
    print("no linked references / all:", blind(ledger))
    print("ids now:", Counter("gone" if n is None else "same" if i == n else "merged"
                              for i, n in current_ids(ledger).items()))


def no_reference_params(ids: list[str], empty: bool) -> dict:
    """Works no citation-based definition can see: OpenAlex links them to nothing.
    Over the settled weeks only, where a missing list is not just a late one."""
    end = LAST_SUNDAY - timedelta(days=7 * LAGGED_WEEKS)
    none = ",referenced_works_count:0" if empty else ""
    return {"filter": f"primary_location.source.id:{'|'.join(ids)},"
                      f"from_publication_date:{START},to_publication_date:{end}{none}",
            "select": "id", "per_page": 1}


ARXIV_SOURCE = "S4306400194"


def blind(ledger: Ledger) -> dict[str, tuple[int, int]]:
    """venue set -> (works with no linked reference, all works), settled weeks."""
    sets = venue_sets(ledger) | {"arxiv": [ARXIV_SOURCE]}
    return {name: tuple(ledger.get("blind", no_reference_params(ids, e))["meta"]["count"]
                        for e in (True, False)) for name, ids in sets.items()}


ARXIV_NS = {"a": "http://www.w3.org/2005/Atom", "o": "http://a9.com/-/spec/opensearch/1.1/",
            "x": "http://arxiv.org/schemas/atom"}


def arxiv_get(params: dict) -> ElementTree.Element:
    """arXiv's own API: OpenAlex does not carry arXiv categories. One request at
    a time and five seconds apart, as the collector does. Not OpenAlex calls."""
    digest = hashlib.sha256(json.dumps(params, sort_keys=True).encode()).hexdigest()[:20]
    target = RAW / f"arxiv-{digest}.xml"
    if not target.exists():
        for attempt in range(4):
            time.sleep(5 * (attempt + 1))
            response = httpx.get("https://export.arxiv.org/api/query", params=params, timeout=90)
            if response.status_code == 200 and b"<feed" in response.content:
                target.write_bytes(response.content)
                break
        else:
            raise RuntimeError(f"arXiv answered HTTP {response.status_code}")
    return ElementTree.fromstring(target.read_bytes())


def arxiv_id(work: dict) -> str | None:
    url = (work.get("ids") or {}).get("arxiv")
    return re.sub(r"v\d+$", "", url.split("/abs/")[1]) if url and "/abs/" in url else None


def collector_categories() -> list[str]:
    doc = yaml.safe_load((ROOT / "config/pipeline.yaml").read_text(encoding="utf-8"))
    return doc["arxiv"]["categories"]


def arxiv_step(ledger: Ledger) -> None:
    """Categories of the census papers on arXiv, and what the categories hold."""
    ids = sorted({a for a in map(arxiv_id, stored_census(ledger).values()) if a})
    found: dict[str, dict] = {}
    for i in range(0, len(ids), 200):
        feed = arxiv_get({"id_list": ",".join(ids[i:i + 200]), "max_results": 200})
        for e in feed.findall("a:entry", ARXIV_NS):
            m = re.search(r"/abs/(.+?)(v\d+)?$", e.findtext("a:id", "", ARXIV_NS))
            if m:
                found[m.group(1)] = {
                    "categories": [c.get("term") for c in e.findall("a:category", ARXIV_NS)],
                    "submitted": e.findtext("a:published", "", ARXIV_NS)[:10]}
    any_of = " OR ".join(f"cat:{c}" for c in collector_categories())
    weekly = []
    for a, b in weeks():
        feed = arxiv_get({"search_query": f"({any_of}) AND submittedDate:"
                          f"[{a:%Y%m%d}0000 TO {b:%Y%m%d}2359]", "max_results": 1})
        weekly.append(int(feed.findtext("o:totalResults", "0", ARXIV_NS)))
    (OUT / "arxiv.json").write_text(
        json.dumps({"asked": len(ids), "papers": found, "weekly": weekly}), encoding="utf-8")
    print(f"arXiv ids in the census {len(ids)}; answered {len(found)}; weekly {weekly}")


KS = (1, 2, 3, 5)
RESEARCH = {"article", "review", "preprint", "conference-paper", "book-chapter"}


def spread(values: list[float]) -> dict:
    """Quartiles and range over the settled weeks only."""
    q = statistics.quantiles(values, n=4, method="inclusive")
    return {"p25": q[0], "p50": q[1], "p75": q[2], "min": min(values), "max": max(values)}


def analyse(ledger: Ledger) -> None:
    pop = load_population()
    now = current_ids(ledger)
    traditions_of: dict[str, set[str]] = {}
    for w in pop["works"]:
        if now[w["id"]]:
            traditions_of.setdefault(now[w["id"]], set()).update(w["traditions"])
    cluster_of = {t["id"]: t["cluster"] for t in pop["traditions"]}
    settled = range(WEEKS - LAGGED_WEEKS)
    census = stored_census(ledger)
    sets = {k: set(v) for k, v in venue_sets(ledger).items()}
    arxiv = json.loads((OUT / "arxiv.json").read_text(encoding="utf-8"))
    categories = set(collector_categories())

    rows = []
    for wid, w in census.items():
        hits = {short(x) for x in w["referenced_works"]} & traditions_of.keys()
        per_tradition = Counter(t for h in hits for t in traditions_of[h])
        day = date.fromisoformat(w["publication_date"])
        paper = arxiv["papers"].get(arxiv_id(w) or "")
        rows.append({
            "id": wid, "k": len(hits), "hits": hits, "batches": w["batches"], "week": (day - START).days // 7, "day": day,
            "precision": w["publication_date_precision"], "type": w["type"],
            "traditions": per_tradition, "source": short(source_of(w).get("id")),
            "source_name": source_of(w).get("display_name"),
            "in_arxiv": bool(paper and categories & set(paper["categories"])),
            "on_arxiv": arxiv_id(w) is not None,
            "field": ((w.get("primary_topic") or {}).get("field") or {}).get("display_name"),
            "lag": (date.fromisoformat(w["created_date"][:10]) - day).days,
        })

    def weekly(keep) -> list[int]:
        n = Counter(r["week"] for r in rows if keep(r))
        return [n[i] for i in range(WEEKS)]

    def summary(series: list[int]) -> dict:
        return {"weekly": series, "settled": spread([series[i] for i in settled]),
                "lagged": series[WEEKS - LAGGED_WEEKS:]}

    out: dict = {
        "population": len(pop["works"]),
        "ids": {"unchanged": sum(i == n for i, n in now.items()),
                "merged": sum(n is not None and i != n for i, n in now.items()),
                "gone": sum(n is None for n in now.values()),
                "distinct_now": len(traditions_of)},
        "window": [str(START), str(LAST_SUNDAY)],
        "summed_over_batches": sum(r["batches"] for r in rows),
        "distinct": len(rows),
        "zero_overlap_after_fetch": sum(r["k"] == 0 for r in rows),
        "in_population": sum(r["id"] in traditions_of for r in rows),
        "precision": Counter(str(r["precision"]) for r in rows),
        "types": Counter(r["type"] for r in rows),
        "d1": {}, "breadth": {}, "traditions": {}, "clusters": {}, "d2": {}, "d3": {},
    }
    summed: Counter = Counter()
    for r in rows:
        summed[r["week"]] += r["batches"]
    out["summed_weekly"] = summary([summed[i] for i in range(WEEKS)])
    # The same total from the other side: walk each paper's reference list and
    # count the batches it lands in, never looking at which batch returned it.
    # Two merged ids can be one work now and still sit in two batches.
    home: dict[str, set[int]] = {}
    for n, b in enumerate(batches()):
        for i in b:
            if now[i]:
                home.setdefault(now[i], set()).add(n)
    out["check_batches_from_references"] = sum(
        len(set().union(*(home[h] for h in r["hits"]))) for r in rows)
    cited: Counter = Counter(h for r in rows for h in r["hits"])
    famous = {i for i, _ in cited.most_common(100)}
    single = [r for r in rows if r["k"] == 1 and r["week"] in settled]
    out["single_hit"] = {"works": len(single), "on_100_most_cited": sum(
        bool(r["hits"] & famous) for r in single), "corpus_cited_at_all": len(cited)}
    mature = [r for r in rows if r["week"] in settled]
    lags = sorted(r["lag"] for r in mature)
    out["lag_days"] = {q: lags[int(len(lags) * q / 100)] for q in (50, 75, 90, 95)}

    volumes = {name: [ledger.get("volume", volume_params(venue_sets(ledger)[name], w))["meta"]["count"]
                      for w in weeks()] for name in sets}
    for k in KS:
        inside = [r for r in rows if r["k"] >= k]
        old = [r for r in inside if r["week"] in settled]
        days = Counter(r["day"] for r in old if r["precision"] == "day")
        every = [START + timedelta(days=i) for i in range(7 * len(settled))]
        out["d1"][k] = {
            "all": summary(weekly(lambda r: r["k"] >= k)),
            "research": summary(weekly(lambda r: r["k"] >= k and r["type"] in RESEARCH)),
            "day_precision": summary(weekly(lambda r: r["k"] >= k and r["precision"] == "day")),
            "weekday": spread([days[d] for d in every if d.weekday() < 5]),
            "weekend": spread([days[d] for d in every if d.weekday() >= 5]),
            "fields": Counter(str(r["field"]) for r in old).most_common(8),
            "venues": Counter(str(r["source_name"]) for r in old).most_common(10),
            "settled_total": len(old),
        }
        daily: dict[date, set] = {d: set() for d in every}
        for r in old:
            if r["precision"] == "day":
                daily[r["day"]] |= {t for t, n in r["traditions"].items() if n >= k}
        out["d1"][k]["weekday_traditions"] = spread(
            [len(daily[d]) for d in every if d.weekday() < 5])
        out["d1"][k]["weekend_traditions"] = spread(
            [len(daily[d]) for d in every if d.weekday() >= 5])
        # A paper belongs to a tradition when it cites at least k of *that
        # tradition's* works; k spread over several does not count for any.
        table = {t: [0] * WEEKS for t in cluster_of}
        blocks = {c["number"]: [0] * WEEKS for c in pop["clusters"]}
        share: Counter = Counter()
        for r in inside:
            mine = {t for t, n in r["traditions"].items() if n >= k}
            for t in mine:
                table[t][r["week"]] += 1
            for c in {cluster_of[t] for t in mine}:
                blocks[c][r["week"]] += 1
            if r["week"] in settled:
                top = max(r["traditions"].values())
                lead = [t for t, n in r["traditions"].items() if n == top]
                for t in lead:
                    share[t] += 1 / len(lead)
        present = [sum(table[t][i] > 0 for t in table) for i in range(WEEKS)]
        out["breadth"][k] = {"present": summary(present),
                             "never": [t for t in table if not any(table[t][i] for i in settled)]}
        out["traditions"][k] = {t: spread([v[i] for i in settled]) for t, v in table.items()}
        out["clusters"][k] = {c: summary(v) for c, v in blocks.items()}
        total = sum(share.values())
        lead_clusters: Counter = Counter()
        for t, n in share.items():
            lead_clusters[cluster_of[t]] += n / total
        out["breadth"][k]["lead_tradition_share"] = [
            (t, n / total) for t, n in share.most_common(5)]
        out["breadth"][k]["lead_cluster_share"] = dict(lead_clusters)

        def cross(name: str) -> dict:
            both = weekly(lambda r: r["k"] >= k and r["source"] in sets[name])
            n = sum(both[i] for i in settled)
            return {"weekly": summary(both), "both": n,
                    "of_venues": n / sum(volumes[name][i] for i in settled), "of_d1": n / len(old)}
        out["d2"][k] = {name: cross(name) for name in ("top30", "top100")}
        journals = [r for r in old if r["source"] in sets["collector"]]
        papers = [r for r in old if r["in_arxiv"]]
        first, last = START, START + timedelta(days=7 * len(settled) - 1)
        by_submission = {a for r in inside if (a := arxiv_id(census[r["id"]])) in arxiv["papers"]
                         and categories & set(arxiv["papers"][a]["categories"])
                         and str(first) <= arxiv["papers"][a]["submitted"] <= str(last)}
        out["d3"][k] = {
            "d1": len(old), "journals": len(journals), "arxiv": len(papers),
            "seen": len({r["id"] for r in journals + papers}),
            "journal_rate": len(journals) / sum(volumes["collector"][i] for i in settled),
            "arxiv_by_submission": len(by_submission),
            "arxiv_rate": len(by_submission) / sum(arxiv["weekly"][i] for i in settled),
            "collector_rate": (len(journals) + len(by_submission)) / sum(
                volumes["collector"][i] + arxiv["weekly"][i] for i in settled),
            "d1_on_arxiv_any_category": sum(r["on_arxiv"] for r in old),
        }
    out["volumes"] = {n: summary(v) for n, v in (volumes | {"arxiv": arxiv["weekly"]}).items()}
    out["blind"] = blind(ledger)
    ranked = ranked_venues(ledger)
    out["corpus_venues"] = {"with_venue": sum(c for _, _, c in ranked), "distinct": len(ranked),
                            "top30": sum(c for _, _, c in ranked[:30]),
                            "top100": sum(c for _, _, c in ranked[:100]),
                            "names": [(n, c) for _, n, c in ranked[:30]],
                            "collector_in_top100": len(sets["top100"] & sets["collector"])}
    out["calls"] = {"total": ledger.calls, "cost_usd": round(ledger.cost, 4)}
    (OUT / "result.json").write_text(json.dumps(out, indent=1, default=str), encoding="utf-8")
    print("wrote", OUT / "result.json")


def table(head: list[str], body: list[list]) -> str:
    return "\n".join("| " + " | ".join(str(c) for c in line) + " |" for line in
                     [head, ["---"] + ["---:"] * (len(head) - 1), *body]) + "\n"


def num(x: float) -> str:
    return f"{x:,.0f}" if float(x).is_integer() else f"{x:,.1f}"


def tables() -> None:
    """The report's tables, from result.json, so no figure is typed by hand."""
    o = json.loads((OUT / "result.json").read_text(encoding="utf-8"))
    pop = load_population()
    names = {t["id"]: (t["cluster"], t["name"]) for t in pop["traditions"]}
    ks = [str(k) for k in KS]

    def line(s: dict) -> list[str]:
        q = s["settled"]
        return [num(q["p50"]), f"{num(q['p25'])}-{num(q['p75'])}", f"{num(q['min'])}-{num(q['max'])}",
                *map(num, s["lagged"])]

    head = ["", "median", "p25-p75", "min-max", "w24*", "w25*", "w26*"]
    parts = {
        "weekly": table(head, [[f"D1 k>={k}, {label}", *line(o["d1"][k][key])] for k in ks for key, label
                               in (("all", "all types"), ("research", "research types"))]
                        + [[f"D2 {n}, whatever it cites", *line(o["volumes"][n])] for n in ("top30", "top100")]
                        + [[f"D1 k>={k} and D2 {n}", *line(o["d2"][k][n]["weekly"])]
                           for n in ("top30", "top100") for k in ks]),
        "double": table(head, [["summed over batches", *line(o["summed_weekly"])],
                               ["distinct works (k>=1)", *line(o["d1"]["1"]["all"])]]),
        "daily": table(["", "weekday median", "weekday min", "weekend median", "weekend min",
                        "traditions, weekday median", "traditions, weekend median"],
                       [[f"D1 k>={k}"] + [num(o["d1"][k][a][b]) for a, b in (
                           ("weekday", "p50"), ("weekday", "min"), ("weekend", "p50"), ("weekend", "min"),
                           ("weekday_traditions", "p50"), ("weekend_traditions", "p50"))] for k in ks]),
        "breadth": table(["traditions with a paper that week, of 35", *head[1:]],
                         [[f"k>={k}", *line(o["breadth"][k]["present"])] for k in ks]),
        "clusters": table(["cluster", *(f"k>={k} median (p25-p75)" for k in ks),
                           *(f"lead share k>={k}" for k in ks)],
                          [[f"{c['number']}. {c['name']}",
                            *(f"{num(o['clusters'][k][str(c['number'])]['settled']['p50'])} "
                              f"({num(o['clusters'][k][str(c['number'])]['settled']['p25'])}-"
                              f"{num(o['clusters'][k][str(c['number'])]['settled']['p75'])})" for k in ks),
                            *(f"{o['breadth'][k]['lead_cluster_share'][str(c['number'])]:.0%}" for k in ks)]
                           for c in pop["clusters"]]),
        "traditions": table(["tradition (cluster)", *(f"k>={k}" for k in ks)],
                            [[f"{names[t][1]} ({names[t][0]})",
                              *(" / ".join(num(o["traditions"][k][t][q]) for q in ("p25", "p50", "p75"))
                                for k in ks)] for t in sorted(names, key=lambda t: names[t])]),
        "cross": table(["", "share of D1 inside top30", "share of D1 inside top100",
                        "share of top30 inside D1", "share of top100 inside D1"],
                       [[f"k>={k}", *(f"{o['d2'][k][n][f]:.1%}" for f in ("of_d1", "of_venues")
                                      for n in ("top30", "top100"))] for k in ks]),
        "d3": table(["", "D1 works", "seen by the collector", "of D1", "via 96 journals", "via 7 categories",
                     "D1 share of the journals", "D1 share of the categories", "D1 share of both"],
                    [[f"k>={k}", num(d["d1"]), num(d["seen"]), f"{d['seen'] / d['d1']:.1%}",
                      num(d["journals"]), num(d["arxiv"]), f"{d['journal_rate']:.1%}",
                      f"{d['arxiv_rate']:.1%}", f"{d['collector_rate']:.1%}"]
                     for k in ks for d in [o["d3"][k]]]),
        "series": table(["week starting", *(f"k>={k}" for k in ks), "D2 top30", "D2 top100"],
                        [[f"{a}{'*' if i >= WEEKS - LAGGED_WEEKS else ''}",
                          *(num(o["d1"][k]["all"]["weekly"][i]) for k in ks),
                          *(num(o["volumes"][n]["weekly"][i]) for n in ("top30", "top100"))]
                         for i, (a, _) in enumerate(weeks())]),
    }
    target = OUT / "tables.json"
    target.write_text(json.dumps(parts), encoding="utf-8")
    print("wrote", target)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("step", choices=["population", "first-pages", "collect", "venues", "arxiv", "analyse", "tables"])
    parser.add_argument("--review", type=Path)
    args = parser.parse_args()
    if args.step == "population":
        population(args.review)
        return
    if args.step == "tables":
        tables()
        return
    ledger = Ledger()
    if args.step == "first-pages":
        print("fits" if first_pages(ledger) else "DOES NOT FIT - stop and report")
    else:
        {"collect": collect, "venues": venues, "arxiv": arxiv_step, "analyse": analyse}[args.step](ledger)
    print(f"calls {ledger.calls}, cost ${ledger.cost:.4f}")


if __name__ == "__main__":
    main()
