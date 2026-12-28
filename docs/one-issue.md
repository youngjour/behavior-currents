# One week, made into one issue

What issue #13 asked for, made with `scripts/one_issue.py` on 2026-12-28. **It is not what the
service would produce**: the candidates are the census of #2 and not the inherited collector, which
sees 21.3% of them. Nothing was published, indexed or sent.

The question it is for, to be answered by reading the page and not from a number:

> **Having read this one issue, can you say what this lab studies?**

## The week and the draw

- **Week: 2026-09-21 to 2026-09-27.** Of the 23 settled weeks, those holding the first of a month
  were left out, and this one is nearest the median of 535. It is exactly 535.
- **535 candidates**, 534 after one title deposited twice was counted once.
- **97 have no abstract** (18%) and were not judged. They are listed apart at the foot of the page.
- **437 were read by the gate** (`scope/gate@1.0.0`, `gemini-3.5-flash`): **159 in, 278 out**.
  Of those out, 126 failed on B alone, 59 on A alone and 93 on both.
- **Ten were drawn at random from the 159**, seed `20261230`, committed before the gate was run.
  Nobody chose or swapped any.
- **Cost: $1.037**: the gate $0.978 for 437 calls, the summaries, tags and headline $0.059 for 21.
  The gate costs more than #9 suggested because the prompt is longer.

The gate was adopted on the operator's authority and its agreement is not measured
(`docs/scope-gate.md`), so "in" here means that a model said so.

## Before reading the lists

Seen by the agent that made this, from titles and the model's reasons. Not a count of errors.

- **Several of the 159 look doubtful**: a survey on the medical marijuana industry, a laboratory
  experiment on acoustics and air quality (A-1 leaves laboratories out), the cabin of an autonomous
  vehicle, and records titled only "Nature-Based Solutions" and "Nature's Playlist".
- **Two studies seem to be in twice** under different titles: biophilic dimensions in four Ugandan
  primary schools, and residential mobility in Enugu. Only identical titles were merged.
- **Of the ten, two sit at the edge**: gastronomy tourism in Malang, and public spending in Jayapura.
- **Among the 20 left out**, one may be worth a look: community engagement in Toronto, which the
  model read as a framework only.
- **One summary misleads by omission.** On older residents of towers it gives the lift as the driver
  of isolation in Dubai and leaves out that loneliness was reported least there. Summaries are as
  the model wrote them; the editor's note states both.
- **Summaries are rephrased**, but four of the ten hold a run of 8 to 12 words that is also in the
  abstract. Three are names (a method, four place types, six cities) and one is a statistical result.
- The summary prompt is the inherited one, written for urban data science.

## The editor's note, a draft

Written by Claude for the operator to rewrite. Its first sentence says what the lab reads for; that
was taken from the scope criteria and not from the lab.

> We read for one thing: what people actually do in buildings, streets and cities, and what they say about them. The ten papers below were drawn by lot from a week that held 159, and we left the draw alone, because an ordinary week says more about a field than a flattering one. What caught us is how often a place works differently from its reputation. The wait for the lift isolates older residents of Dubai's towers, and yet they report less loneliness than their counterparts in Muscat or Mashhad, with sky gardens and residents' associations doing some of the work. Young adults in Greater Jakarta who are satisfied with home and work fare better in mind; satisfaction with the celebrated "third place" shows no clear link. In Yogyakarta that same third place turns out to be four kinds of place, not one. And thirty years of studies on road building still point the same way: new capacity fills with new driving. One or two papers here sit at the edge of our subject. They are part of the week too.

To change it, edit `runs/one_issue/editor_note.txt` and run `scripts/one_issue.py build`. The
model's answers are cached, so that costs nothing.

## The lists

### In scope: all 159

The ten on the page are in bold.

- A Brazilian version of the Abbreviated Neighborhood Environment Walkability Scale (NEWS-A)
- A Conjoint Analysis of Silver Town Selection Attributes: The Roles of Temporal Distance and Construal Level
- A copula-based spatial justice index for pedestrian-vehicle interaction on school streets
- A multi-timescale post-occupancy evaluation of indoor environmental quality in an occupied university building
- ACCOUNTING FOR BIODIVERSITY: Periphery Urbanization, Environmental Conflict, and Spatial Inequality in Monetizing the Value of Nature
- An Analysis of the Pattern of Residential Mobility in Nigeria Urban Cities: Case of Aba and Enugu Metropolis
- An Explainable Multi-Modal Deep Learning Framework for Investigating the Influences of Dynamic Environmental Exposure on Momentary Stress
- Associations between green space exposure and climate anxiety among Chinese university students: the role of school-based and leisure-time physical activity, nature connectedness, and perceived stress
- **Associations between home, workplace, and third-place satisfaction and mental health among young adults: a sequential mixed-methods study in Greater Jakarta**
- Between spatial continuity and everyday life: A relational approach to urban identity in Kemeraltı (Izmir-Türkiye)
- Beyond Driving: Envisioning Activities in Future Autonomous Vehicles through Experience-Centered Design
- **Beyond the Plate: Perceived Coolness in Gastronomy Tourism and Its Impact on Memorable Experiences and Digital Storytelling**
- Biophilic design components and their associations with health, happiness, and vitality in residential complexes: a systematic review
- Building-envelope perception, year-round thermal vulnerability, and age-friendly housing for low-income older adults in Daejeon, South Korea
- Bus stop environment, perceived safety, and commute satisfaction: policy insights from Riyadh
- Campus Built Environment and University Student Health in a Cold-Climate City: Mediating Roles of Daily Leisure-Time Physical Activity and Perceived Environment
- Cargo bikes and car-free lifestyle: A critical review of the literature and a research agenda
- City branding and urban perception: Empirical evidence from Melaka, a UNESCO World Heritage City
- Collaborative Wayfinding: A Critical Review
- Combined effects of acoustics and indoor air quality on calculation performance: a laboratory experiment and a lab-dilemma investigation
- Community meal services for older adults and healthy aging: a structural equation modeling study in Nanjing, China
- COMMUNITY-BASED SOCIAL MECHANISMS FOR AGING IN PLACE: FAMILY CARE, LOCAL GOVERNANCE, AND LONG-TERM CARE IN NORTHEASTERN THAILAND
- Community-Led Flood Adaptation in an Unregulated Settlement: Environmental Learning, Collective Action, and Flood Governance in Amman, Jordan
- Commuting matters: Association between work travel and perceived health and well-being in Canada
- Componential cognitive correlates of wayfinding in 5- to 6-year-old children: perspective taking, working memory, and nonverbal reasoning
- Consistent Positive Associations and Method-Dependent Rankings of Perceived Biophilic Dimensions in Four Ugandan Primary Schools
- COVID-19 lockdowns and their effect on energy use in residential buildings: a longitudinal comparative study of three Melbourne households
- Cross-boundary household waste flows and service inequality in a peri-urban settlement in Indonesia
- Design anthropology for transforming power relations in societal transitions
- Designing walkable streets: Exploring nonlinear effects of street-level built environment on older adults’ walking intention
- Determinants that Influence Residential Mobility in a Typical Sub- Sahara City: Case of Enugu City
- Determination of the sufficiency level of overhead shading structures in urban landscape: the case of Baku
- Determining the facts that matter in complex decision-making: A critical realist framework of identifying valid knowledge in planning
- Developing a Mathematical Model to Measure Quality of Life in Social Housing Through Spatial and Urban Design in Iraq
- Differences in spatial patterns of inter-city travel from the perspective of traffic networks: New energy vehicles versus fuel vehicles
- Do Assumptions About Cultural Ecosystem Services Hold in the City? An Intersectional PPGIS Assessment of the Natural–Urban Dichotomy in Chile
- Domestic gardens as rainwater testing grounds: understanding landowner motivations in co-constructing small-scale nature-based solutions in Brussels-Capital Region
- Embedding Virtual Reality in Urban Planning Workflows: Resource‐Efficient Participation Using Existing Spatial Data
- Enhancing Learning Environments Through Landscape Planning, Case Study of Plateau State Polytechnic (Main Campus, Heipang), Barkin Ladi, Plateau State, Nigeria
- Europeans’ travel mode choices for accessing green spaces vary by country, trip characteristics and socio-demographic group
- Evacuation and return behavior of residents and visitors during the 2025 Kamchatka far-field tsunami in Japan
- **Evaluación de la sostenibilidad de la infraestructura verde del campus de la ESPAM MFL. “El primer autor es de correspondencia”**
- Evaluating Healing-Built Environment Principles in South-Western Nigerian Hospitals: Patients' Perceptions, Integration and Implications for Healthcare Design
- Evaluating Planning Boards: Insights from Appointed Officials
- Evaluating the Effect of Enhanced LED Street Lighting on Nighttime Crime in Newark, New Jersey
- Evaluating the reach and equity of public spaces in Mexico City using mobility data: the case of the Utopías in Iztapalapa
- Exploring Biophilic Architectural Elements to Enhance Visual Connection in the Design of Bingham University Medical Centre, Karu
- Exploring the relationships among air pollution, blue-green space exposure, and subjective well-being in China’s Aging Society
- Exploring the spatial dynamics of intra- and inter-racial violence: impact of movement patterns and social interaction
- Exploring the therapeutic benefits of a community garden and nature-based project designed for people experiencing homelessness: A qualitative study
- Field-derived pareto-informed adaptive thermal comfort thresholds for summer overheating assessment in eastern mediterranean social housing
- Financial resources as a structuring force in women’s urban mobility: Practices, constraints, and strategies in Yaoundé
- Finding Urban Happiness: Residents' Happiness and the Socio-Spatial Landscape of Naga City, Philippines
- Food-Led Neighborhood Regeneration and the Fruit and Vegetable Intake of Local Residents: The Mediating Role of Food Access
- **From Fiscal Asymmetry to Affirmative Basic-Service Delivery: Expenditure Performance and Spatial Coverage**
- Green Regeneration or Green Gentrification? The Effect of Early Information and Residential Support
- Green space exposure predicts manic episodes in bipolar disorder: one year longitudinal analysis using smartphone-derived GPS data
- Historical markers and heritage tourism: stakeholder insights from coastal Georgia
- Housing type mix as a lever for sustainable urban mobility
- How Micromobility is Reshaping Urban Mobility: A Systematic Literature Review
- Illuminating crime prevention: Evidence from Washington, DC's street lighting upgrade
- Impact of Landscape Planning on Campus Experience: A Case Study of Federal Polytechnic Bali, Taraba State, Nigeria
- Income-based fare discounts and fare capping for low-income riders: effects on ridership and access
- Influences of the built environment in physical activity participation in individuals with disabilities: a systematic review
- Integrating Artificial Intelligence and Augmented Reality for Organisational Strategy, Change, and Innovation in Urban Governance
- Integrating Community Needs into Blue-Green Infrastructure Planning: A Stakeholder-Driven Co-Design Framework
- Integrating Field Audits and Visual Composition: A Multi-Source, Multilevel Study of In Situ Emotional Valence in Public Spaces
- Integrating hydrodynamic modelling and nature-based solutions for urban flood resilience: a retrofitting framework in the vicinity of George Town UNESCO World Heritage Site
- Integrating Tourist Satisfaction into Recreational-Service Diagnosis and Visual Optimization Simulation in National Forest Parks Using vLLMs
- Investigating effects of day-to-day variations in environmental exposure on the human brain: study protocol for the Day2Day Environment project
- Is there a new ‘right to Milan’? Neo-normative control and spacing practices in post-pandemic corporate spaces
- Is urban rewilding taking root? Exploring local authorities’ perspectives on challenges and opportunities in the United Kingdom
- Living Away from Home During Emerging Adulthood: The Role of Place Attachment in Psychological Well-Being
- Magnitude and frequency of hurricane experiences shape community preparedness in distinct ways
- **Melampaui Tempat Ketiga: Spektrum Tipologi Ruang Sosial Urban di Yogyakarta**
- Nature's Playlist
- Nature-Based Solutions
- Neighborhood-Scale Built Environment and Low-Carbon Travel: Empirical Evidence from 108 Communities in Beijing’s Fengtai District
- Objectively Measured Life Space Using Participants’ Mobile Phones: Cross-Sectional Study
- Online Community Engagement, Social Acceptance, and Planning Legitimacy: Responses to Urban Development Priorities in Municipal Facebook Comments from Constanța, Romania
- Outdoor neighborhood environment affordances and children’s perspectives: a framework for low-income neighborhood
- Outdoor school-based nature education programs improve social life and vitality: evidence from a six-wave longitudinal study on Italian secondary school students
- Outdoor wayfinding in the age of digital technology and neurophysiology: a systematic literature review
- Pedal power vs. battery boost: An in-depth analysis of the dichotomy and symbiosis between traditional and electric bike-sharing
- Perceived community exercise environment and loneliness among middle-aged and older adults in China: psychosocial-behavioral associations, latent profiles, and network analysis
- Perceived faith-oriented public-space environments, activity participation, and social connectedness among older adults in Quanzhou Ancient City
- Perceived Restorativeness Across Image-Derived Visual Space Types in Urban Parks: A Scene-Based Multilevel Evaluation
- Perceptions of the medical marijuana industry in Oklahoma communities
- Person–environment fit in aging in place: A digital support layer and inequalities in environmental satisfaction among urban empty-nest older adults in China
- Physical Performance and Daytime Sleepiness as Correlates of Life-Space Mobility in Community-Dwelling Older Adults
- Places of Opportunity? The Role of Neighbourhood Socioeconomic Advantage on Upper Secondary Education Attainment Among Young Descendants of Immigrants in Denmark
- Planning in the margins: reflections on forum-led neighbourhood planning in England
- Post-2000 Urban Sprawl in Erbil, Iraq: Impacts on Urban Form, Socioeconomic Dynamics, Culture, and Quality of Life
- Pricing and Financial Incentives for Modal Shift from Private Cars to Sustainable Transport: A Systematic Review
- Psychometric properties of the Italian Place Standard Tool for Children: validation in primary school children within the PNC Clima national programme
- Psychosocial determinants of active living: the role of social capital, public space use, and barriers to sport in Mexico City
- Public transportation use and online shopping behavior among older adults: insights on the effect of the pandemic from the National Household Travel Survey (NHTS) data and the Environmental Protection Agency (EPA) smart location database
- Ranking Perceived Biophilic Dimensions is Method-Dependent: Evidencefrom Four Ugandan Primary Schools
- Reconfiguring urban tourism systems after COVID-19: a bivariate mobility configuration analysis of leisure mobility in Indonesia
- Regional rail interior design: assessing the Mobility Design Gender Gap (MDGG) in Germany
- Reimagining urban aging: wellbeing of older adults in high-rise group housing in Ghaziabad, India
- Relaxation offered by nearby natural environments differs by socioeconomic status
- Renewable-energy Mobility and Social Sustainability in African and Asian Cities: A Comparative Documentary Case Analysis
- Research on the Differentiation Pattern and Sustainable Optimization of Residential Employment Relationships in Linear Cities: A Case Study of Lanzhou, China
- Research Trends and Future Agenda on Urban Amenities: A Bibliometric Analysis and Critical Review
- Residential Parking Disparities in Smart-Capable Domestic EV Charging Access: A Two-Stage Decomposition Using England’s 2024 National Travel Survey
- Residential relocation, neighborhood walkability, and changes in walking activities in the Tokyo Metropolitan Area: a cross-sectional study
- Rethinking ethnic involvement in urban community gardens: Evidence from Oxford, UK
- Rethinking Infill Development: A Regulatory Ecosystem Perspective from Riyadh, Saudi Arabia
- Ritual immersion and experiencescapes: ethnographic insights from the Yao Panwang Festival
- Seniors’ experiences in smart communities across day and night: Evidence from vision-language models and explainable AI
- Sensory Architecture and Emotional Regulation: A Literature Review Toward the Design of a Calming Center for Anxiety Crisis Management
- Service Scale and Level: How Origin–Destination Interactions Shape Intercity Travel Flows Within Mega-City Regions
- Should this become a street or a road? The design up/design down choice matrix
- Sidewalks for Students: Google Street View Measures of Walkability Around Schools and Chronic Absenteeism Rates
- Slogan handwritten effect: How fonts of environmental slogan affect tourists’ garbage sorting intention
- Socioeconomic disparities in urban exposome in pregnant women in Yazd Birth Cohort study
- Soundscape evaluation of urban street canyons: Effects of height-to-width ratio and nature-based interventions
- Soundscape Heritage in Historic Environments: Implications for Authenticity-Oriented Sustainable Conservation
- Spatial Characteristics of Outdoor Spaces That Support User’s Activities within Hospitals in Abuja, Nigeria
- Spatial Mismatch Between Street Space Quality and Public Sentiment: A Multilevel Spatial Diagnostic Approach
- Staying connected in a changing world: home-dwelling older adults experiences of belonging, well-being, and barriers to social life
- SUSTAINABLE HOUSING DEVELOPMENT THROUGH BIOPHILIC DESIGN: STAKEHOLDER PERSPECTIVES OF DEVELOPERS AND RESIDENTS
- Sustainable Leisure-Oriented Bus Use in a Motorizing City: Car Ownership, Perceived Barriers, and Evidence from Harbin, China
- Sustained travel intensity and narrower extent among older adults in Hong Kong
- The Application of Liminal Space Aesthetics in Building Space for Stress Alleviation among Young Adults
- The Association Between Residential Movement and Successful Aging: Evidence from the Korean Longitudinal Study of Aging
- The association of neighborhood social media use on social cohesion and sense of community in Nevada adults during the COVID-19 pandemic
- **The empirical evidence for induced travel and implications for practice**
- The global validation and results of an assessment tool for urban age-friendliness: A great leap forward towards an age-friendly world
- The library as a healing space: A systematic review of therapeutic functions
- **The Longitudinal Relationships Between Sense of Place and Pro-Environmental Behavioral Tendencies of Adolescents: Evidence from Chinese Secondary School Students**
- The Multitasking Distortion in Railway Passenger Well-Being: Intrinsic Motivation, Digital Media Usage, and the Moderating Role of the On-Train Environment
- The Role of Human–Place Relationships in Post-Earthquake Psychosocial Resilience: An Interpretative Phenomenological Analysis of the Case of Antakya
- The role of park environment design in enhancing elderly holistic well-being: an SEM − based study
- The role of social connections in the racial segregation of US cities
- The roles of governance and organizations in affordable housing outcomes for low-income households: A case study of four neighborhoods in Columbus, Ohio
- Thermal Comfort of Waterfront Walkways in Urban Parks: Objective Environmental Conditions and Subjective Perceptions
- Tourscape, cultural identity, and loyalty in a themed cultural precinct: A study of Datang Everbright City in Xi’an, China
- Towards healthy ageing in ASEAN: the roles of age-friendly communities, social engagement, and healthy behaviors among older adults
- Transforming on-street parking in the city center: Evidence on public acceptability before and after implementation
- Two-Hourly Urban Vitality Dynamics and Spatiotemporal Heterogeneity of Built-Environment–Vitality Associations at the Parcel Scale: Evidence from Zhengzhou, China
- Uncovering Disparities in Rideshare Drivers’ Earning and Work Patterns: A Case Study of Chicago
- Understanding users’ and technology developers’ perspectives on smart home technologies
- Unsafe Locations in Semi-Rural Sweden: The Where, What, When, and Why
- Urban green spaces as recreational facilities: Resident perceptions, utilization patterns, and well-being in Valenzuela City
- **Urban Growth Dynamics, Business Location Decisions and the Changing Geography of Service Employment in South-South Nigeria**
- Urban Mobility Barriers and Opportunity Exclusion: Evidence from 40 Indian Cities
- Urban regeneration and health: Quasi-natural experimental evidence from China
- Urban sunflower field landscape perception and visitors’ behavioral intentions: The serial roles of perceived restorativeness and emotional experience
- Vehicle Trip Generation Modeling Based on Building Characteristics and Commercial Activities in Commercial and Service Areas
- **Vertical neighborhoods: a phenomenological study of aging in place in high density urban environments**
- **Visibility and natural surveillance in victimized pharmacies: a CPTED assessment with augmented reality**
- Visible Greenery and Visual Composition in Urban Views: A Matched-Scene Experiment on Restorativeness and Preference
- What shapes resident segments? A predictive model of sustainability representation of food festivals
- When the Environment Becomes the Interface: Multisensory Environmental Interfaces for Human-AI Interaction in Autonomous Vehicles
- WiFi sensing for urban analytics: An open-source R toolkit
- Yeşil Bina Kriterlerinde Teknik Performans ile Kullanıcı Farkındalığının Karşılaştırılması
- “It is a sham process with participation.” Ten forms of citizen participation for sustainable development in the Norwegian Arctic

### Left out: 20 of 278, at random

| title | A | B | the model's reason |
| --- | ---: | ---: | ---: |
| Developing an epidemic-adjusted walkability index to analyze pandemic-resilient urban areas: a data driven GIS-based multi-criteria approach | yes | no | The paper measures COVID-19 infection rates as health outcomes rather than observing human behaviors, activities, or opinions. |
| Decomposing Uncertainty in Spatial Accessibility Estimates of Urban Park Using Uncertainty Analysis and Global Sensitivity Analysis (UA-GSA) | yes | no | The paper uses computational modeling, spatial accessibility indicators, and global sensitivity analysis without observing actual human behaviors or measuring public opinions. |
| Solution methods for pricing and fleet management in shared automated vehicle services considering supply-demand dynamics, congestion, and income heterogeneity | yes | no | The study relies on computational models and optimization algorithms to simulate transport demand and fleet management rather than reporting observed human behaviors or survey data. |
| A vector navigation and inference architecture can construct universal cognitive maps for abstract reasoning | no | no | The paper investigates computational models of spatial cognition and abstract reasoning in the brain rather than any physical built environment. |
| An integrated framework for youth digital participation through case study analysis of heritage youth organizations | no | yes | The paper focuses on youth digital participation and digital media platforms within cultural heritage organizations rather than physical built environments. |
| Feature Selection for Multidimensional Poverty Measurement: Taming Indicator Dimensionality | no | no | The study analyzes a national household survey across India to evaluate poverty measurement indicators rather than focusing on specific built environments, buildings, or urban spatial networks. |
| Trayectorias de barrio y desigualdad en España (1991-2011). Una propuesta para el análisis contextualizado del cambio urbano en los barrios intervenidos por la Iniciativa URBAN I | yes | no | The study relies entirely on census data and calculated socioeconomic measures to categorize neighborhood trajectories, without evaluating individual human behaviors, activities, or reported opinions. |
| Auditory–Olfactory Integration in Simulated Natural Environments Dissociates Neural and Subjective Responses in Visually Impaired Individuals | no | yes | The study was conducted using simulated sensory environments via recorded audio and odor diffusers in a laboratory setting rather than an actual built environment. |
| DELIVERABLE 1.3 CircEUlar policy recommendations to smooth circular economy for climate change mitigation | no | no | The document focuses on high-level European circular economy policies and stakeholder engagement processes rather than specific physical built environments like buildings or neighborhoods. |
| Impact of Poor Housing Planning and Its Effects on Heat Emissions in Lokoja Metropolis | yes | no | The paper is a conceptual review assessing environmental factors, heat emissions, and socio-economic or health implications without reporting empirically observed human behaviors or survey responses. |
| Artificial Intelligence for Grounding Systems in Smart Cities: A Systematic Review of Direct and Transferable Evidence for Design, Monitoring, Predictive Maintenance and Infrastructure Resilience | no | no | The paper focuses on electrical infrastructure, grounding systems, smart grids, and AI computational models rather than physical spaces like buildings or neighborhoods built for human activity. |
| Terrain–Infrastructure Interactions and Modeled Freight Trip Attraction in a Mountainous City: Evidence from Chongqing, China | yes | no | The paper relies on modeled freight trip attraction and route-level datasets derived from firm attributes rather than observing or surveying actual human decisions or actions. |
| The risks of dichotomising ordinal outcomes: A spatial analysis of self-rated health in Western Europe | no | yes | The study analyzes data across multiple countries in Western Europe as a whole region rather than focusing on specific built environments, cities, or neighborhoods. |
| Artificial Societies Benchmark: A Validation Framework for Synthetic Research | no | no | The paper focuses on evaluating artificial language models and synthetic populations rather than physical built environments like buildings or cities. |
| Spatial Dynamics of Urban Expansion and Planning Disparities in the Islamabad–Rawalpindi Conurbation | yes | no | The research focuses exclusively on spatial metrics, land-cover changes derived from remote sensing, and urban growth indices, without measuring human behavior, survey responses, or opinions. |
| Peri-urban coastal morphological transformation and emerging slum risk: a comparative assessment of spatial vulnerability and resilience | yes | no | The study relies entirely on GIS, land-cover modeling, Space Syntax calculations, and spatial indices without gathering data on human behavior or opinions. |
| Don't Lead with Climate, Lead with Local Aspirations: Fostering Meaningful Community Engagement in Toronto | yes | no | The paper introduces a conceptual hypothesis and framework for community engagement methods rather than reporting empirical findings on actual human behavior or public opinions. |
| One Model Is Not a Crowd: Multi-LLM and Aspect-Conditioned Diverse Comment Generation | no | no | The study focuses on online comment spaces on YouTube and digital communications involving large language models, rather than physical built environments. |
| Designing for the Feed: How social media shapes environmental aesthetics and urban Quality of Life | yes | no | The study is entirely theoretical and relies on a literature review to propose a conceptual framework without reporting empirical findings on human behavior or opinions. |
| Le Riad marocain: Ingéniosité vernaculaire et lecture contemporaine par les neurosciences | yes | no | The article is a theoretical comparison and literature review examining vernacular architectural principles through neuroscience concepts, without conducting its own original empirical investigation into human behavior or user feedback. |
