# A gate that reads the abstract, and how far it agrees with the operator

What issue #9 asked for, made with `scripts/scope_gate.py` and `pipeline/scope_gate.py`. This part
was written on 2026-12-28, **before any of the 80 papers was judged and before the model was asked
about any of them**. Results are added below it and do not change it.

## Why

Citation overlap (`docs/scope-judgement.md`) and the traditions a paper cites
(`docs/tradition-scope.md`) both failed to separate the papers that belong. Both come from the
reference list, which says where a paper descends from and not what it is about.

## The criteria

Registered in the issue. A paper is in when **both** hold:

- **A.** It is about the built environment: buildings, neighborhoods, cities, or the spatial
  networks that people move through.
- **B.** It has a finding on what people actually did in that environment, or on what they think:
  not only a method, a framework or a conceptual argument.

The issue states them in Korean; the English is a translation. The page shows both, the prompt the
English. They are constants in `pipeline/scope_gate.py`, so no edit of the prompt can change them.
Two leanings the operator wrote in #7, about qualitative work and about education and cognitive
science, are taste and not scope. They are not in the gate.

Settled here, on the page and in the prompt alike, because the issue does not say:

- **A and B are answered on their own.** When A is no, B is answered for whatever setting the paper
  does study. This cannot change "A and B"; it keeps an error on A from also counting on B.
- **What the title and abstract do not show is a no.** There is no "cannot tell".

## The sample

- Pool: the 14,921 research-type papers of the 26 weeks of #2 that cite three or more works of the
  review, less 418 seen before: those judged in #6 and those whose titles were shown in #7. That
  leaves **14,503**. Citing three or more only collects candidates; it decides nothing here.
- **80 papers**, three or four a week, at random, seed `20261229`.
- **14 papers were passed over for want of an abstract** and the next in the random order taken.
  Under 200 characters counts as none. OpenAlex was asked first, then Crossref.
- Each week's papers are divided so that there are **40 to tune on and 40 sealed**, mixed on the
  page in a random order. The page does not tell the operator which is which.

## Who sees what

- **The model** sees the title and abstract. No references, k, tradition or venue.
- **The operator** sees the same, plus a Korean translation by Claude. Venue and authors are left
  out so that both judge from the same evidence. The operator answers A, then B, is told what the
  two come to, and is then asked whether they would run the paper whatever that is.
- **Whoever tunes the prompt** (Claude) does not open the sealed titles, abstracts or judgements
  before the freeze. The script refuses the sealed half until then. The page saves the halves as
  two files so that the second can be held back.
- All 80 are judged before any answer of the model is shown, so that seeing them cannot move the
  operator's standard.

## Tuning and freezing

- The first prompt is `scope/gate@0.1.0`. **At most two edits**, `0.2.0` and `0.3.0`, each with its
  reason written here. If a third looks necessary, work stops and is reported.
- Freezing writes `runs/labels/scope_gate_freeze.json`: the prompt's hash, the model, and the
  SHA-256 of the sealed OpenAlex ids, sorted, one to a line. As drawn, that hash is
  `6f6b2490f2e044208d6cd2b7744d1c131e082761cf8807149390e49467dc537b`.
- The sealed half is then run once, and the prompt is not edited afterwards.

## Scoring

- **Headline: the sealed 40**, "A and B" of the operator against "A and B" of the model: share
  agreeing with its Wilson interval, and Cohen's kappa with a bootstrap interval.
- A and B each scored the same way, to show which sentence is at fault.
- The tuning 40 are reported apart, named as the sample the prompt was fitted to.
- Every disagreement is listed with the model's reasons. So is every paper where the operator's own
  "A and B" differs from whether they would run it: there the criteria failed, not the prompt.
- No pass mark was registered. With 40 papers the intervals will be wide.

## Papers without an abstract

**They are carried unjudged, in a list of their own**, as `Also published today` does in
urban-currents. The gate reads abstracts, so it cannot judge them. Calling them out of scope would
drop whole publishers that do not release abstracts. Judging them by title would be a second gate
that this sample does not test. They were 14 of the 94 papers reached in the draw, 15%, so about 80
of the 535 a week: a long list, and how to show it is left to the issue that builds it.

## Abstracts are sent to a model

The gate sends titles and abstracts to the provider set under `llm` in `config/pipeline.yaml`.
**This is how the service is designed to run**, by the operator's decision in issue #9. It is
looser than the "leaves the device" wording of #6. Abstracts are still never committed or published.

---

# Results

## Tuning: two edits, written before the sealed half was opened

All 80 papers had been judged. The tuning half only:

| prompt | A and B | kappa | A | B |
| --- | ---: | ---: | ---: | ---: |
| `0.1.0` | 29/40 | 0.444 | 35/40 | 26/40 |
| `0.2.0` | 32/40 | 0.595 | 32/40 | 31/40 |
| `0.3.0` | 32/40 | 0.595 | 33/40 | 31/40 |

- **`0.2.0`.** Most of the disagreement was on B. The model said no to reviews and to interview
  studies that also offer a framework, and yes to house prices, to marmosets and to simulated
  survey answers. The edit says that people are human, that a framework beside a finding is still a
  finding, that a review can report one, and that prices and measures computed from maps are not by
  themselves behavior. For A it said that a place which only locates the data is not enough.
- **`0.3.0`.** That sentence on A was too narrow: it lost a study of the residents of a coastal
  district and a facility-location paper. It was replaced: residents studied as residents count, and
  so does where facilities go; a wide region, a landscape, a laboratory or a digital space does not.

Both edits are spent and no third is asked for, because what is left on "A and B" is mostly not the
prompt's to fix. Skin-cancer rates by state, park access computed from maps, and a
facility-location tool with no user study were each judged a yes on B, which the sentence as
written does not support. Of two similar park-access papers one was judged yes on B and the other
no. Bending the prompt to those answers would have rewritten the criterion by the back door.

`0.3.0` is frozen: level with `0.2.0` on "A and B" and one better on A.
