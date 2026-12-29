# The journals this service reads

Issue #18. A list of journals, beside the scope gate and not in place of it.

**224 journals, megajournals included. A week brings 75 papers at the median (62 to 100). Of what
passes, 28% is MDPI's and 8% is Frontiers'.** (Operator's decision, 2026-12-29, issue #21; without
the megajournals it would be 212 journals and 48 papers a week.)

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

- **All 83 rows were matched.** They are 88 journals, because the row `Transportation Research Part
  A-F` is six. The list has no ISSN, so the first step to OpenAlex had to go by title: compared
  exactly, apart from case, punctuation, accents and "&", with the publisher deciding between
  journals of one title. **Three rows matched nothing exactly** and were looked up by hand: Journal
  of Urbanism (recorded with its subtitle), TeMA (under the short name) and ISPRS Archives (under
  its full name, twice).
- **From there on everything goes by ISSN.** Against the review's own list
  (`vocab/sources/journals.review_corpus.yaml`), 76 of the 88 are found by ISSN and each is the same
  journal by both routes. **The other 12 are not in the review's corpus at all**: The Social Science
  Journal, Journal of Real Estate Research, Archives of Public Health, International Journal of
  Health Planning and Management, One Health, International Journal of Preventive Medicine, Health
  and Quality of Life Outcomes, Internet Interventions, Health Promotion Practice, Digital Health,
  Traffic Injury Prevention, Advances in Space Research.

| | the list as written |
|---|---:|
| of the 159 in scope that week | **15** |
| of the 97 that week without an abstract | 40 |
| papers citing 3 or more works, 26 weeks, before the gate | 1,778 |
| the same, median of the 23 settled weeks | 66 |

**What became of the predictions.** Only the third said anything.

1. All seven records drop out. **This carries almost no information.** The list lets in 15 of 159, so
   seven papers taken at random would all drop out about half the time (0.906^7 = 0.50). The
   prediction was registered without a null hypothesis.
2. Both records of both pairs drop out. Little information, for the same reason.
3. **15 of 159 remain.** This one could have failed on either side. It is at the lower end of the 10
   to 40 it allowed, and with ten papers an issue it leaves next to nothing to choose from.

**IJERPH does not take over the pool**: 32 papers in 26 weeks, a median of one a week, before the
gate. The operator keeps it. The volume is in the megajournals.

## Former titles, joined before anything was ranked

A renamed journal has two OpenAlex ids and two ISSN-Ls, so neither joins it: no two of 5,450 sources
share an `issn_l`. The pairs come from `vocab/sources/venue_aliases.yaml` and from a further table
in the script (`MORE_FORMER`), found by going through the journals of the corpus that have stopped
publishing. In the review's corpus these were split:

| journal today | works, joined | from |
|---|---:|---|
| Environment and Planning B: Urban Analytics and City Science | 270 | 90 + 180 as Planning and Design |
| Landscape and Urban Planning | 241 | 238 + 2 Urban Ecology + 1 Landscape and Planning |
| Transportation Research Part A: Policy and Practice | 233 | 203 + 26 Part A: General + 4 Transportation Research |
| Journal of the American Planning Association | 153 | 132 + 21 Journal of the American Institute of Planners |
| Annals of the American Association of Geographers | 112 | 47 + 65 Annals of the Association of American Geographers |
| International Journal of Geographical Information Science | 104 | 81 + 23 … Information Systems |
| Cartography and Geographic Information Science | 27 | 20 + 7 … Information Systems |
| Journal of Aging and Environment | 21 | 4 + 17 Journal of Housing for the Elderly |
| Physical Review E | 18 | 1 + 13 + 4 under two earlier ids |
| Urban Affairs Review | 15 | 9 + 6 Urban Affairs Quarterly |
| Journal of Transportation Engineering, Part A: Systems | 11 | 1 + 10 Journal of Transportation Engineering |
| Environment and Planning C: Politics and Space | 6 | 1 + 5 Government and Policy |
| Health Education & Behavior | 5 | 4 + 1 Health Education Quarterly |

Journals with fewer than six works were not searched for earlier titles.

## The journals put to the operator

The review's own list is what counts, and the operator judges **161 rows**: 157 journals that are
not on the list, and four rows of the list that were left open (Transportation Research Parts B and
E, ISPRS Archives, and the discontinued Journal of Architectural and Planning Research).

- **150 come from the review's corpus**, by works held, down to 10 works.
- **7 more come from the last 26 weeks.** The corpus follows a history, so a journal founded since
  2020 is hardly in it. The 30 journals with most papers in scope were taken; 12 of them were among
  the 150 and 11 were decided already.
- **Not asked**: the 88 on the list; journals devoted to aging, which the operator does not want
  added; the megajournals, which the operator has decided; conferences, book series, book platforms,
  repositories and preprint servers; proceedings and working papers that OpenAlex types as journals;
  and journals with nothing published since 2025.

**The counts of recent papers in scope are partly estimates.** Asking the gate about all 14,921
papers would have cost about $27. At most 20 papers a journal were drawn (seed `20261231`, committed
before the run). A journal with 20 or fewer is counted in full; a larger one is estimated, with an
exact 95% interval, and the page says which it is. So **only the large journals carry an error**.
That is enough here, because the counts serve to rank and not to measure.

**They are also unfair to publishers that withhold abstracts.** The gate cannot read those papers,
and they count as not in scope: 17 of the 20 drawn from Habitat International. The intervals do not
cover this. The page names the number beside each count.

## The list, and what passes both

The operator judged all 161 rows on 2026-12-29: **128 in, 33 out**. The four open rows of the list
are out. The result is `vocab/sources/journals.whitelist.yaml`, **224 journals**: 84 of the
operator's list, 12 megajournals, 121 from the review's corpus and 7 from recent papers. It was
committed (`5a0b2651`) before the 26 weeks were counted. The answers with their times are in
`runs/labels/journal_whitelist.jsonl`; the median answer took 3 seconds, and 44 took less than 2.

For these counts every paper in the journals was put to the gate, so they are **counts and not
estimates**: 4,101 papers with an abstract, no unusable answer. Papers of 26 weeks, k of 3 or more,
median and range over the 23 settled weeks (`scripts/journal_whitelist.py tally`):

| | journals | that week, of 159 | pass in 26 weeks | weekly median | range |
|---|---:|---:|---:|---:|---:|
| the operator's list as written | 88 | 15 | 515 | 21 | 9–31 |
| the same without the four rows judged out | 84 | 15 | 508 | 20 | 7–31 |
| with the additions, **without megajournals** | 212 | **37** | 1,288 | **48** | 30–67 |
| with the additions **and the megajournals** | 224 | **70** | 2,007 | **75** | 62–100 |

The week of 2026-09-21 is a thin one for these lists: 37 against a median of 48.

**One of the seven suspect records is back**: the laboratory study of acoustics, in Frontiers in
Built Environment, a megajournal. The other six stay out, and so do both duplicate pairs.

The page's estimates held up: the full count lies inside the 95% interval shown for 58 of the 62
journals that had been sampled.

### By journal, 26 weeks

| without megajournals | pass | share | median k | | with megajournals | pass | share | median k |
|---|---:|---:|---:|---|---|---:|---:|---:|
| Cities | 78 | 6.1% | 8 | | Sustainability | 172 | 8.6% | 6 |
| Urban Science | 51 | 4.0% | 6 | | Buildings | 165 | 8.2% | 7 |
| TR Interdisciplinary Perspectives | 44 | 3.4% | 7 | | Land | 102 | 5.1% | 7 |
| J. Asian Architecture and Building Eng. | 43 | 3.3% | 6 | | Cities | 78 | 3.9% | 8 |
| Journal of Urban Mobility | 42 | 3.3% | 11 | | Frontiers in Public Health | 69 | 3.4% | 6 |
| Urban Forestry & Urban Greening | 34 | 2.6% | 11 | | Scientific Reports | 58 | 2.9% | 6.5 |
| Humanities and Social Sciences Comm. | 32 | 2.5% | 5 | | Urban Science | 51 | 2.5% | 6 |
| Wellbeing, Space and Society | 32 | 2.5% | 6.5 | | TR Interdisciplinary Perspectives | 44 | 2.2% | 7 |
| Journal of Transport Geography | 28 | 2.2% | 7.5 | | Frontiers in Psychology | 44 | 2.2% | 8 |
| Urban Studies | 26 | 2.0% | 6 | | J. Asian Architecture and Building Eng. | 43 | 2.1% | 6 |
| TR Part A | 25 | 1.9% | 6 | | Journal of Urban Mobility | 42 | 2.1% | 11 |
| Cities & Health | 25 | 1.9% | 11 | | Urban Forestry & Urban Greening | 34 | 1.7% | 11 |
| Architecture | 22 | 1.7% | 6.5 | | Humanities and Social Sciences Comm. | 32 | 1.6% | 5 |
| Transportation Research Record | 21 | 1.6% | 5 | | Wellbeing, Space and Society | 32 | 1.6% | 6.5 |
| Health & Place | 20 | 1.6% | 6 | | Journal of Transport Geography | 28 | 1.4% | 7.5 |
| Frontiers of Architectural Research | 20 | 1.6% | 9.5 | | Frontiers in Sustainable Cities | 26 | 1.3% | 7 |
| Sustainable Cities and Society | 19 | 1.5% | 6 | | Urban Studies | 26 | 1.3% | 6 |
| Journal of Urban Management | 19 | 1.5% | 6 | | TR Part A | 25 | 1.2% | 6 |
| Discover Cities | 18 | 1.4% | 5.5 | | Cities & Health | 25 | 1.2% | 11 |
| Journal of Transport & Health | 18 | 1.4% | 4.5 | | ISPRS IJGI | 25 | 1.2% | 9 |

In the single week nothing stands out: without megajournals the 37 papers sit in 29 journals and
none has more than 3; with them the 70 sit in 39, led by Sustainability and Land with 6 each, then
Buildings and Frontiers in Public Health with 5.

**These numbers do not call for a cap by journal.** The largest journal of a week holds 8% of it at
the median without megajournals and 10% with them, and never more than 18%. **What does concentrate
is the publisher**: with the megajournals, MDPI brings 28% of what passes and Frontiers 8%; without
them, MDPI brings 8%. A cap by journal would not change that.

### By citations to the review (k)

| k | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 or more | median |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| the operator's list as written | 82 | 65 | 54 | 49 | 36 | 26 | 20 | 183 | 7 |
| with the additions, without megajournals | 226 | 180 | 139 | 121 | 94 | 60 | 51 | 417 | 6 |
| with the additions and the megajournals | 350 | 280 | 213 | 175 | 159 | 106 | 84 | 640 | 6 |

### What the gate cannot read

**Of the 97 papers of that week without an abstract, 54 are in journals of the list**, and the
megajournals add none. Over 26 weeks it is 1,129 of 5,198 papers (22%), and **1,050 of those 1,129
are Elsevier's: half of what Elsevier published here cannot be read by the gate** (1,050 of 2,114).
Cities alone has 160 such papers beside the 78 that pass. So the counts above are low for exactly the
journals the operator values, and high in share for the open publishers.

### Two ways to make an issue

Side by side, without a recommendation.

| | ten chosen papers | everything that passed that week |
|---|---|---|
| without megajournals | about 1 in 5 of 48 | 48 at the median, 30 to 67 |
| with megajournals | about 1 in 8 of 75 | 75 at the median, 62 to 100 |
| on the operator's list alone | 1 in 2 of 21; some weeks have fewer than ten | 21 at the median, 9 to 31 |
| promise to the reader | "ten papers we chose" | "everything this week from the journals we read" |
| still needed | a way to choose, which does not exist | nothing to choose with; every error of the gate is printed |
| what the promise hides | how the ten were chosen | the 22% without an abstract, so "everything" would not be true as it stands |

## The list and the gate, both

A journal list is not enough by itself. The operator's list was made for choosing where to submit,
so it holds large journals that are there for their reach: Environmental Science & Technology,
Environment International, Environmental Research, One Health, Advances in Space Research, the ISPRS
Journal, IEEE Transactions on Intelligent Transportation Systems. Most of what those publish is not
about what people do in built environments. The gate alone let in venues nobody would choose to read
(#13); the list alone would let in water chemistry. **A paper has to pass both.**

## What the quality test really is

**It is the operator's judgement of each journal. No indexing standard was applied**, and this list
must not be read as "SCI journals".

- **The 83 rows** carry the index the operator wrote down from the 2026 JCR: mostly SSCI and SCIE,
  but also ESCI, AHCI, three listed in Scopus only and one discontinued.
- **For journals that are added**, Scopus was to stand in. Scopus is broader than SCIE and SSCI and
  is a weak floor at best. OpenAlex turned out to have no `is_indexed_in_scopus`, nor any other
  field on Scopus or Web of Science. What it does have was read for all 224, and gives no label
  (next section).
- Every entry of the final list records where its index label comes from, and `wos_index` stays empty
  until the Master Journal List can be read.

| `index_source` | journals | what it says |
|---|---:|---|
| `jcr_notion` | 84 | The label is the one the operator wrote down from the JCR. It is never overwritten. |
| `checked_no_label` | 140 | **Whether the journal is indexed was checked, and no SCIE, SSCI, AHCI or Scopus label was obtained.** It does not mean that the journal is not indexed. |
| `none` | 0 | Not checked. A journal whose lists have not been read gets this value. |

"Measured, and nothing came of it" and "not measured" are different facts, so they are different
values (issue #21). The two sources stay visibly mixed.

**No measure of impact was used, neither to order the journals nor to judge them.** The page sorts
by the works the review's corpus holds. `2yr_mean_citedness` and the h-index stand in small print at
the foot of each entry, as the issue asked.

### What OpenAlex offers instead is not a gate

OpenAlex names the lists a journal is on (`listed_in`) and has a flag, `is_core`. Both were read for
the 224 journals on 2026-12-29:

| | |
|---|---|
| journals with an empty `listed_in` | **0** |
| `is_core: true` | **221 of 224** (false: Contemporary Sociology, TeMA, Transport Problems) |
| `is_core` against membership of `cwts-core` | **the same for all 224**, so it adds nothing |

**A gate that 221 of 224 pass is not a gate.** Do not bring it back as a quality filter. Nor are
these lists an index label: `cwts-core`, `erih-plus`, `anvur-class-a` or `norway-1` is not SCIE or
SSCI, and is to be called by its own name. Until the Scopus Source List or the Master Journal List
is at hand, **the operator's judgement of each journal is the only real test of quality here**.

## The megajournals: in

**Decided by the operator on 2026-12-29 (issue #21).** They are let in and left to the gate and to a
quality axis: Sustainability, PLoS ONE, Scientific Reports, Buildings, Land, ISPRS International
Journal of Geo-Information, and, of the Frontiers and BMC families, the six that the corpus or the
last 26 weeks bring up (Frontiers in Psychology, in Public Health, in Built Environment, in
Sustainable Cities; BMC Public Health, BMC Health Services Research). The field does publish there:
Sustainability alone holds 251 works of the corpus.

**The decision presumes a quality axis, and that axis does not exist yet** (#19). There is only the
scope gate, and in #13 it let through a laboratory study, a survey on medical marijuana and records
with nothing but a title. The laboratory study is back in through one of these megajournals,
Frontiers in Built Environment. Megajournals do not change how often the gate errs. They put more
papers behind each error. Every count is therefore given with them and without them.

## Two decisions

- **The list is a gate, not a bonus.** The operator asked for filtering. A bonus would still let in
  the venues that made this issue necessary, only lower down.
- **Preprints are left out, on purpose.** A preprint has no journal, so a list of journals cannot
  speak for it. The loss is small: the seven arXiv categories bring 1.0% of the papers citing three
  or more works (`docs/scope-volume-survey.md`), and 7 of the 159 of that week sit in a repository.
  A preprint comes in when a listed journal publishes it.
