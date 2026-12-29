"""Records that are not papers, titles that carry something else, one paper twice (issue #25).

Rules and nothing but rules: no model is asked, and the same record always gets
the same answer. They were set from the 14,921 records of #2 that cite three or
more works of the review, so how they do on others is not known.

Not wired into the daily run. See `docs/record-hygiene.md`.
"""

from __future__ import annotations

import re
from collections import defaultdict
from dataclasses import dataclass
from typing import Iterable, Optional

from .collectors.base import last_name, normalize_doi, normalize_title

MIN_ABSTRACT = 200  # characters, as for the scope gate
TITLE_ONLY_WORDS = 3  # of four words and more, some are papers
SAME_TITLE_WORDS = 4  # "Introduction" twice is not one paper twice
RUN = 5  # words in a row that two abstracts are compared by
SAME_TEXT = 0.6  # share of the shorter abstract's runs; versions had 0.76 and more, others 0.52 and less
ALIKE_TEXT, ALIKE_TITLE = 0.25, 75  # below that: listed for a person, never merged


@dataclass(frozen=True)
class Record:
    id: str
    title: str
    abstract: str = ""
    doi: str = ""
    authors: tuple[str, ...] = ()
    published: str = ""  # ISO date
    in_repository: bool = False


# ---- nothing but a title ------------------------------------------------------


def words(text: str) -> int:
    """Words; a run of Chinese, Japanese or Korean counts one for every two characters."""
    cjk = re.findall(r"[\u3040-\u30ff\u3400-\u9fff\uac00-\ud7af]", text)
    rest = re.sub(r"[\u3040-\u30ff\u3400-\u9fff\uac00-\ud7af]", " ", text)
    return len(re.findall(r"\w+", rest)) + (len(cjk) + 1) // 2


def title_only(record: Record) -> bool:
    """No abstract, and a title too short to say what was studied. Both are needed:
    a short title with an abstract can be judged from the abstract."""
    return len(record.abstract) < MIN_ABSTRACT and words(record.title) <= TITLE_ONLY_WORDS


# ---- a title that carries something else --------------------------------------

_TAILS = [re.compile(p, re.I) for p in (
    # a note on who corresponds, quoted, bracketed or after a stop
    r"[\s.;,|*]*[\[(“\"'‘][^\])”\"'’]*(correspond(ing|ence) (author|to)|correspondencia|autor correspond)[^\])”\"'’]*[\])”\"'’]\s*\.?$",
r"\s*[.;|*†]\s*(corresponding author|correspondence (to|author)|correspondence\s*:|"
    r"autor (de correspondencia|correspondiente))\b.*$",
    r"[\s.;,|(]*(e-?mail\s*:?\s*)?[\w.+-]+@[\w-]+(\.[\w-]+)+\)?\s*$",
    r"\s*[\[(](author(['’]s)? )?accepted (author )?(manuscript|version)[\])]\s*$",
    r"[\s*†‡§]*[*†‡§]$",
    # a column heading that ran into the title; "The Death of the Author" stays
    r"(?<!\bthe)(?<!\ban)(?<!\bof)(?<!\bas)(?<!\band)(?<!\bor)(?<!\bby)(?<!\bfor)\s+Authors?\s*:?$",
)]


def clean_title(title: str) -> str:
    """The title without what was appended to it. The record itself is kept."""
    out = title.strip()
    while True:
        cut = out
        for tail in _TAILS:
            cut = tail.sub("", cut).rstrip()
        if cut == out or not cut:
            return out
        out = cut


# ---- one paper twice ----------------------------------------------------------


def runs(text: str) -> set[tuple[str, ...]]:
    w = normalize_title(text).split()
    return {tuple(w[n:n + RUN]) for n in range(len(w) - RUN + 1)}


def shared_text(a: Record, b: Record) -> Optional[float]:
    """Share of the shorter abstract's runs of words that the other has too."""
    if min(len(a.abstract), len(b.abstract)) < MIN_ABSTRACT:
        return None
    x, y = runs(a.abstract), runs(b.abstract)
    return len(x & y) / min(len(x), len(y)) if x and y else None


def _surnames(r: Record) -> set[str]:
    return {last_name(a) for a in r.authors} - {""}


def same_paper(a: Record, b: Record) -> Optional[str]:
    """Why two records are one paper, or None. A shared author is always needed,
    except for one DOI; a like title alone never is enough."""
    if a.doi and normalize_doi(a.doi) == normalize_doi(b.doi):
        return "doi"
    if not _surnames(a) & _surnames(b):
        return None
    if words(a.title) >= SAME_TITLE_WORDS and normalize_title(a.title) == normalize_title(b.title):
        return "title"
    share = shared_text(a, b)
    return "abstract" if share is not None and share >= SAME_TEXT else None


def alike(a: Record, b: Record) -> bool:
    """Same first author and much in common, yet not one paper by `same_paper`."""
    from rapidfuzz.fuzz import token_sort_ratio
    if same_paper(a, b) or not a.authors or not b.authors or last_name(a.authors[0]) != last_name(b.authors[0]):
        return False
    return ((shared_text(a, b) or 0) >= ALIKE_TEXT
            or bool(a.title and b.title)
            and token_sort_ratio(normalize_title(a.title), normalize_title(b.title)) >= ALIKE_TITLE)


def _pairs(records: list[Record]) -> Iterable[tuple[Record, Record]]:
    """Every pair that shares a DOI, a title or a first author, once."""
    groups: dict[tuple, list[Record]] = defaultdict(list)
    for r in records:
        if r.doi:
            groups["doi", normalize_doi(r.doi)].append(r)
        if r.title:
            groups["title", normalize_title(r.title)].append(r)
        if r.authors and last_name(r.authors[0]):
            groups["author", normalize_title(r.authors[0])].append(r)
    seen = set()
    for some in groups.values():
        for n, a in enumerate(some):
            for b in some[n + 1:]:
                key = tuple(sorted((a.id, b.id)))
                if key not in seen:
                    seen.add(key)
                    yield a, b


def preferred(a: Record, b: Record) -> tuple[Record, Record]:
    """(kept, dropped): the published version before the deposited one, then the
    one with an abstract, then the later one."""
    rank = lambda r: (not r.in_repository, len(r.abstract) >= MIN_ABSTRACT, r.published, r.id)  # noqa: E731
    return (a, b) if rank(a) >= rank(b) else (b, a)


def duplicates(records: list[Record]) -> list[tuple[Record, Record, str]]:
    """(kept, dropped, why) for every pair that is one paper. A record dropped once
    is not dropped again, and what a third version replaces is replaced by the best."""
    found = sorted(((*preferred(a, b), why) for a, b in _pairs(records) if (why := same_paper(a, b))),
                   key=lambda x: (x[0].id, x[1].id))
    dropped: dict[str, tuple[Record, Record, str]] = {}
    for kept, gone, why in found:
        if gone.id not in dropped or preferred(kept, dropped[gone.id][0])[0] is kept:
            dropped[gone.id] = (kept, gone, why)
    return list(dropped.values())


def look_alikes(records: list[Record]) -> list[tuple[Record, Record]]:
    return [(a, b) for a, b in _pairs(records) if alike(a, b)]
