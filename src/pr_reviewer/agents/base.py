from __future__ import annotations

import json
from typing import Any

from pydantic import ValidationError

from ..models import AgentResult


class AgentParser:
    @staticmethod
    def parse_agent_result(agent_name: str, payload: dict[str, Any] | None) -> AgentResult:
        if not payload:
            return AgentResult(agent_name=agent_name, findings=[], notes="No LLM output; using deterministic logic only")

        try:
            return AgentResult.model_validate(payload)
        except ValidationError:
            # Fallback parser for loosely shaped content.
            findings = payload.get("findings", []) if isinstance(payload, dict) else []
            notes = payload.get("notes", "Invalid schema from LLM") if isinstance(payload, dict) else "Invalid payload"
            cleaned = {
                "agent_name": agent_name,
                "findings": findings,
                "notes": notes,
                "metadata": {"raw": json.dumps(payload)[:5000]},
            }
            return AgentResult.model_validate(cleaned)
