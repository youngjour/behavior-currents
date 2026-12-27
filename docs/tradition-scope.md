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

---

# Results

Added after all 35 traditions were judged (2026-12-27, 16:56 to 17:12 UTC). Nothing above was changed.
Verdicts and conditions are in `runs/labels/tradition_scope.jsonl`.

**23 in, 11 only in part, 1 out** (Behavior settings).

## The rule: any-in, and it narrows almost nothing

| rule | agrees | share | admitted | wrongly left out | wrongly let in |
| --- | ---: | ---: | ---: | ---: | ---: |
| any-in | 59 | 0.492 | 120 | 0 | 61 |
| ratio >= 1/4 | 59 | 0.492 | 120 | 0 | 61 |
| ratio >= 1/3 | 59 | 0.492 | 120 | 0 | 61 |
| ratio >= 1/2 | 59 | 0.492 | 120 | 0 | 61 |
| ratio >= 2/3 | 59 | 0.492 | 120 | 0 | 61 |
| ratio >= 3/4 | 58 | 0.483 | 119 | 1 | 61 |
| all-in | 58 | 0.483 | 119 | 1 | 61 |

The registered order gives **any-in**: no other rule agrees on more, let alone 10 points more. But
letting every paper in agrees on the same 0.492, and letting none in on 0.508. With 34 of 35
traditions counted as in, no composition rule has anything to work with. **This list and rule do
not reproduce the verdicts of #6**, and even this figure is the optimistic one.

With "only in part" as OUT, which decides nothing, the order also gives any-in:

| rule | agrees | share | admitted | wrongly left out | wrongly let in |
| --- | ---: | ---: | ---: | ---: | ---: |
| any-in | 63 | 0.525 | 108 | 4 | 53 |
| ratio >= 1/4 | 63 | 0.525 | 108 | 4 | 53 |
| ratio >= 1/3 | 63 | 0.525 | 108 | 4 | 53 |
| ratio >= 1/2 | 63 | 0.525 | 100 | 8 | 49 |
| ratio >= 2/3 | 60 | 0.500 | 73 | 23 | 37 |
| ratio >= 3/4 | 63 | 0.525 | 60 | 28 | 29 |
| all-in | 59 | 0.492 | 36 | 42 | 19 |

## What the conditions can still reach

Counted after the verdicts were in; it describes the list and picks nothing.

| papers under any-in | all | carry one judged in | only part (or part and out) | dropped |
| --- | ---: | ---: | ---: | ---: |
| the papers of #6 | 120 | 108 | 12 | 0 |
| #6, judged yes | 59 | 55 | 4 | 0 |
| #6, judged no | 61 | 53 | 8 | 0 |
| 26 weeks, research types, k>=1 | 74,713 | 54,726 | 19,471 | 516 |
| 26 weeks, research types, k>=2 | 24,964 | 22,003 | 2,935 | 26 |
| 26 weeks, research types, k>=3 | 14,921 | 13,836 | 1,080 | 5 |
| 26 weeks, research types, k>=5 | 8,094 | 7,815 | 277 | 2 |

Under any-in, a paper that carries one tradition judged in enters whatever the conditions say.
**If a condition only governs entry through its own tradition, the 11 conditions can touch 12 of
the 120 papers, and 7.2% of the research-type papers at k >= 3.** Had they sorted those 12 without
an error, agreement would be 67 of 120 (0.558). Whether a condition should instead apply to the
whole paper is not decided here.

## The conditions, as written

| tradition | condition |
| --- | --- |
| Agent-based modeling | Agent based simulation which are related to building, neighborhood, urban areas. |
| Aging in place | I think aging in place is an example in behaviors/opinions to built environment, but certain papers are missing in perspective of spatial, neighborhood aspects, and just keep focusing on aging people. |
| Community and social ties | Certain papers in this topic are too qualitative research, so that I am reluctant to select them. |
| Participation and public opinion | I don't want to select papers just explore this topic in general or conceptual theories. I prefer other papers study actual opinions and participation from population. |
| Restorative environments | If papers stand with education or cognitive science, then it might be far from my perspective. |
| Social simulation and generative agents | Papers which are dealing with built environment, neighborhood or urban area in terms of social simulation. |
| Space syntax | This topic are quite methodological basis. If there is no finding on actual behaviors in spatial network, the study is not preferred. |
| Synthetic population | This topic might be too much related to methodology. If certain papers are not dealing with actual behaviors and opinions from synthetic population, I don't think they needs to be reviewed in our digest. |
| Urban digital twins | which are related to human behavior in digital twin, such as mobility, building use, walking activities, social interaction, etc. |
| Volunteered geographic information and crowdsourcing | Behaviors and opinions as evidence to understand built environment. If certain papers which just suggest a methodological framework to make volunteered geographic information might be weak to be selected. |
| Wicked problems in planning theory | If certain papers are just exploring on theoretical perspective, it might not need to be reviewed. |

Several say what to leave out, or state a leaning, rather than what is in. They are kept word for
word and need restating before a gate can apply them.

## Papers a week and traditions covered, under any-in

Same form as `docs/scope-volume-survey.md`; the last three weeks (*) are not settled. No k was
adopted in #6, so every k is shown.

| papers a week | median | p25-p75 | min-max | w24* | w25* | w26* |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| k>=1, all types | 2,759 | 2,624.5-2,932 | 2,329-5,443 | 4,028 | 3,026 | 3,500 |
| k>=1, research types | 2,576 | 2,402-2,702 | 2,185-4,820 | 3,737 | 2,773 | 3,255 |
| k>=2, all types | 945 | 892-992.5 | 810-1,768 | 1,348 | 1,006 | 1,209 |
| k>=2, research types | 885 | 798-929.5 | 750-1,543 | 1,229 | 901 | 1,127 |
| k>=3, all types | 581 | 529.5-604.5 | 479-1,030 | 793 | 611 | 686 |
| k>=3, research types | 535 | 485-565.5 | 439-889 | 722 | 539 | 642 |
| k>=5, all types | 313 | 291.5-351.5 | 248-532 | 423 | 326 | 385 |
| k>=5, research types | 284 | 271-328.5 | 231-460 | 390 | 293 | 367 |

| traditions with a paper that week | median | p25-p75 | min-max | w24* | w25* | w26* |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| k>=1, of 35 | 35 | 35-35 | 35-35 | 35 | 35 | 35 |
| k>=1, of the 34 IN | 34 | 34-34 | 34-34 | 34 | 34 | 34 |
| k>=2, of 35 | 35 | 35-35 | 35-35 | 35 | 35 | 35 |
| k>=2, of the 34 IN | 34 | 34-34 | 34-34 | 34 | 34 | 34 |
| k>=3, of 35 | 34 | 34-34 | 32-35 | 34 | 33 | 35 |
| k>=3, of the 34 IN | 34 | 33-34 | 31-34 | 34 | 33 | 34 |
| k>=5, of 35 | 30 | 29-31 | 24-33 | 30 | 32 | 34 |
| k>=5, of the 34 IN | 30 | 29-31 | 24-33 | 30 | 32 | 33 |

Medians for every rule:

| papers a week, median, research types | k>=1 | k>=2 | k>=3 | k>=5 |
| --- | ---: | ---: | ---: | ---: |
| no tradition gate | 2,591 | 885 | 535 | 284 |
| any-in | 2,576 | 885 | 535 | 284 |
| ratio >= 1/4 | 2,576 | 885 | 535 | 284 |
| ratio >= 1/3 | 2,576 | 885 | 535 | 284 |
| ratio >= 1/2 | 2,576 | 885 | 535 | 284 |
| ratio >= 2/3 | 2,567 | 882 | 532 | 284 |
| ratio >= 3/4 | 2,563 | 872 | 530 | 284 |
| all-in | 2,549 | 862 | 518 | 271 |

At k >= 3 any-in drops 4 of 14,158 papers of the settled weeks, so the 21.3% that the copied
collector sees stays as it was, to within 0.1 point.

## Where the tradition verdicts and the papers of #6 disagree

| tradition | judged | #6 yes | #6 no | against |
| --- | ---: | ---: | ---: | ---: |
| Evidence-based design and post-occupancy evaluation | in | 7 | 9 | yes |
| Facility location and allocation | in | 1 | 4 | yes |
| Pedestrian and crowd dynamics | in | 4 | 5 | yes |
| Spatial analysis and GIS | in | 5 | 8 | yes |
| Spatial cognition and wayfinding | in | 3 | 4 | yes |
| Statistics and causal inference | in | 8 | 10 | yes |
| Survey methodology and opinion measurement | in | 0 | 5 | yes |
| Behavior settings | out | 1 | 0 | yes |
| Activity space | in | 10 | 7 |  |
| Activity-based travel models | in | 10 | 1 |  |
| Built environment and physical activity | in | 14 | 5 |  |
| Computational social science | in | 3 | 2 |  |
| Environment-behavior observation | in | 6 | 6 |  |
| Field and video observation | in | 8 | 3 |  |
| Jobs, housing and commuting areas | in | 5 | 3 |  |
| Neighborhood daily life areas | in | 8 | 6 |  |
| Neighborhood planning theory | in | 16 | 2 |  |
| Occupant sensing and smart buildings | in | 6 | 5 |  |
| Place attachment and sense of place | in | 10 | 10 |  |
| Spatial equity and environmental justice | in | 14 | 9 |  |
| Surveys, travel diaries and time use | in | 3 | 1 |  |
| Time geography and accessibility | in | 9 | 8 |  |
| Urban sensing and mobility data | in | 6 | 3 |  |
| Urban simulation and planning support | in | 4 | 1 |  |
| Agent-based modeling | part | 5 | 5 |  |
| Aging in place | part | 7 | 1 |  |
| Community and social ties | part | 13 | 9 |  |
| Participation and public opinion | part | 12 | 15 |  |
| Restorative environments | part | 9 | 11 |  |
| Social simulation and generative agents | part | 2 | 6 |  |
| Space syntax | part | 10 | 6 |  |
| Synthetic population | part | 1 | 0 |  |
| Urban digital twins | part | 2 | 2 |  |
| Volunteered geographic information and crowdsourcing | part | 4 | 2 |  |
| Wicked problems in planning theory | part | 2 | 3 |  |

Eight go against their papers: seven judged in whose papers were mostly "no", and Behavior
settings, judged out although its only paper in #6 was a "yes". A paper counts under every tradition
it carries, so these rows overlap, and most are thin.

## Limits

- 12 of the 35 verdicts took under five seconds, all of them "in". Four of the seven judged in
  against their papers are among them: evidence-based design, facility location, spatial cognition
  and survey methodology.
- The first tradition shows 16,746 seconds: the page was left open. It is not a reading time.
- One judge, once, who had judged the papers of #6 shortly before.
