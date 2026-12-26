# Behavior Currents — working conventions

This code was copied, history included, from `latentpublics/urban-currents` at
`01f57b2f`. That repository is a separate service that is still running: **read
it, never write to it** — no commits, pull requests or issues.

`docs/PRD-phase0.md` is the specification of *that* service. It still explains
why the pipeline behaves as it does, so read it before changing pipeline
behaviour, but its subject, sources and thresholds are not decisions about this
one. The scope of this service is not defined yet (issue #2).

The package is still called `urban-currents` and the command is still `uc`, on
purpose. Renaming them is separate work.

## Where the working record goes

**Here, in public.** There is no private notes repository.

- **Directives are issues.** Read the issue, and the comments on it, first.
- **Reports are pull request bodies**: what changed, what was measured and over
  what population, what was left alone and why.
- **What is left over becomes a new issue**, not a line in a report.
- There is no `prompts/` directory. Do not create one.

Everything written here is read by strangers. Do not put secrets, personal data
or unfinished judgements about named people in an issue, a pull request or a
commit message.

Comments in the code cite batches ("0Q", "1P") and `D`-numbers. Those refer to
the urban-currents working record, which is not public; the comment is meant to
stand on its own. Commit SHAs quoted from before that repository's history was
rewritten no longer resolve.

## Standing rules

- **English for anything published or executed.** Code, comments, docstrings,
  identifiers, commit messages, `README.md`, render templates, and everything
  under `content/`. Issues and pull requests may be in Korean, and so are
  `docs/PRD-phase0.md`, `docs/phase0-ledger.md` and `docs/OPERATIONS.ko.md`.
- **Nothing runs on a schedule.** Workflows are `workflow_dispatch` only until an
  issue decides otherwise; a test asserts it.
- **`content/` is pipeline output. Never hand-edit it.** That includes
  `content/items/`, `content/issues/`, `content/entities/`, and
  `content/graph/edges.jsonl`. To change what is in there, change the stage that
  produces it and re-run. `uc review --edit` is the one sanctioned path, and it
  records what it touched in `review.edits`.
- **`pipeline/models.py` is the single source of schema truth.** JSON Schema
  under `pipeline/schemas/` is generated from it by `uc schema` — never written
  by hand.
- **New dependencies go in via `uv add`**, not by editing `pyproject.toml`.
- **Never print, log, or commit secret values.** Read them through
  `pipeline.config.secret()`. The OpenAlex variable is `OPENALEX_KEY` — not
  `OPENALEX_API_KEY`.

## Schema discipline

- Fields that come from OpenAlex keep their OpenAlex names: `referenced_works`,
  `related_works`, `cited_by_count`, `topics`, `primary_location`. Renaming one
  breaks the Phase 1 interface promise (PRD §12).
- `work_key` never changes once assigned. New identifiers accumulate in `ids`.
- Everything in `entities` carries a canonical ID prefix (`openalex:`, `orcid:`,
  `ror:`, `wikidata:`, `method:`, `data:`, `github:`). Free strings are a test
  failure, not a warning. Unmatched candidates belong in
  `runs/{run_id}/unmatched.jsonl`.
- Adding a field is fine. Changing or removing the meaning of an existing one
  requires a migration script.

## Pipeline discipline

- Every stage must run alone: `uc <stage> --date YYYY-MM-DD`. Re-running
  summarize must never require re-collecting.
- Raw API responses are preserved verbatim under `runs/{run_id}/raw/`.
- A stage that cannot run (missing key, missing model) records `SKIPPED` and the
  run continues. One item's failure never stops the day's issue.
- The pipeline is idempotent: running the same date twice leaves `content/`
  byte-identical.
- The LLM never supplies bibliography, authors, links, or publication status.

## Cost discipline

- Every LLM call goes through `pipeline/llm.py`, which caches responses at
  `runs/cache/{prompt_version}/{work_key}.json`. Editing a prompt means bumping
  `llm.prompt_version` in `config/pipeline.yaml`.
- Unit tests never hit a real API. Inject `LLMClient(caller=...)`.
- Backfills do not summarise (PRD §10). Classifier scores only.
- OpenAlex spend is accumulated from `meta.cost_usd` and the stage stops at 80%
  of the daily budget.

## Testing

`uv run pytest`. Tests must pass with no API keys present and no network.
