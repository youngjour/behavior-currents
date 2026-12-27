"""Does a paper belong in the digest? Two questions, answered from its abstract.

The criteria were registered in issue #9 before any paper was judged. They are
constants here, apart from the prompt around them, so that the operator's page
and the model are asked the same sentences and editing the prompt cannot edit
the criteria.

The model is given the title and the abstract and nothing else: no references,
no citation overlap, no tradition, no venue. It never gives an overall verdict;
that is derived, A and B.

Not wired into the daily run. See `docs/scope-gate.md`.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Optional

from .llm import LLMClient, LLMResponse, parse_json

PROMPT_PATH = Path(__file__).parent / "prompts" / "scope_gate.md"

CRITERIA = {
    "A": "It is about the built environment: buildings, neighborhoods, cities, or the spatial "
         "networks that people move through.",
    "B": "It has a finding on what people actually did in that environment, or on what they think: "
         "not only a method, a framework or a conceptual argument.",
}

# The reason comes before the answer, so that the answer follows from it.
_FIELDS = {"a_reason": {"type": "string"}, "a": {"type": "string", "enum": ["yes", "no"]},
           "b_reason": {"type": "string"}, "b": {"type": "string", "enum": ["yes", "no"]}}
SCHEMA = {"type": "object", "properties": _FIELDS, "required": list(_FIELDS),
          "additionalProperties": False}


def system_prompt() -> str:
    text = PROMPT_PATH.read_text(encoding="utf-8")
    for name, criterion in CRITERIA.items():
        text = text.replace("{{" + name + "}}", criterion)
    return text


def user_prompt(title: str, abstract: str) -> str:
    return json.dumps({"title": title, "abstract": abstract}, ensure_ascii=False, indent=2)


def normalize(payload: Optional[dict[str, Any]]) -> Optional[dict[str, Any]]:
    """Answers as booleans, or None when either is missing or has no reason."""
    if not isinstance(payload, dict):
        return None
    out: dict[str, Any] = {}
    for q in ("a", "b"):
        answer = str(payload.get(q, "")).strip().lower()
        reason = str(payload.get(f"{q}_reason") or "").strip()
        if answer not in ("yes", "no") or not reason:
            return None
        out[q], out[f"{q}_reason"] = answer == "yes", reason
    return out


def ask(title: str, abstract: str, cache_key: str,
        client: LLMClient) -> tuple[Optional[dict[str, Any]], LLMResponse]:
    resp = client.complete(system=system_prompt(), user=user_prompt(title, abstract),
                           cache_key=cache_key, schema=SCHEMA)
    return normalize(parse_json(resp.text)), resp
