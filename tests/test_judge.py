from src.pr_reviewer.agents.judge import run_judge_agent
from src.pr_reviewer.models import AgentResult, Finding


def _finding(agent: str, severity: str, title: str = "Issue") -> Finding:
    return Finding(
        agent_name=agent,
        finding_id=f"{agent}-{severity}",
        file="a.py",
        title=title,
        description="desc",
        severity=severity,  # type: ignore[arg-type]
        confidence=0.9,
        evidence="ev",
        suggested_fix="fix",
        category="cat",
    )


def test_request_changes_with_critical() -> None:
    security = AgentResult(agent_name="security", findings=[_finding("security", "Critical")])
    perf = AgentResult(agent_name="performance", findings=[])
    tests = AgentResult(agent_name="test_coverage", findings=[])

    result = run_judge_agent(security, perf, tests)
    assert result.final_recommendation == "Request changes"


def test_approve_with_followups_for_medium() -> None:
    security = AgentResult(agent_name="security", findings=[])
    perf = AgentResult(agent_name="performance", findings=[])
    tests = AgentResult(agent_name="test_coverage", findings=[_finding("test_coverage", "Medium")])

    result = run_judge_agent(security, perf, tests)
    assert result.final_recommendation == "Approve with follow-ups"
