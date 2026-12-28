# A gate that reads the abstract, and how far it agrees with the operator

> **Adopted on the operator's authority · κ not measured** (운영자 권한으로 채택됨 · κ 미측정),
> 2026-12-28, issue #11. The criteria in force are under "The criteria in force" at the end. The
> only agreement ever measured is that of an earlier prompt, `0.3.0`: 25 of 40 on the sealed half,
> kappa 0.215 (95% -0.100 to 0.514).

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

## Headline: the sealed 40

**On "A and B" the model agrees with the operator on 25 of 40, 0.625 (95% 0.470-0.758), kappa 0.215
(95% -0.100 to 0.514).** The kappa interval includes zero, so agreement beyond chance is not shown.
Answering "no" to every paper would have agreed on 23 of 40. **The gate is not ready to decide what
is in.** The prompt was run on this half once and has not been edited since.

|  | agree | share | 95% Wilson | kappa | 95% bootstrap | both yes | both no | operator yes, model no | operator no, model yes |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| A and B | 25/40 | 0.625 | 0.470-0.758 | 0.215 | -0.100 to 0.514 | 8 | 17 | 9 | 6 |
| question A | 29/40 | 0.725 | 0.572-0.839 | 0.442 | 0.154 to 0.695 | 18 | 11 | 8 | 3 |
| question B | 29/40 | 0.725 | 0.572-0.839 | 0.442 | 0.163 to 0.697 | 18 | 11 | 8 | 3 |
| would run it (operator) against A and B (model) | 24/40 | 0.600 | 0.446-0.737 | 0.175 | -0.132 to 0.467 | 8 | 16 | 10 | 6 |

The tuning half gave 0.800 and kappa 0.595 with the same prompt. A drop is expected, because the
prompt was fitted there; with 40 papers a side, chance is part of it too.

## Which sentence is at fault

Both: A and B agree on 29 of 40 each. On the sealed half:

- **A, digital and simulated settings.** Of the 8 papers where the operator said yes and the model
  no, 7 are about language models, digital twins, virtual reality, a serious game or a messaging
  group. The eighth is about daylight and vegetation in Tibet. The operator reads A more widely than
  "buildings, neighborhoods, cities, or the spatial networks that people move through".
  The last prompt edit says that a laboratory, a digital space, a natural landscape or a wide region
  does not count, so **that edit may have cost agreement here**. The tuning half held one paper
  pointing the other way, on a conversational map interface, and the edit went with the sentence.
- **A, the other way.** The operator said no and the model yes on women's free bus travel, on
  neighborhood regeneration and diet, and on the design of green spaces.
- **B, access computed from maps.** The operator said yes to two such papers, the model no. In the
  tuning half they said yes to one and no to another. The sentence does not settle whether what
  people *can* reach is a finding on what they *did*.
- **B, systems and concepts.** The operator said yes to a trajectory generator, two digital-twin
  papers, a place-search system and a conceptual chapter, which "not only a method, a framework or
  a conceptual argument" appears to exclude.

Whether these are the sentence, the operator's reading of it or slips cannot be told apart from one
pass. **How often the operator agrees with themselves was not measured**, and it caps what any gate
can reach. Speed does not explain it: 10 of the sealed papers took under 5 seconds and agree on 8;
the other 30 agree on 17.

## The operator's "A and B" against whether they would run it

They differ on 3 of the sealed 40 and 1 of the tuning 40, 4 of 80 in all. Taken at face value the two
criteria together track what the operator wants; the trouble is that the model does not read the
sentences as the operator does. The four:

| title | A | B | would run it |
| --- | ---: | ---: | ---: |
| Diagnosing 15-minute community life circle service levels and simulating policy scenarios in a high-density urban core: Shanghai’s Huangpu District | yes | no | yes |
| Large Language Models in public policy research: methodological opportunities, normative standards, and potential challenges | yes | no | yes |
| Impact of environmental light and vegetation on refractive development in children: a 15-month cohort study in Qamdo, Tibet | yes | yes | no |
| DAYLIGHTING AS A BIOPHILIC STRATEGY FOR ENERGYEFFICIENT, CLIMATE-RESPONSIVE ONCOLOGY CENTRES IN HOT CLIMATES A QUALITATIVE ANALYSIS WITH REFERENCE TO MINNA, NIGER STATE, NIGERIA | yes | yes | no |

## Every disagreement on the sealed half

| title | operator A/B | model A/B | model on A | model on B |
| --- | ---: | ---: | ---: | ---: |
| No place for soul calling: Cultural factors affecting post-resettlement housing modification of the Wa ethnic group in China | yes/no | yes/yes | The paper focuses on post-resettlement housing modifications within a specific Wa ethnic village built environment in Yunnan, China. | The study collects empirical data through architectural mapping, 3D scanning, and interviews, finding that 95% of households modified their homes to accommodate cultural rituals such as soul calling. |
| From GPS Points to Travel Patterns: Flexible and Semantic Trajectory Generation with LLMs | no/yes | no/no | The paper focuses on generating synthetic trajectory data for smart city applications using machine learning models rather than studying a specific physical built environment. | The study presents a data generation framework (HTP) using large language models and evaluates its algorithmic performance against baseline computational models without reporting findings on actual human behaviors or opinions. |
| Psychological evaluation framework for AI-assisted landscape design of green spaces | no/yes | yes/yes | The study focuses on the physical design elements of urban green spaces, which are part of the built environment. | The authors conducted questionnaires to measure how participants' impressions changed in response to different visual features of the green spaces. |
| 15-Minute Employment Accessibility of Autonomous-Vehicle Feeders: A Case Study of a Shanghai Pilot Demonstration Zone | yes/yes | yes/no | The study focuses on spatial accessibility and transportation networks within specific urban station areas and corridors in Shanghai. | The paper models accessibility based on map network travel times and point-of-interest data rather than observing or surveying actual human travel behavior or perceptions. |
| Beyond the Rankings: A Tract-Level Spatial Accessibility Analysis of Urban Livability in Fargo, North Dakota, United States | yes/yes | yes/no | The study focuses on spatial accessibility to urban amenities like grocery stores, healthcare, and parks across census tracts and road networks in Fargo, North Dakota. | The paper relies entirely on spatial network modeling and census data to compute accessibility metrics, without observing human behavior or capturing human opinions. |
| Revisiting sufficientarianism in accessibility research: a review of accessibility poverty | yes/no | yes/yes | The paper focuses on urban transport networks and people's spatial accessibility to essential destinations. | The article is a scoping review of empirical studies that reports how accessibility poverty and access thresholds have been evaluated and experienced in existing literature. |
| Analyzing Digital Burnout Through the Lens of Attention Restoration Theory and Indian Psychological Frameworks | no/yes | no/no | The paper focuses on digital hyperconnectivity, psychological frameworks, and digital spaces rather than the physical built environment. | The chapter presents a conceptual synthesis and theoretical framework rather than reporting empirical findings on what people actually did or think. |
| Exploring Arctic Water–Energy–Food Infrastructure Through Facilitated Gameplay: A Study with Southern Canadian Adults | yes/yes | no/yes | The study focuses on participant interactions with a 3D digital serious game (NexusQuest) rather than examining a physical built environment directly. | The paper includes empirical findings based on qualitative analysis of participant discussions, interviews, and pre/post self-ratings of their understanding. |
| Exploring the impact of women’s free bus services on women’s mobility and quality of life | no/yes | yes/yes | The study focuses on urban public transit networks and spatial zones within the Greater Hyderabad Municipal Corporation region. | The paper uses survey data from 410 women to measure changes in their travel modes, travel costs, and perceptions of quality of life. |
| Large Language Models in public policy research: methodological opportunities, normative standards, and potential challenges | yes/no | no/no | The paper focuses on public policy research methods and large language models rather than physical buildings, neighborhoods, or urban spatial networks. | The paper presents a conceptual framework and methodological analysis for using large language models without empirical findings on human behavior or attitudes. |
| Impact of environmental light and vegetation on refractive development in children: a 15-month cohort study in Qamdo, Tibet | yes/yes | no/no | The study focuses on the surrounding natural environment, specifically greenness (NDVI), altitude, and sunlight levels, rather than the built environment or urban spatial networks. | The paper measures physical eye health outcomes (refractive error and myopia progression) via clinical screenings rather than human behavior, actions, or reported thoughts. |
| Food-Led Neighborhood Regeneration and the Fruit and Vegetable Intake of Local Residents: The Mediating Role of Food Access | no/yes | yes/yes | The paper examines food-led neighborhood regeneration and local food outlet access within urban neighborhoods in Chengdu, China. | The study analyzes data on local residents' actual fruit and vegetable intake in relation to their food access environment. |
| The Long Shadow of Housing Discrimination: Evidence from Racial Covenants | yes/no | yes/yes | The paper examines the built environment by analyzing parcel-level data, neighborhood formation, public infrastructure placement, and spatial housing segregation in urban neighborhoods. | The study measures actual historical outcomes regarding the racial composition of neighborhood residents and housing price differentials over several decades. |
| A Scalable, Interoperable Reference Architecture for AI-Enabled Urban Digital Twins: From Geospatial Data Requirements to Operational Deployment | yes/yes | no/no | The paper focuses on the software reference architecture and data infrastructure for urban digital twin systems rather than studying the physical built environment itself. | The study focuses on system performance metrics, data integration patterns, and platform architecture rather than empirical findings about human behavior or perceptions. |
| Effects of Pedestrian State and Lateral Distance on Discomfort During Encounters with Autonomous Mobile Robots | yes/yes | no/yes | The study was conducted using a virtual reality environment rather than a real-world physical built environment. | The paper evaluated human participants' perceived discomfort levels and discomfort distances during simulated encounters with robots. |
| From WhatsApp to Third Place: Storytelling, Social Ties and Disaster Recovery Among Older Adults | yes/yes | no/yes | The study focuses on a WhatsApp-based digital platform rather than physical buildings, urban neighborhoods, or real-world spatial environments. | The paper includes empirical findings from individual evaluation interviews with 24 older earthquake survivors who shared their experiences and feelings about participating in online gatherings. |
| Advancing high-stakes workforce training and learning with emerging digital twin technologies | yes/yes | no/no | The paper focuses on digital twin technologies and virtual simulation systems for workforce training rather than physical built environments. | The research is a bibliometric analysis of existing literature on digital twins and does not collect or report empirical data on human behavior or opinions. |
| Atmosphere-Aware Place Discovery: Semantic Urban Mapping with Multimodal Vibe Enrichment | yes/yes | yes/no | The paper focuses on urban environments, specifically points of interest and neighborhoods within London. | The study evaluates a computational retrieval system using an algorithmic benchmark rather than empirical observations, surveys, or behavioral data of actual human users. |
| Contextual Word Association to Explore Implicit Regional Biases in LLMs | yes/no | no/no | The study focuses on regional biases within artificial intelligence large language models rather than physical buildings, neighborhoods, or urban spatial networks. | The paper evaluates the output associations of language models under different persona prompts rather than empirical human behavior or opinions. |

## The tuning 40: the sample the prompt was fitted to

Not evidence of how well the gate works. `scope/gate@0.3.0`:

|  | agree | share | 95% Wilson | kappa | 95% bootstrap | both yes | both no | operator yes, model no | operator no, model yes |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| A and B | 32/40 | 0.800 | 0.652-0.895 | 0.595 | 0.340 to 0.833 | 13 | 19 | 6 | 2 |
| question A | 33/40 | 0.825 | 0.681-0.913 | 0.632 | 0.360 to 0.849 | 21 | 12 | 4 | 3 |
| question B | 31/40 | 0.775 | 0.625-0.877 | 0.548 | 0.268 to 0.796 | 17 | 14 | 5 | 4 |
| would run it (operator) against A and B (model) | 33/40 | 0.825 | 0.681-0.913 | 0.641 | 0.389 to 0.850 | 13 | 20 | 5 | 2 |

| title | operator A/B | model A/B | model on A | model on B |
| --- | ---: | ---: | ---: | ---: |
| Methodological specification, scoring framework and construct validation for the Small Area Quality of Life Index (SA-QoLI) | yes/no | no/no | The paper focuses on the development and validation of an index at the level of small geographic areas across the country of Ireland. | The abstract only outlines the methodological specifications, scoring framework, data corrections, and validation protocols for an index, without presenting empirical results on human behavior or perceptions. |
| The Impact of Urban Verticality on Gendered Patterns of Melanoma Incidence Across U.S. States | yes/yes | no/no | landscape-level analysis covers broad regions and whole U.S. states rather than specific local built environments, cities, or neighborhoods. | The paper uses state-level health registry data on melanoma incidence rates rather than measuring human behaviors, perceptions, or direct human actions. |
| Emotional benefits of Forest School programmes for primary school children | yes/yes | no/yes | The study focuses on natural forest environments rather than the built environment of buildings, neighborhoods, or cities. | The paper measures changes in emotional states, positive/negative affect, and self-esteem reported by primary school children before and after participating in a session. |
| DAYLIGHTING AS A BIOPHILIC STRATEGY FOR ENERGYEFFICIENT, CLIMATE-RESPONSIVE ONCOLOGY CENTRES IN HOT CLIMATES A QUALITATIVE ANALYSIS WITH REFERENCE TO MINNA, NIGER STATE, NIGERIA | yes/yes | yes/no | The paper examines the architectural design, specifically daylighting strategies and building orientation, of oncology healthcare facilities located in Minna, Nigeria. | The study relies entirely on a qualitative synthesis of existing literature and design precedents to construct a framework, without gathering new empirical data on actual human behavior or perceptions. |
| An uncertainty-driven approach to assessing urban thermal comfort across intra- and inter-city scales: insights from multiple cities | no/no | yes/no | The paper focuses on evaluating outdoor thermal conditions and spatial indicators across eight Iranian cities. | The study only calculates spatial indicators using remote sensing, census data, and expert criterion weighting, without reporting empirical findings on human behavior or perceptions. |
| An Integrated Spatial Data Infrastructure for Sustainable Tourism Planning: Development and Implementation in the Lake Ohrid Region | no/no | yes/no | The study focuses on the Lake Ohrid region, specifically examining the built environment through tourism infrastructure, transportation networks, and cultural heritage sites. | The research relies on map-based spatial modeling and suitability evaluations rather than measuring actual human behavior, perceptions, or choices. |
| Large Language Models as Research Assistants: A Cross-Disciplinary Systematic Literature Review | no/no | no/yes | The study focuses on the application of large language models in academic research environments rather than physical buildings, neighborhoods, or urban spatial networks. | The paper synthesizes empirical findings on how human researchers perform when using AI assistants, including specific speed improvements and behavioral metrics. |
| Racial residential segregation and food insecurity: Examining disparities in Black-White food insecurity across U.S. metropolitan areas | no/no | yes/yes | The paper focuses on racial residential segregation across U.S. metropolitan areas, which involves the spatial organization and neighborhoods of cities. | The study reports empirical findings on food insecurity disparities among Black and White human households based on data analysis. |
| Moral norms and consumer innovativeness independently explain sustainable tourism behavior among Vietnamese Generation Z | no/no | no/yes | The study focuses on tourists' psychological drivers and general sustainable tourism behaviors rather than specific physical built environments or spatial networks. | The study uses survey data from 302 Vietnamese Generation Z tourists to measure how moral norms and consumer innovativeness influence their reported sustainable behaviors. |
| Tax on Expressiveness: Users’ One-Way Adaptation in CUI–GIS Interaction | yes/yes | no/yes | The paper focuses on the software user interface design of conversational geographic information systems (GIS), which is a digital tool rather than the built environment itself. | The study evaluates human behavior by analyzing real-world interaction sequences and user repair strategies when encountering system rejections. |
| Multimodal urban park service accessibility and spatial distributional inequality through a multiscale assessment | yes/yes | yes/no | The study focuses on the spatial distribution and accessibility of urban parks across residential communities in Nanjing. | The paper uses spatial accessibility modeling and API-derived travel data to calculate park service metrics, without examining actual human behaviors, preferences, or perceptions. |
| SOCA: A Conversational Agent for Facility Location Problems | yes/yes | yes/no | The paper focuses on developing a computational tool (a conversational agent) for facility location problems across spatial environments. | The study demonstrates technical feasibility and software performance through worked examples, leaving human usability studies for future work. |
| Compact City Development and Environmental Sustainability in Port Harcourt Metropolis: Challenges, Prospects, and Planning Implications | yes/no | yes/yes | The study focuses on urban planning and environmental sustainability within the Port Harcourt Metropolis. | The paper includes empirical findings from questionnaires administered to key informants regarding their perceptions and opinions on compact city development. |
| Dark Fantasy, Medieval Aesthetics, Liminal Spaces, and the Backrooms: A Conceptual Essay on Atmospheric Media, Attention, and Psychological Distance | no/yes | no/no | The paper focuses on digital visual culture and virtual atmospheric environments rather than physical built environments. | The paper is a conceptual essay proposing theoretical arguments and frameworks rather than presenting empirical findings about human behavior or thoughts. |

## Cost

160 calls on the 80 papers, three passes over the tuning half and one over the sealed, $0.275. The
sealed pass was $0.0718 for 40, so about $0.80 a week for the 455 or so papers with an abstract.

## What this does not say

- One operator, one pass, 40 papers. The operator worked with a Korean translation beside the
  original; the model saw the original only.
- Only papers with an abstract, and only those citing three or more works of the review.
- These 80 are now spent. A changed criterion or prompt needs a new sealed sample.
- Nothing is wired into the daily run. The collector, the classifier and the decision logic are
  untouched, and no label from #6, #7 or here trained anything.

---

# The criteria in force (issue #11, 2026-12-28)

**Adopted on the operator's authority · κ not measured.** The operator read the disagreements above
and took the model's reading wherever the two differed. Everything above this line is the record of
#9 and is unchanged, apart from the note at the top.

A paper is in when **both** A and B hold. Translated from the Korean of the issue:

- **A.** It is about the built environment: buildings, neighborhoods, cities, or the spatial
  networks that people move through.
- **A-1.** Digital and virtual settings are not the built environment. Studies of language models,
  digital twins, virtual reality, games or messaging groups are out. So are laboratory settings.
- **B.** It has a finding on what people actually did in that environment, or on what they think:
  not only a method, a framework or a conceptual argument.
- **B-1.** Access computed from maps is not something people did: "can reach" is a calculation, not
  an observation. The same goes for prices and other computed measures.
- **B-2.** Health comes in as behavior and not as disease. Walking, exercise and sitting time are
  things people did. Short sight, refraction, incidence and prevalence are things that happened to
  them. Findings from observation, surveys and interviews count.

The prompt is `scope/gate@1.0.0`. The two leanings of #7, about qualitative work and about education
and cognitive science, are still not in it. The guidance written for `0.2.0` and `0.3.0` stays where
the criteria do not replace it: residents of a place and the siting of facilities count for A, a
wide region or a natural landscape does not.

## B-2 is asked in order

1. Is there a finding on something people did or an opinion they hold? Then **B holds**, even if a
   disease outcome is reported beside it.
2. Is there no such finding, only what happened to bodies? Then **B does not hold**.

The order matters because the usual design in work on the built environment and physical activity
runs from environment to behavior to health. "Health is out" would drop the main body of that
tradition. The operator's words: *"physical activity 등 실제 사람들의 활동과 관련된 것이지 근시나 아동
굴절 등 특정 질병과 관련된 것은 아닙니다."* (It is about what people actually do, such as physical
activity, and not about particular diseases such as short sight or refraction in children.)

## Why the kappa above does not grade this gate

- **It stands as measured**: 25 of 40, kappa 0.215 (95% -0.100 to 0.514, which includes zero), where
  answering "no" to everything agrees on 23 of 40.
- **It is about another prompt**, and the sample is spent: the judge changed the criteria after
  seeing the disagreements. What it measured is how widely the operator read the sentences at the
  time, which the operator has since said was too widely.
- **The sign of the measure turned over.** On question A the tuning half agreed on 35 of 40 with
  `0.1.0`, 32 with `0.2.0` and 33 with `0.3.0`. The operator now sides with the model where they
  differed, so on A agreement with their labels fell as the gate moved toward what they want.
  The order of events matters. The fall to 32 came with `0.2.0`, before any sentence on digital
  spaces. That sentence came with `0.3.0`, and the tuning half shows no loss from it: the one
  digital paper there was already a "no" to the model in every version. The two papers `0.3.0`
  newly lost went on the wide-region and landscape wording. Where the digital reading shows is the
  sealed half: 7 of the 8 papers on which only the operator said yes to A.

Agreement with the operator is therefore no longer the target. Neither the operator's agreement with
themselves nor agreement on a new sample is to be measured: the operator has deferred to the model,
so neither number would change what is done.

## The four papers that did not fit

| paper | now |
| --- | --- |
| Large Language Models in public policy research | the operator calls their answer a mistake; A-1 also excludes it |
| Daylighting in oncology centres, Minna | the operator calls their answer a mistake |
| 15-minute life circles, Huangpu District, Shanghai | B-1, access computed from maps |
| Refractive development in children, Qamdo, Tibet | B-2, an outcome of disease |

**This is a fit, not a measurement.** A-1, B-1 and B-2 were written after looking at these four
papers, so that they account for them says nothing about the next paper. It is a sign that the
criteria point the way the operator wants, and no count of agreement is drawn from it.
