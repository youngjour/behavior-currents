# Records that are not the papers we want

Issue #25. What stood out in #13 was mostly not weak papers but other kinds of record. Three rules
without a model (`pipeline/record_rules.py`) and one question to a model (`pipeline/paper_kind.py`)
take them out. Measured on 2026-12-29 with `scripts/record_hygiene.py`.

**The rules take out 52 of 2,007 papers in 26 weeks (2.6%), all of them through question C. The
weekly median stays at 75; the range goes from 62–100 to 60–98.** Of the seven suspect records of
#13, one is taken out and one has its title cleaned. The other five are untouched.

Nothing in the daily run uses any of this yet. The scope gate (`scope/gate@1.0.0`) is unchanged.

## What each rule takes out

"That week" is the 159 papers that the gate let in for 2026-09-21 to 2026-09-27, whatever their
journal. The 2,007 are those of 26 weeks that pass the gate and the whitelist of 224 journals.

| rule | that week, of 159 | 26 weeks, of 2,007 | weekly median without them |
|---|---:|---:|---:|
| nothing but a title | 0 | 0 | 75 |
| duplicate | 0 | 0 | 75 |
| C: study protocol | 1 | 2 | 75 |
| C: validation of an instrument | 5 | 20 | 75 |
| C: laboratory experiment | 4 | 30 | 75 |
| **all** | **10** | **52** | **75** (60–98) |
| *title cleaned, paper kept* | *1* | *0* | |

Without the megajournals the median goes from 48 to 47 (29–66). Of the 70 papers of that week that
are in the 224 journals, 65 stay.

**Why the rules without a model find nothing here**: these papers have passed the gate, and most sit
in journals that keep their records in order. Everything the gate lets in has an abstract, so
"nothing but a title" cannot occur among them. Applied before the gate they take out nothing either:
0 of the 534 candidates of that week, 0 of the 5,198 papers in the 224 journals. They matter for a
pool without a journal list. There, over all 14,921 records that cite three or more works, they find
53 bare titles, 21 duplicates and 3 titles to clean.

## Nothing but a title

**No abstract (under 200 characters) and at most three words in the title.** Both are needed. Chinese,
Japanese and Korean are counted as one word for every two characters.

- **Takes out 53 of 14,921**: 51 book chapters, one preprint, one article. "Introduction", "Big Data",
  "Water policy transfer", "Foreword", "JBH IX 9".
- **Leaves** "Neighborhood mismatch and visits" and "Network science in sports", which have four words,
  no abstract, and are papers. That is why the line is at three.

**The two records it was meant for are not such records.** "Nature-Based Solutions" and "Nature's
Playlist" have abstracts. They are chapters of books, which the title alone does not tell. #13 called
them "records titled only", and that was misread as records with only a title. The whitelist takes
both out already, since a book is not a journal.

## A title that carries something else

A note on the corresponding author, an e-mail address, a mark for a footnote, "[Author Accepted
Manuscript]" or a stray "Author" at the end is cut. The paper stays. All three in 14,921:

| before | after |
|---|---|
| Evaluación de la sostenibilidad … de la ESPAM MFL. “El primer autor es de correspondencia” | … de la ESPAM MFL |
| Connected to nature, driven to act? … high-cost behaviours [Author Accepted Manuscript] | … high-cost behaviours |
| Environmental Design and Digital Well-being … Traditional Spatial Practices Author | … Traditional Spatial Practices |

A first version also cut two sound titles, one of them ending in "Same-Grid Correspondence". Reading
the list showed it; both are now tests.

## One paper twice

Two records are one paper when they have the same DOI; or share an author and have the same title of
at least four words; or share an author and at least 60% of the shorter abstract, in runs of five
words. The published version is kept over the deposited one, then the later one.

The 60% was set on these records: the versions of one paper under two titles share 76% or more, two
different papers 52% or less. **It has not been tried on others.**

### The 21 merged, among 14,921

None is among the 159 or the 2,007.

| why | kept | dropped |
|---|---|---|
| title | Primate visual cortex spontaneously computes the beauty of objects (repository) | an earlier deposit |
| title | Kentsel düzen ve suç ilişkisi: Kırık camlar teorisi … | deposit |
| title | The Essence of Life and the Brain-Constructed World … (repository) | a second deposit |
| title | Transforming toward a BioCity … Swiss cities | deposit |
| title | Generated Data, Real Consequences: Why LLMs Are Inappropriate … | deposit |
| title | Barriers to Active and Intermodal Alternatives of Frequent Car Users | deposit |
| title | TWO SHORES, TWO PUBLIC SPHERES … | the same, published twice |
| title | Building the future for active ageing … | deposit |
| title | Who sees the sea? Sea-view potential … (repository) | an earlier deposit |
| title | Generalized Particle Systems … | deposit |
| title | Trends in sociology research methods in the 21st century … | deposit |
| title | DEMANDA POTENCIAL DE VIAGENS DO PARQUE MOSAICO … | the same, published twice |
| title | EO-based Classification and Accessibility Analysis of Urban Green Spaces … | deposit |
| title | IMPACT OF COMMUNITY PARTICIPATION ON URBAN DEVELOPMENT … KARU (repository) | a second deposit |
| title | Theoretical Exploration and Project Design for Placeness-Centered Science Education | the same, published twice |
| abstract | DO PLANEJAMENTO À PÓS-OCUPAÇÃO … | its English version, From Planning to Post-Occupancy … |
| abstract | Demonstrating +Walk: Time-Budgeted Routing and Haptic Guidance … | +Walk: A Proof-of-Concept System … |
| abstract | Children and adolescents across 23 communities learn about animals … | a deposit without a title |
| abstract | A New Meta-Heuristic for Improving General Multi-Start Procedures (repository) | the same with "With an Application to the Planar p-Median …" |
| abstract | Rooted in Place: … Rural Local Special Education Retention (repository) | Rooted in Rural: … Homegrown … |
| abstract | Measuring multidimensional housing pressure in … Australian cities | its preprint, Common-Good Housing Pressure |

One is doubtful: "+Walk" is a paper and its demonstration, at one conference.

### The two pairs of #13 are not merged

They are **separate articles**, each with a DOI and a text of its own, and not two versions of one.

- **Ugandan primary schools**: 5% of the text in common. The same 302 questionnaires analysed twice.
- **Residential mobility in Enugu**: 32% in common; one is on Enugu, the other on Aba and Enugu. The
  same author has a third (August 2026), 52% in common with the first.

Thin slices of one study are a matter of quality, and no rule on versions will catch them. Such pairs
are listed for a person (`look_alikes`, 29 pairs in 14,921) and never dropped. The whitelist takes
out all four records.

## Question C

> Is this paper a study protocol, the validation of an instrument or a scale, or an experiment in a
> laboratory setting?

`paper/kind@0.1.0`, `gemini-3.5-flash`, title and abstract only. The answer is one of `protocol`,
`instrument`, `laboratory`, `none`, after a reason in one sentence. The prompt was tried on 100
papers, half of them with a telling title, and **was not changed after that**. **Its agreement with a
person has not been measured.**

**2,096 papers, 2,096 calls, $3.48** of the $6 allowed. No unusable answer.

### Field and laboratory

The boundary is where the people were, not whether it was an experiment.

| title | answer | because |
|---|---|---|
| Environmental agency supply … in nursing homes: a cluster-randomised field experiment | none | in 36 real nursing homes |
| Window views and final exam performance: a three-year randomized controlled trial | none | real exams in real lecture rooms |
| The Change Club intervention: a cluster-randomized trial in rural communities | none | in real towns |
| Visual behavior … in outdoor campus spaces based on eye-tracking | none | eye-tracking, but at six real sites |
| Culturally Embedded Wayfinding Systems … in a High-Speed Railway Station | none | in the station itself |
| Combined effects of acoustics and indoor air quality on calculation performance | laboratory | students in a controlled room |
| Audio–Visual Conditions … Evidence from a VR-Based Repeated-Measures Experiment | laboratory | headsets in a controlled setting |
| Where Youth Look in Urban Public Space: An Eye-Tracking Study | laboratory | photographs on a screen |

Of the 2,007, 59 have a title that speaks of an experiment, a trial or virtual reality and were kept.
In 20 of them drawn at random, none was a laboratory study by its reason. Four more were kept although
the title says validation or laboratory: eco-villages as "socio-spatial laboratories", an indicator
system, a prediction model, and a review.

### Mistakes, looked for in what was taken out

Drawn at random with seed `20270102`, at most 20 of each kind. Read by the agent that made this, from
the title and the model's reason. **That is not a count by the operator.**

**Protocol, both of 2.** One is wrong: "Co-Designing a School-Based Citizen Science Protocol" reports
how pupils designed one and is not the announcement of a study.

- Data-driven agile planning for responsible mobility: a study protocol for … AgiMo
- Co-Designing a School-Based Citizen Science Protocol to Investigate Tire-Related Pollutants in Barcelona ⚠

**Instrument, all 20.** Four are doubtful: the instrument may not be the main result.

- Cross-cultural adaptation and validation of the Conjoint Community Resiliency Assessment Measure (CCRAM) among Chilean adults
- The global validation and results of an assessment tool for urban age-friendliness
- Development, Pilot Testing, and Validation of the System for Observing Travel-Related Activity on Urban Roads (SOTRAVEL)
- Citizen engagement in practice: Prioritizing and monitoring factors that influence citizen engagement ⚠
- Developing the Chinese Version of the Sheffield Care Environment Assessment Matrix (C-SCEAM)
- Travel captivity as choice, voice, and power: a multidimensional framework and scale development
- Measuring neighbourhood walkability for older adults: development and pilot validation of a multidimensional scale
- Benefits of everyday encounters while being out and about: The neighborhood familiarity scale
- Neighbourhoods as sites of joint well-being production: Developing a culturally sensitive instrument for older adults
- Developing the scale for evaluating residents neighborhood cohesion in Hutong
- Measuring residents' perceptions of social-ecological healthy communities
- An evaluation scale for the cultural value of heritage buildings ⚠
- Measuring Urban Transport Sustainability from the User Perspective: Scale Development, Cross-City Invariance …
- Development of the Perceived Low-Carbon Building Literacy Scale for Adult Building Users
- Regional rail interior design: assessing the Mobility Design Gender Gap (MDGG) in Germany ⚠
- Measuring commuting satisfaction: validation of the commuting satisfaction scale in the Australian context
- Psychometric properties of the Italian Place Standard Tool for Children
- Assessing age-friendly urban environments in Indonesia: Validation of the Indonesian … questionnaire (AFCCQ)
- The relationship between urban road design, perceived walkability, and walking behavior ⚠
- The NeuroDesign/NeuroArchitecture Index (NDIX)

**Laboratory, 20 of 30.** Two are doubtful: the setting was controlled, and whether it was a laboratory
the abstract does not say.

- The Design of a Seniors Emergency Medicine Centre Using Virtual Reality as a Pre-Occupancy Evaluation Tool
- Where Youth Look in Urban Public Space: An Eye-Tracking Study … in Jaipur, India
- Stress recovery effects of visual exposure to bamboo landscapes in urban parks
- Combined effects of acoustics and indoor air quality on calculation performance
- Inclusive public transport in the digital era: … journey-planning apps, fare procedures, and age-related barriers ⚠
- Performance environment conditions and acute psychophysiological responses in university music students
- Spatial Configuration and Multisensory Experience in Art Exhibitions
- A study on the emotional evaluation of rural greenways based on multimodal data
- Skin temperature as input to behavioral thermal adaptation for energy-efficient HVAC control
- Audio–Visual Conditions and Restorative Responses in Urban Village Public Spaces
- Train Door Pedestrian Flows with Non-compliance: Experimental and Field Data in a Railway Context ⚠
- When vernacular cues work: Visual attention and identity legibility in commercial streets
- Soundscape evaluation of urban street canyons
- Residents' and Tourists' Visual Perception of Historic Urban Public Spaces: Evidence from Eye-Tracking …
- Quantifying Urban Spatial Visual Density by Integrating Real-Scene Reconstruction with … Eye-Tracking
- Cultural Landscape Perception and Visual Attention Across Spatial Configurations of Historic Bridge Settings
- Environmental–behavior interactions in older adults' bathroom activities … motion capture data
- Spatial Configuration and Meaning-Related Perception in Aba Tibetan Dwellings: A Space Syntax and VR Study
- How spatial morphology influences visual perception of ritual spaces in traditional Chinese villages
- Audiovisual characteristics, patterns, and facial-expression responses in an under-viaduct green space

**Most of what falls under "laboratory" is not indoor climate or acoustics but eye-tracking and virtual
reality on streets, parks and villages.** By the letter of A-1 they should not have passed the scope
gate ("neither does a laboratory setting"; virtual reality is not the built environment). They are
also a common way to study how people see places. Whether to lose them is for the operator to say.

For title only and duplicates there is nothing to draw from in the 159 and the 2,007. Twenty bare
titles from the 14,921 were read: all are book chapters without an abstract.

## The suspects of #13

| record | what happens |
|---|---|
| Acoustics and indoor air quality on calculation performance | **out**, C: laboratory |
| ESPAM campus, with a note on the corresponding author | title cleaned, **stays** |
| Medical marijuana industry in Oklahoma communities | stays: a survey of residents |
| Nature's Playlist | stays: a book chapter with an abstract |
| Nature-Based Solutions | stays: a book chapter, a choice experiment with residents of seven countries |
| Landscape planning, Federal Polytechnic Bali | stays: a survey on a campus |
| Landscape planning, Plateau State Polytechnic | stays: a survey on a campus |

**One of seven.** What is wrong with the five that stay is their subject, their venue or their form of
publication, and the rules here ask about none of these. The whitelist takes out all of them; it lets
in only the acoustics study, and C takes out that one. So **the two together take out all seven**.

The others that #25 names are all caught by C: the Brazilian NEWS-A and the Italian Place Standard Tool
as instruments, the Day2Day study as a protocol.
