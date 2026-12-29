# Which papers the operator would run, and why

> **There is no criterion yet.** What is here collects the material for one: 40 answers with a reason
> each. This part was written on 2026-12-29, **before any paper was judged**. Results are added
> below it and do not change it.

What issue #30 asked for, made with `scripts/quality_reasons.py`.

## Why a person again

Every attempt to rank or filter by something around the paper failed: citation overlap (#6), the share
of citations and the traditions cited (#7). A gate without a written criterion agreed with the operator
at kappa 0.215 (#9). What worked was the operator's own sentences, turned into a written criterion by the
operator (#11) and applied by a model that reads the abstract. This is the first step of the same road.

**It is an extraction, not a measurement.** No share of "must run" is a success or a failure, and none
was registered. Agreement can be measured only once a criterion is written.

## The population

Papers of the 26 weeks of #2 that cite three or more works of the review and pass both the frozen scope
gate and the whitelist of 224 journals, megajournals included:

| | papers |
|---|---:|
| passed in #18 | 2,007 |
| recovered in #24, passed the gate | + 32 |
| taken out by question C of #25 | - 52 |
| **population** | **1,987** |
| seen before by the operator | - 130 |
| **drawn from** | **1,857** |

- **Question C was never asked about the 32 recovered papers.** 29 of them are among the 1,857. At the
  rate found in #25 (2.6%) about one would have been taken out. The rules without a model (title only,
  duplicates) take out none of the 1,987.
- **Seen before**: judged in #6 (9), titles shown in #7 (45), judged in #9 (14), passed in #13 (65), of
  which the ten that were run are part. Three were seen twice, so 130 in all.
- **Not left out: titles shown beside journals in #18**, 281 of the 1,857. The issue does not name them.
  Up to five were shown for each journal, so leaving them out would remove small journals almost whole
  and tilt the sample to large ones, which is the very thing measured below. How many of the 40 are among
  them is reported after the judging.
- **The week of 2026-09-21 gives nothing.** It is the week of #13: the operator has seen all but one of its
  papers. The 80 come from the other 25 weeks.

## The sample

- **80 papers at random, three or four a week, seed `20270103`**, half to judge and half sealed, each half
  spread over the weeks. Not weighted by journal.
- **The sealed 40** are kept as ids only. No step prints, translates or shows them; their titles and
  abstracts are in no file made here, and they are not on the page. The hash was recorded on 2026-12-29
  in `runs/labels/quality_seal.json`:
  `cc229bf3b8faf8ae45c1969a2e2f408ef740b1d800550240e205c95d7c6bbcc2`
  (sha256 of the sorted OpenAlex ids, one a line). They stay closed until the operator has written the
  criterion.
- What the 40 are made of (journals, publishers, weeks) is not reported before they are judged.

## The page

One local file without a network request, in a folder git ignores. Three answers, in the operator's
words: 꼭 싣는다 (must run), 실어도 된다 (may run), 안 싣는다 (do not run). **None is saved without a
sentence saying why.** The time to the answer and the time with the sentence are both recorded.

- **Shown**: title, abstract, first three authors, year, **journal**, type, DOI, and a Korean translation
  of title and abstract by Claude.
- **Not shown**: k, traditions, clusters, any impact measure or quartile, annual output, publisher, the
  answer to question C. The journal is shown by the operator's decision, and nothing else with it.

## Showing the journal: what will be counted

If the journal decides the answer, a quality axis for papers says nothing the whitelist does not. Fixed
before the judging, since the issue leaves the arithmetic open:

1. **Every journal with two papers or more among the 40**, and whether their answers agree.
2. **How many answers the journal's most common answer gets right.** A journal with one paper is right
   by construction, so the plain figure is high whatever the truth. It is given beside three others:
   always giving the most common answer; the mean of 10,000 deals of the same answers at random over the
   same papers, with the share of deals that do as well; and, within journals of two papers or more, the
   guess from the journal's *other* papers. A tie is worth its share.
3. **How many journals the 40 come from.** Random samples of 40 from this population hold 28 journals
   (23 to 33 in 95% of draws), and only 19 papers (12 to 26) share a journal with another. **The check
   is therefore weak**: if it finds nothing, that does not show that the journal has no effect.

A strong result says that the axis would add little. It does not say that the operator judged wrongly.

## Limits known beforehand

- One reader, once. How far the operator agrees with themselves is not measured.
- The abstracts went to Claude for translation, as in #6, #7 and #9.
- The labels train nothing (#30), and no cap, ranking or score is built from them here.
