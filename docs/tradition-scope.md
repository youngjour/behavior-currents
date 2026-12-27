# Which traditions the digest covers, and what dropping one does

What issue #7 asked for, made with `scripts/tradition_scope.py`. This part was written on
2026-12-27, **before any tradition was judged**. Results are added below it and do not change it.

## Why the rule matters more than the list

A paper carries a tradition when it cites at least one of its works. The 120 papers of #6 carry
405 traditions, **3.375 each**; 27 of them carry one. (The label file holds no traditions, so
they were joined from the census by work id.) In the pool of papers citing three or more works
of the review the mean is 5.07. Dropping one tradition therefore removes few papers unless the
composition rule makes it.

## Rules compared

With n of a paper's traditions IN: **any-in** (n > 0), **ratio** (n / all >= 1/4, 1/3, 1/2, 2/3,
3/4) and **all-in** (n = all). Each is scored on how many of the 120 verdicts of #6 it repeats.

The order of preference was registered in the issue: any-in, then ratio, then all-in. A more
complex rule is taken only if it agrees on at least 10 points more, 12 papers of 120. Settled here:

- The ratio is represented by its best threshold; equal ones fall to the lowest.
- all-in is compared with whichever rule stands after that step.
- **"Only in part" counts as IN**, because its condition is for a later gate. The same table with
  "in part" as OUT is reported beside it and decides nothing.
- All 120 papers count, the 14 "cannot tell" of #6 included.

The same 120 papers score the rules and pick one, so **the agreement of the chosen rule is
optimistic**. The labels are only compared against; nothing is trained on them.

## The page

Page `411655a3588b`. One entry per tradition, in a shuffled order, built the same way for all 35:

- Name, cluster, and `scope_note` and `screening_debates` from the review's `config/taxonomy.yaml`.
  For 19 of the 35 both are empty, so the questions in `config/debates.yaml` are shown for all.
- Median papers a week at k = 1, 2, 3 and 5, from `docs/scope-volume-survey.md`.
- **10 titles**, drawn uniformly, seed 20261228, from the tradition's research-type papers of the
  26 weeks that cite three or more of its own works. The smallest pool is 17, so none falls short.
  Papers judged in #6 were left out of the draw, so as not to prompt memory.
- **Papers that carry only this tradition**, as a share of that pool, and of all papers that cite
  three or more works of the review and any of this tradition.
- Korean translations by Claude of names, notes, questions and titles.

Verdicts are in, out, or only in part. "Only in part" is not accepted without a sentence saying
what is in. The page is one local file that loads nothing; it and all titles are ignored by git.

## Blinding, and its limit

The tallies of #6 by tradition are not on the page. This is **not a full blind**: the same person
judged those 120 papers a day earlier or less, and the tallies are printed in `docs/scope-judgement.md`
and quoted in the text of issue #7 itself.

A tradition counts as **against** its papers when it is judged in and more than half of the #6
papers carrying it were "no", or judged out and more than half were "yes". "Only in part" is
listed but never counted. Most traditions have few papers in #6.

## Aside: k as a share of the references

For reference only; no scope is set by it. No API call was made. On the 120 papers of #6:

| separates yes from no | AUC | 95% bootstrap |
| --- | ---: | ---: |
| k | 0.572 | 0.476 to 0.670 |
| k / references | 0.558 | 0.453 to 0.660 |
| difference | -0.014 | -0.095 to 0.064 |

**The share does not separate better than k**, and neither is clearly better than chance (0.5).
References are those OpenAlex links. The 120 were drawn by k, so these are figures for that
sample, not for the papers of an ordinary week.
