# Behavior Currents

A scan of behavior-based architectural and urban research: what appeared, what
it found, and why it matters.

**This is being built. Nothing has been published yet, and nothing here runs on
its own.**

- **The scope is not defined.** "Behavior-based architectural and urban research"
  is the subject; which papers that does and does not include has no operational
  definition yet.
  [Issue #2](https://github.com/youngjour/behavior-currents/issues/2) is the
  survey that measures it, and how often to publish depends on the answer.
- **There is no classifier for it.** `models/` is empty, and the `classify` stage
  refuses to run until one is trained.
- **The archive is empty.** `content/` starts here.
- **It is not deployed, indexed or mailed.** `site.published` is `false`, there is
  no address, and the delivery backend writes to a local file.

## Where the code comes from

The pipeline and its full git history were copied from
[`latentpublics/urban-currents`](https://github.com/latentpublics/urban-currents),
a daily scan of urban data science research, at commit `01f57b2f`. That service
is separate and still running. The history was not rewritten, because it is the
record of why the code is the way it is.

Three things still describe that service rather than this one:

- the Python package (`urban-currents`) and the command (`uc`), whose names were
  kept on purpose;
- the sources, vocabulary, prompts and thresholds in `vocab/`, `config/` and
  `pipeline/`;
- everything in `docs/`: the specification, the operations manuals, and the
  Phase 0 [ledger](docs/phase0-ledger.md) and [report](docs/phase0-report.md),
  whose figures are measurements of urban-currents.

## How it works

```
collect → dedup → gate → classify → select → link → summarize → score → issue → preview
```

- **collect** — arXiv and OpenAlex. Raw responses are preserved verbatim.
- **dedup** — a preprint and its journal version are one paper; a preprint that
  is later published updates in place rather than headlining twice.
- **gate** — a keyword filter in front of the high-volume arXiv categories.
- **classify** — logistic regression over local embeddings, giving a calibrated
  probability.
- **link** — topics, authors and institutions come from OpenAlex verbatim.
  Methods, data and tools are matched against a controlled vocabulary.
- **summarize** — what a paper did and why it matters, from the abstract alone.
  Bibliography never comes from the model.
- **score / issue / preview** — picks a lead paper, or declares a quiet day.

No database. The content is JSON in git, and the site is static HTML built from it.

## Running it

```bash
uv sync
uv run pytest -q                 # no network, no keys

uv run uc site --no-review       # builds site/ from content/
```

`uc run` stops at `classify` until there is a trained model, including on the
built-in sample papers.

## Repository

```
pipeline/      the stages; models.py is the single source of schema truth
scripts/       one-time builders and measurements
content/       published output (empty)
vocab/         controlled vocabulary and source lists (from urban-currents)
config/        scoring weights and pipeline settings
runs/          raw responses, metrics, caches, labels
models/        trained classifiers with their metrics (empty)
docs/          urban-currents' specification, manuals and measurements
tests/         run with `uv run pytest`; no network, no keys required
```

Work is directed in issues and reported in pull requests.

## Licence and attribution

Content derived from OpenAlex, which is CC0. arXiv metadata is used under
arXiv's terms of use.

Thank you to arXiv for use of its open access interoperability. This service was
not reviewed or approved by, nor does it necessarily express or reflect the
policies or opinions of, arXiv.

Papers are always linked to arXiv; no PDF or source is served from here.
Abstracts are read but never republished — summaries are written from the facts
in them, because the abstracts themselves stay under their publishers'
copyright.
