from __future__ import annotations

from .base import AgentParser
from ..models import AgentResult, Finding, PullRequestContext
from ..services.llm_client import LLMClient


SYSTEM_PROMPT = """You are a senior test coverage reviewer.
Return strict JSON matching AgentResult schema with fields agent_name/findings/notes/metadata.
Focus on missing tests and edge cases for changed code.
Severity values: Critical, High, Medium, Low.
"""


def _heuristic_test_findings(pr: PullRequestContext) -> list[Finding]:
    findings: list[Finding] = []
    test_files_changed = {f.filename for f in pr.files if "test" in f.filename.lower()}

    for file in pr.files:
        lower = file.filename.lower()
        if any(part in lower for part in ["test", "spec", "__tests__"]):
            continue

        if file.changes > 40 and not test_files_changed:
            findings.append(
                Finding(
                    agent_name="test_coverage",
                    finding_id=f"test-{file.filename}-missing",
                    file=file.filename,
                    line_start=1,
                    line_end=1,
                    title="Large logic change without tests",
                    description="Substantial code changes detected but no test file changes found in PR.",
                    severity="High",
                    confidence=0.72,
                    evidence=f"{file.changes} changed lines and no detected test file modifications",
                    suggested_fix="Add or update unit/integration tests for changed execution paths.",
                    category="coverage",
                )
            )
    return findings


async def run_test_coverage_agent(pr: PullRequestContext, llm: LLMClient) -> AgentResult:
    heuristic_findings = _heuristic_test_findings(pr)

    user_prompt = {
        "pr": {
            "title": pr.title,
            "body": pr.body,
            "files": [f.model_dump() for f in pr.files[:50]],
        },
        "heuristic_findings": [f.model_dump() for f in heuristic_findings],
        "instructions": "Find missing tests for happy paths, failure paths, and edge cases.",
    }

    payload, attempts, used_provider = await llm.json_completion_with_trace(SYSTEM_PROMPT, str(user_prompt))
    parsed = AgentParser.parse_agent_result("test_coverage", payload)
    parsed.metadata.update(
        {
            "llm_used_provider": used_provider,
            "llm_attempts": attempts,
        }
    )

    if not parsed.findings:
        parsed.findings = heuristic_findings
        parsed.notes = "No test coverage findings from LLM; heuristics applied"

    return parsed
