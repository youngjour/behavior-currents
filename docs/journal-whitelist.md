# The journals this service reads

Issue #18. A quality axis, beside the scope gate and not in place of it.

## Predictions, registered before anything was matched

Committed before a single row of the operator's list was matched to a journal, and before any of
the 159 papers was looked up against it. They are the issue's predictions, with the records and the
counting fixed. They are not edited after the result; the result goes in a section of its own.

The papers are the 159 that the scope gate let in for 2026-09-21 to 2026-09-27
(`docs/one-issue.md`). The list is `vocab/sources/journals.notion_list.md`.

**The list as the operator wrote it** is what the predictions are scored on: every row, with
`Transportation Research Part A-F` as six journals, IJERPH in, and nothing removed. The count
without the rows that the operator still has to settle is given beside it and does not replace it.
A paper passes when its `primary_location.source` in OpenAlex is a journal on the list, under any
of the ids that journal has. A paper with no source does not pass.

1. **The records #13 pointed at drop out.** Seven, and the number that drop is reported:

   | id | title |
   |---|---|
   | W7203815826 | Perceptions of the medical marijuana industry in Oklahoma communities |
   | W7214133985 | Combined effects of acoustics and indoor air quality on calculation performance |
   | W7214110220 | Nature's Playlist |
   | W7214398303 | Nature-Based Solutions |
   | W7214519417 | Evaluación de la sostenibilidad … ESPAM MFL. "El primer autor es de correspondencia" |
   | W7214036677 | Impact of Landscape Planning on Campus Experience: … Federal Polytechnic Bali |
   | W7214318797 | Enhancing Learning Environments Through Landscape Planning, … Plateau State Polytechnic |

   If most of them stay, the list is not a quality axis.

2. **At least one record of the two likely duplicates drops out**: Ugandan primary schools
   (W7214328813, W7214337817) and residential mobility in Enugu (W7214096462, W7214118273). Read
   per pair: it holds in full when each pair loses at least one, and each pair is reported.

3. **Between 10 and 40 of the 159 remain** on the operator's list alone.

What was already known when this was written: how many of the 159 sit on four public journal lists
(the CWTS core list and three national ones), and the journals of the ten papers printed in #13,
the ESPAM record among them. Not known: the journal of any other record above, or how many of the
159 are on the operator's list.

## What the operator's list keeps on its own

`scripts/journal_whitelist.py count`. No label was needed.

- **All 83 rows were matched to OpenAlex**, 88 journals once the row of six Transportation Research
  parts is unfolded. The list has no ISSN, so titles were compared exactly, apart from case,
  punctuation, accents and "&", against `display_name`, `alternate_titles` and `abbreviated_title`.
  Where several journals share a title the publisher decided. **Three rows matched nothing exactly**
  and were looked up by hand: Journal of Urbanism (recorded with its subtitle), TeMA (recorded under
  the short name) and ISPRS Archives (recorded under its full name, twice).
- **`issn_l` joins no two ids here.** Among 5,450 sources none share one. A journal that changed its
  title has a new ISSN and a new id, so former titles are joined by a hand-made table (`FORMER`).
  It covers the ones that were noticed, not every one there is.

| | as written (88) | without the five rows to settle (83) |
|---|---:|---:|
| of the 159 in scope that week | **15** | 15 |
| of the 97 that week without an abstract | 40 | 38 |
| papers citing 3 or more works, 26 weeks, before the gate | 1,778 | 1,697 |
| the same, median of the 23 settled weeks | 66 | 63 |

**The three predictions held.**

1. **All seven records drop out.** This is weak evidence: the list drops 144 of the 159, so seven
   papers taken at random would all drop about half the time (0.49).
2. **Both records of both pairs drop out**, not one of each.
3. **15 of 159 remain**, inside 10 to 40 and near its lower end.

**IJERPH does not take over the pool.** It brings 32 papers in 26 weeks, a median of one a week and
at most six, before the gate. Whether it is read is the operator's to say.

## The list and the gate, both

A journal list is not enough by itself. The operator's list was made for choosing where to submit,
so it holds large journals that are there for their reach: Environmental Science & Technology,
Environment International, Environmental Research, One Health, Advances in Space Research, the ISPRS
Journal, IEEE Transactions on Intelligent Transportation Systems. Most of what those publish is not
about what people do in built environments. The gate alone let in venues nobody would choose to read
(#13); the list alone would let in water chemistry. **A paper has to pass both.**

## No measure of impact was used

Neither to order the journals nor to judge them. The page sorts by the works the review's corpus
holds, which measures fit. `2yr_mean_citedness` and the h-index are shown in small print at the foot
of each entry, as the issue asked.

OpenAlex says nothing about indexing in Web of Science, and `is_indexed_in_scopus`, which the issue
asked for, does not exist. The page shows two public lists in its place, as information only: the
CWTS core list, which is not the Web of Science core collection, and the Norwegian register.

## The journals the list lacks

66 were put to the operator, from two places.

- **(a) The review's corpus**, the 50 journals not on the list that hold most of it, down to 28 works.
- **(b) The last 26 weeks**, the 30 journals not on the list with most papers in scope. 14 are also in
  (a). **These counts are estimates.** Putting all 14,921 papers to the gate would have cost about
  $27, so each journal with 10 or more was sampled: at most 20 papers, seed `20261231`, committed
  before the run. 1,742 calls, $3.87.
- With Journal of Housing and the Built Environment, which the issue named and neither rule reached,
  that makes **67**.

Repositories, preprint servers, book platforms, book series and conferences were left out, and so
were two series that OpenAlex types as journals: Transportation Research Procedia and the
Arbeitsberichte Verkehrs- und Raumplanung.

**(b) is unfair to publishers that withhold abstracts.** The gate cannot read those papers, so they
count as not in scope: 17 of the 20 looked at from Habitat International, 13 of 20 from Transport
Policy. The page says so beside each count. Judged on the readable papers alone, two more journals
would have come up: Applied Spatial Analysis and Policy, and Environmental Impact Assessment Review.

## Two decisions

- **The list is a gate, not a bonus.** The operator asked for filtering. A bonus would still let in
  the venues that made this issue necessary, only lower down.
- **Preprints are left out, on purpose.** A preprint has no journal, so a list of journals cannot
  speak for it. The loss is small: the seven arXiv categories bring 1.0% of the papers citing three
  or more works (`docs/scope-volume-survey.md`), and 7 of the 159 of that week sit in a repository.
  A preprint comes in when a listed journal publishes it.
