"""Question C: is this a study protocol, the validation of an instrument, or a laboratory experiment?

Issue #25. Apart from the scope gate and beside it: A and B are not touched, and C
has a version of its own. The model is given the title and the abstract and
nothing else. **Its agreement with a person has not been measured.**

Not wired into the daily run. See `docs/record-hygiene.md`.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Optional

from .llm import LLMClient, LLMResponse, parse_json
from .scope_gate import user_prompt

PROMPT_PATH = Path(__file__).parent / "prompts" / "paper_kind.md"

TEXT = {
    "C": "Is this paper a study protocol, the validation of an instrument or a scale, or an "
         "experiment in a laboratory setting?",
    "protocol": "it announces a study that is still to be done or completed, such as a study "
                "protocol, a trial registration or a review protocol, and has no results yet.",
    "instrument": "its main result is that a questionnaire, a scale, an observation tool or another "
                  "instrument for measuring people or places works: development of a scale, "
                  "psychometric validation, reliability, translation or adaptation. A model that "
                  "predicts something, or an index computed from data, is not an instrument here.",
    "laboratory": "people were brought into a laboratory, a climate chamber, a simulator, a mock-up "
                  "or a virtual environment set up by the researchers, and its main result is what "
                  "they did, felt or performed there.",
    "field": "In a street, a park, a neighborhood, a home, a school, an office or another place "
             "people really use, it is a field study and the answer is `none`, even when the "
             "researchers changed something there, assigned people at random or had them wear "
             "sensors. A survey that people answer on their own, with or without pictures, is "
             "`none` too.",
}
KINDS = ("protocol", "instrument", "laboratory", "none")

# The reason comes before the answer, so that the answer follows from it.
_FIELDS = {"reason": {"type": "string"}, "kind": {"type": "string", "enum": list(KINDS)}}
SCHEMA = {"type": "object", "properties": _FIELDS, "required": list(_FIELDS), "additionalProperties": False}


def system_prompt() -> str:
    text = PROMPT_PATH.read_text(encoding="utf-8")
    for name, value in TEXT.items():
        text = text.replace("{{" + name + "}}", value)
    return text


def normalize(payload: Optional[dict[str, Any]]) -> Optional[dict[str, str]]:
    """The kind and the reason, or None when either is missing."""
    if not isinstance(payload, dict):
        return None
    kind, reason = str(payload.get("kind", "")).strip().lower(), str(payload.get("reason") or "").strip()
    return {"kind": kind, "reason": reason} if kind in KINDS and reason else None


def ask(title: str, abstract: str, cache_key: str,
        client: LLMClient) -> tuple[Optional[dict[str, str]], LLMResponse]:
    resp = client.complete(system=system_prompt(), user=user_prompt(title, abstract),
                           cache_key=cache_key, schema=SCHEMA)
    return normalize(parse_json(resp.text)), resp
