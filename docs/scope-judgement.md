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

## Result

Judged by one person on 2026-12-27, all 120 rows, 27 minutes on the page. Every verdict is later
than the page with translations. The key still had the hash given above.

| band | eligible | judged | yes | no | unsure | yes share | 95% Wilson | not_the_field | not_our_kind | cannot_tell | no abstract | median s |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| k=1 | 49,749 | 15 | 4 | 11 | 0 | 0.267 | 0.109-0.520 | 11 | 0 | 0 | 2 | 5 |
| k=2 | 10,043 | 30 | 14 | 16 | 0 | 0.467 | 0.302-0.639 | 10 | 3 | 3 | 4 | 5 |
| k=3 | 4,231 | 30 | 18 | 12 | 0 | 0.600 | 0.423-0.754 | 7 | 3 | 2 | 3 | 5 |
| k=4 | 2,596 | 30 | 15 | 15 | 0 | 0.500 | 0.332-0.668 | 7 | 2 | 6 | 6 | 6 |
| k>=5 | 8,094 | 15 | 8 | 7 | 0 | 0.533 | 0.301-0.752 | 2 | 2 | 3 | 4 | 9 |

- **Line 0.80 points to no band. Line 0.70 points to no band. No k is adopted.**
- **The bands could not be told apart.** All four neighbouring pairs of intervals overlap.
- Every interval ends below 0.80; the highest ends at 0.754 (k=3).
- "I do not know" was never used.
- The breadth rule was not reached. Traditions a week: 35, 35, 34, 33 and 30 for cuts at 1 to 5.

k>=3, which the survey recommended on volume and breadth, is therefore **not confirmed**. Weighting
the bands by their eligible papers, about 55% of what a cut at 3 lets in was judged on topic.

## What the result depends on

Computed after the labels were seen. It changes nothing above.

| population | k=1 | k=2 | k=3 | k=4 | k>=5 |
| --- | ---: | ---: | ---: | ---: | ---: |
| all 120, as registered | 4/15 = 0.267 | 14/30 = 0.467 | 18/30 = 0.600 | 15/30 = 0.500 | 8/15 = 0.533 |
| the 101 with an abstract | 4/13 = 0.308 | 14/26 = 0.538 | 18/27 = 0.667 | 15/24 = 0.625 | 8/11 = 0.727 |
| without the 14 "cannot tell" | 4/15 = 0.267 | 14/27 = 0.519 | 18/28 = 0.643 | 15/24 = 0.625 | 8/12 = 0.667 |
| the 92 judged in 3 s or more | 3/11 = 0.273 | 10/24 = 0.417 | 9/20 = 0.450 | 12/24 = 0.500 | 7/13 = 0.538 |

- Keeping papers without an abstract lowered the shares: all 19 were judged "no", 14 of them as
  "cannot tell". Among papers with an abstract k>=5 would pass 0.70, on 11 papers with an interval
  of 0.434 to 0.903. It would still not be separated from k=4, so no k would be adopted.
- 28 verdicts took under 3 seconds. Leaving them out makes no band pass.
- One judge, one pass: how often the same judge would answer differently was not measured.
- k above 5 was sampled as one band of 15, so nothing is known about a stricter cut.

## By cluster and tradition

For reference only: a paper counts under every tradition it cites, and most rows hold a handful.

| cluster (thin; for reference only) | in | out | unsure |
| --- | ---: | ---: | ---: |
| 1 | 30 | 29 | 0 |
| 2 | 37 | 29 | 0 |
| 3 | 34 | 19 | 0 |
| 4 | 17 | 12 | 0 |
| 5 | 9 | 11 | 0 |

| tradition (thin; for reference only) | in | out | unsure |
| --- | ---: | ---: | ---: |
| Activity space | 10 | 7 | 0 |
| Activity-based travel models | 10 | 1 | 0 |
| Agent-based modeling | 5 | 5 | 0 |
| Aging in place | 7 | 1 | 0 |
| Behavior settings | 1 | 0 | 0 |
| Built environment and physical activity | 14 | 5 | 0 |
| Community and social ties | 13 | 9 | 0 |
| Computational social science | 3 | 2 | 0 |
| Environment-behavior observation | 6 | 6 | 0 |
| Evidence-based design and post-occupancy evaluation | 7 | 9 | 0 |
| Facility location and allocation | 1 | 4 | 0 |
| Field and video observation | 8 | 3 | 0 |
| Jobs, housing and commuting areas | 5 | 3 | 0 |
| Neighborhood daily life areas | 8 | 6 | 0 |
| Neighborhood planning theory | 16 | 2 | 0 |
| Occupant sensing and smart buildings | 6 | 5 | 0 |
| Participation and public opinion | 12 | 15 | 0 |
| Pedestrian and crowd dynamics | 4 | 5 | 0 |
| Place attachment and sense of place | 10 | 10 | 0 |
| Restorative environments | 9 | 11 | 0 |
| Social simulation and generative agents | 2 | 6 | 0 |
| Space syntax | 10 | 6 | 0 |
| Spatial analysis and GIS | 5 | 8 | 0 |
| Spatial cognition and wayfinding | 3 | 4 | 0 |
| Spatial equity and environmental justice | 14 | 9 | 0 |
| Statistics and causal inference | 8 | 10 | 0 |
| Survey methodology and opinion measurement | 0 | 5 | 0 |
| Surveys, travel diaries and time use | 3 | 1 | 0 |
| Synthetic population | 1 | 0 | 0 |
| Time geography and accessibility | 9 | 8 | 0 |
| Urban digital twins | 2 | 2 | 0 |
| Urban sensing and mobility data | 6 | 3 | 0 |
| Urban simulation and planning support | 4 | 1 | 0 |
| Volunteered geographic information and crowdsourcing | 4 | 2 | 0 |
| Wicked problems in planning theory | 2 | 3 | 0 |
