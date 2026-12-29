# The papers whose abstract is missing

Issue #24. In the journals of the whitelist, 1,129 of the 5,198 papers citing three or more works of
the review in 26 weeks (22%) had no abstract for the scope gate to read, and 1,050 of those are
Elsevier's. This is what other sources hold for them. Measured on 2026-12-29 with
`scripts/missing_abstracts.py`, over **all 1,129 papers and not a sample**.

**Three free sources together fill 92 of the 1,129 (8%), and 69 of Elsevier's 1,050 (7%). The hole
stays.** With what could be put to the gate, the weekly median goes from 75 to **77** (62 to 100).

## No exception for a publisher

The operator considered letting Elsevier's papers in without an abstract, because the publisher is a
good one, and decided against it on 2026-12-29. The reasons, because it will be proposed again:

- **A missing abstract is a policy on distribution and no sign of quality.** One paper of *Cities*
  (`10.1016/j.cities.2025.106122`) has no abstract in OpenAlex and has one in Semantic Scholar. The
  paper and the publisher are the same; only the database differs.
- **The gate asks about scope (A and B), not about quality.** Letting a publisher stand in for it
  would not bring in 1,050 good papers but 1,050 papers whose scope nobody judged. In #13 the gate
  let through a laboratory study, a survey on medical marijuana and records with nothing but a title.
  Papers let in unjudged keep every such error and add volume.
- **Elsevier is the largest publisher among what passes**, so the exception would wave the largest
  block through unjudged.

The figures below do not change this. That the other sources do not fill the hole makes the hole
larger, not the exception safer: of the Elsevier papers that could be read, about half are out of
scope.

## Coverage

An abstract counts when it has at least 200 characters, as in #9.

| filled by | all, 1,129 | Elsevier, 1,050 |
|---|---:|---:|
| Semantic Scholar and Europe PMC | 59 (5.2%) | 56 (5.3%) |
| Europe PMC only | 18 (1.6%) | 1 (0.1%) |
| Semantic Scholar only | 15 (1.3%) | 12 (1.1%) |
| Crossref, alone or with another | 0 | 0 |
| **nowhere** | **1,037 (91.9%)** | **981 (93.4%)** |

- **Semantic Scholar knows 1,117 of the 1,129 papers and has an abstract for 74.** It marks 65
  others as elided by the publisher; only one of those is Elsevier's.
- **Europe PMC knows 84 and has an abstract for 77**, all of them from PubMed. It helps where a
  journal is indexed there, which for the built environment is seldom.
- **Crossref adds nothing, and could not have.** #18 had already asked it wherever OpenAlex had no
  abstract, and it filled none of the 1,129. What publishers deposit there is in OpenAlex already.
- Of the 15 that only Semantic Scholar has, 11 carry an arXiv id. **That abstract is likely the
  preprint's**, and so it is with the *Cities* paper above: Semantic Scholar holds it with an arXiv id
  and the year 2024, before the journal's DOI.
- Older papers are filled more often, 24 of 223 in the first five weeks against 8 of 214 in weeks 21
  to 25, but still only 11%. Waiting helps a little and will not close the hole.

### What is left, 1,037

By publisher: Elsevier 981, Springer 41, Palgrave Macmillan 6, Frontiers 3, MDPI 2, Taylor & Francis 2,
Routledge 1, University of Chicago Press 1. In 53 journals; the largest:

| journal | left | of its papers |
|---|---:|---:|
| Cities | 160 | 299 |
| Sustainable Cities and Society | 111 | 163 |
| Building and Environment | 68 | 102 |
| Journal of Transport Geography | 64 | 114 |
| Travel Behaviour and Society | 56 | 78 |
| Urban Forestry & Urban Greening | 50 | 107 |
| Transport Policy | 47 | 78 |
| Applied Geography | 47 | 66 |
| Transportation Research Part A | 42 | 91 |
| Transportation Research Part D | 40 | 68 |
| Journal of Environmental Psychology | 34 | 73 |
| Habitat International | 34 | 39 |

The 47 of Springer and Palgrave are a different case: Springer Nature has a free API of its own that
`pipeline/collectors/abstracts.py` can already read, given a `SPRINGER_API_KEY`. There is none here.

## The gate, on what was recovered

The frozen `scope/gate@1.0.0`, unchanged. **77 papers were asked, with Europe PMC's text**: 32 in, 45
out, no unusable answer, $0.17 of the $4 allowed.

The 15 that only Semantic Scholar holds were **not** asked, because of its terms (below). The last
row shows the most they could change.

| whitelist of 224 journals | pass in 26 weeks | weekly median | range | that week |
|---|---:|---:|---:|---:|
| as in #18 | 2,007 | 75 | 62–100 | 70 |
| **with the 77** | **2,039** | **77** | 62–100 | 71 |
| if all 15 held back passed too | 2,054 | 78 | 63–100 | 72 |

**Are they another kind of paper? Not that this can show.**

| | in | share (95% interval) |
|---|---:|---|
| had an abstract | 2,007 of 4,069 | 49.3% (47.8–50.9) |
| recovered | 32 of 77 | 41.6% (31.2–52.7) |
| had an abstract, in the same journals | 84 of 171 | 49.1% (41.7–56.6) |
| Elsevier, had an abstract | 588 of 1,064 | 55.3% (52.3–58.2) |
| Elsevier, recovered | 26 of 57 | 45.6% (33.4–58.4) |

The intervals overlap. The recovered ones are also not typical of the rest: they are the papers that
PubMed indexes.

**What a full supply for Elsevier would be worth, as an estimate and not a count**: if the 993 of its
papers that the gate has not read passed at the rate of their own journals, about 510 would, or 19 a
week. That assumes that papers without an open abstract are like those with one.

## Whose text it is, and what may be done with it

Read on 2026-12-29. The abstracts are used for one internal decision, in or out. **They are not
redistributed**: they stay in `runs/missing_abstracts/`, which git ignores, and none is in a commit,
an issue or a pull request.

- **Semantic Scholar.** Its [licence](https://api.semanticscholar.org/license/) allows internal,
  non-commercial research use and forbids to "share" or "transfer" the data "to any third party", and
  tells a user who is unsure not to use it and to ask. The gate's model is a third party's (Google).
  So it was used here to measure coverage, and **no abstract that it alone holds was sent to a model**.
- **Europe PMC.** Its [copyright page](https://europepmc.org/Copyright) refused the automated request,
  so **its terms have not been read**. The text was fetched through its public API and is PubMed's.
- **Crossref.** ["You may use it for any purpose"](https://www.crossref.org/documentation/retrieve-metadata/rest-api/),
  with the reservation that some abstracts may be under the publisher's or author's copyright.
- **Elsevier's own API was not touched**, and no key was made or asked for. If the operator wants to
  use a subscription, the variable would be `ELSEVIER_API_KEY`. Two things to settle first: its
  [policy](https://dev.elsevier.com/policy.html) lets data from the API be stored only "temporarily
  for performance reasons", and whether an abstract from it may go to a third party's model has to be
  asked. The policy does not mention such models.
