# Which k is on topic: the sample and the rule

The calibration issue #6 asked for, made with `scripts/scope_judgement.py`. This part was
written on 2026-12-27, **before any paper was judged**. Results are added below it and do not
change it.

## Frame

All works of the census in `docs/scope-volume-survey.md` that cite at least one work of the
review and are of a research type (article, review, preprint, conference-paper, book-chapter),
published 2026-06-22 to 2026-12-20: 74,713 papers. All 26 weeks are in the frame, the last
three included, although those are still being indexed.

| band | eligible | drawn |
| --- | ---: | ---: |
| k=1 | 49,749 | 15 |
| k=2 | 10,043 | 30 |
| k=3 | 4,231 | 30 |
| k=4 | 2,596 | 30 |
| k>=5 | 8,094 | 15 |

- **Seed 20261227.** Each band is spread over the 26 weeks as evenly as its size allows and
  drawn at random within a week; every week holds 4 to 6 of the 120 papers. Weeks therefore
  count equally, whatever they published. Papers dated only to a month fall in the week of the 1st.
- **Sample** `3f4c28447d80`. SHA-256 of the key that maps rows to k, fixed before judging:
  `7bb3a3a1eec8c88e07014699a82c6da90983ac72ab5949094f08b7f5945d73c8`.
- **Papers without an abstract are kept in.** Some publishers release none, so leaving them out
  would remove whole journals rather than a random share of papers. OpenAlex was asked first and
  Crossref second; 19 of the 120 have none. They are judged from title, venue and DOI link. The
  cost is that some "no" answers will mean "cannot tell", which is one of the three reasons a
  "no" must carry.

## Blinding

The page holds title, authors, year, venue, type, abstract, DOI and an opaque row id, in a
shuffled order. k, band, week, traditions and clusters are in a separate file that only the
scoring step reads, and it refuses to run until all 120 rows are judged. Both files are ignored
by git, because the page holds publishers' abstracts.

Later on 2026-12-27 the operator asked for Korean titles and abstracts beside the originals.
Claude translated all 120 from row id, title and abstract alone, without the key. Sample, order,
row ids and key are unchanged. The page says that the original counts where the two differ.

## Rule

As registered in issue #6: the lowest k whose band has a "yes" share of at least 0.80, and the
same at 0.70. "I do not know" is outside the denominator. If the two lines point to different k,
the operator decides. The k must keep at least 30 traditions a week.

Three points the issue leaves open were settled here, before any label:

- A band's share is that band's own, not that of everything at or above it.
- A "no" for "cannot tell (abstract lacking)" is a "no" and stays in the denominator. It is
  counted separately.
- A k is adopted only if its 95% Wilson interval overlaps with neither neighbouring band. This is
  the strict reading; with bands of 15 to 30, "not separated" is the likely outcome.

The survey has no table for a cut at 4. Counted the same way, k>=4 has a median of 33 traditions
a week.

## The label set

`runs/labels/k_calibration.jsonl` will be this repository's first. It is **not comparable with any
urban-currents label set**: another subject and another question. Its rows say so and name their
sampling, `k_band_week_stratified`. The registry in `pipeline/labeling.py` (`sampling_of`,
`assert_writable`) is not used: adding a set means editing pipeline code, which issue #6 rules
out, and its sessions serve ranked daily candidates with other verdicts. Nothing trains on these labels.
