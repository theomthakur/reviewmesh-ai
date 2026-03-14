from __future__ import annotations

from typing import Any

from .base import AgentParser
from ..models import AgentResult, Finding, PullRequestContext
from ..services.llm_client import LLMClient


SYSTEM_PROMPT = """You are a senior application security reviewer.
Return strict JSON matching AgentResult schema with fields: agent_name, findings, notes, metadata.
Only include findings with meaningful risk.
Severity values must be one of: Critical, High, Medium, Low.
"""


def _heuristic_security_findings(pr: PullRequestContext) -> list[Finding]:
    findings: list[Finding] = []
    for file in pr.files:
        patch = file.patch.lower()
        if not patch:
            continue

        if "eval(" in patch or "exec(" in patch:
            findings.append(
                Finding(
                    agent_name="security",
                    finding_id=f"sec-{file.filename}-eval",
                    file=file.filename,
                    line_start=1,
                    line_end=1,
                    title="Potential dynamic code execution",
                    description="Patch appears to introduce eval/exec usage, which can enable code injection.",
                    severity="High",
                    confidence=0.75,
                    evidence="Found eval( or exec( in patch hunk",
                    suggested_fix="Avoid dynamic execution and use safe parsing/dispatch patterns.",
                    category="injection",
                )
            )

        if "password" in patch and "=" in patch:
            findings.append(
                Finding(
                    agent_name="security",
                    finding_id=f"sec-{file.filename}-secret",
                    file=file.filename,
                    line_start=1,
                    line_end=1,
                    title="Possible secret in code",
                    description="Detected assignment containing password-like token in patch.",
                    severity="Medium",
                    confidence=0.6,
                    evidence="Keyword password with assignment operator in patch",
                    suggested_fix="Move secrets to environment variables or secret manager.",
                    category="secrets",
                )
            )
    return findings


async def run_security_agent(
    pr: PullRequestContext,
    llm: LLMClient,
    semgrep_results: list[dict[str, Any]],
) -> AgentResult:
    heuristic_findings = _heuristic_security_findings(pr)

    semgrep_lines = []
    for item in semgrep_results[:25]:
        semgrep_lines.append(
            {
                "rule": item.get("check_id"),
                "path": item.get("path"),
                "message": item.get("extra", {}).get("message"),
                "severity": item.get("extra", {}).get("severity"),
            }
        )

    user_prompt = {
        "pr": {
            "title": pr.title,
            "body": pr.body,
            "files": [f.model_dump() for f in pr.files[:50]],
        },
        "semgrep_results": semgrep_lines,
        "heuristic_findings": [f.model_dump() for f in heuristic_findings],
        "instructions": "Produce final security findings. You may keep, refine, or remove heuristic findings.",
    }

    payload, attempts, used_provider = await llm.json_completion_with_trace(SYSTEM_PROMPT, str(user_prompt))
    parsed = AgentParser.parse_agent_result("security", payload)
    parsed.metadata.update(
        {
            "llm_used_provider": used_provider,
            "llm_attempts": attempts,
        }
    )

    if not parsed.findings:
        parsed.findings = heuristic_findings
        parsed.notes = "No security findings from LLM; heuristics applied"

    return parsed
