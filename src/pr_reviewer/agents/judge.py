from __future__ import annotations

from collections import defaultdict

from ..models import AgentResult, Finding, JudgeResult


_SEVERITY_ORDER = {
    "Critical": 4,
    "High": 3,
    "Medium": 2,
    "Low": 1,
}


def _dedupe(findings: list[Finding]) -> list[Finding]:
    by_key: dict[tuple[str, str], Finding] = {}
    for finding in findings:
        key = (finding.file, finding.title.strip().lower())
        existing = by_key.get(key)
        if not existing:
            by_key[key] = finding
            continue

        if _SEVERITY_ORDER[finding.severity] > _SEVERITY_ORDER[existing.severity]:
            by_key[key] = finding
    return list(by_key.values())


def _recommendation(findings: list[Finding]) -> str:
    if any(f.severity == "Critical" for f in findings):
        return "Request changes"
    if sum(1 for f in findings if f.severity == "High") >= 2:
        return "Request changes"
    if any(f.severity == "High" for f in findings):
        return "Approve with follow-ups"
    if any(f.severity == "Medium" for f in findings):
        return "Approve with follow-ups"
    return "Approve"


def _build_summary(findings: list[Finding], recommendation: str) -> str:
    grouped = defaultdict(int)
    for item in findings:
        grouped[item.severity] += 1
    parts = [f"{k}: {grouped.get(k, 0)}" for k in ["Critical", "High", "Medium", "Low"]]
    return f"Recommendation: {recommendation}. Findings by severity -> " + ", ".join(parts)


def run_judge_agent(security: AgentResult, performance: AgentResult, tests: AgentResult) -> JudgeResult:
    merged = security.findings + performance.findings + tests.findings
    deduped = _dedupe(merged)
    deduped.sort(key=lambda f: _SEVERITY_ORDER[f.severity], reverse=True)

    recommendation = _recommendation(deduped)
    blockers = [f"{f.file}: {f.title}" for f in deduped if f.severity in {"Critical", "High"}][:5]
    summary = _build_summary(deduped, recommendation)

    return JudgeResult(
        final_recommendation=recommendation,  # type: ignore[arg-type]
        top_blockers=blockers,
        grouped_findings=deduped,
        summary_for_pr_comment=summary,
    )
