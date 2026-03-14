from __future__ import annotations

from .base import AgentParser
from ..models import AgentResult, Finding, PullRequestContext
from ..services.llm_client import LLMClient


SYSTEM_PROMPT = """You are a senior performance reviewer.
Return strict JSON matching AgentResult schema with agent_name/findings/notes/metadata.
Identify likely regressions from changed code.
Severity values: Critical, High, Medium, Low.
"""


def _heuristic_performance_findings(pr: PullRequestContext) -> list[Finding]:
    findings: list[Finding] = []
    for file in pr.files:
        patch = file.patch.lower()
        if not patch:
            continue

        if "for " in patch and ".query(" in patch:
            findings.append(
                Finding(
                    agent_name="performance",
                    finding_id=f"perf-{file.filename}-loop-query",
                    file=file.filename,
                    line_start=1,
                    line_end=1,
                    title="Potential N+1 query pattern",
                    description="Found query calls inside loop-like patch hunk; may cause linear DB round trips.",
                    severity="High",
                    confidence=0.7,
                    evidence="Loop keyword with query call in same patch",
                    suggested_fix="Batch fetch records or pre-join data before loop.",
                    category="database",
                )
            )

        if "json.dumps(" in patch and "for " in patch:
            findings.append(
                Finding(
                    agent_name="performance",
                    finding_id=f"perf-{file.filename}-serialization",
                    file=file.filename,
                    line_start=1,
                    line_end=1,
                    title="Heavy serialization in loop",
                    description="Patch may serialize repeatedly in loop and increase CPU cost.",
                    severity="Medium",
                    confidence=0.55,
                    evidence="json.dumps and loop indicators both present",
                    suggested_fix="Move serialization outside loop or precompute payload once.",
                    category="cpu",
                )
            )
    return findings


async def run_performance_agent(pr: PullRequestContext, llm: LLMClient) -> AgentResult:
    heuristic_findings = _heuristic_performance_findings(pr)

    user_prompt = {
        "pr": {
            "title": pr.title,
            "body": pr.body,
            "files": [f.model_dump() for f in pr.files[:50]],
        },
        "heuristic_findings": [f.model_dump() for f in heuristic_findings],
        "instructions": "Return likely performance regressions in changed code only.",
    }

    payload, attempts, used_provider = await llm.json_completion_with_trace(SYSTEM_PROMPT, str(user_prompt))
    parsed = AgentParser.parse_agent_result("performance", payload)
    parsed.metadata.update(
        {
            "llm_used_provider": used_provider,
            "llm_attempts": attempts,
        }
    )

    if not parsed.findings:
        parsed.findings = heuristic_findings
        parsed.notes = "No performance findings from LLM; heuristics applied"

    return parsed
