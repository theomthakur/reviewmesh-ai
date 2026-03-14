from __future__ import annotations

from ..models import JudgeResult, PullRequestContext


def build_markdown_report(pr: PullRequestContext, judge: JudgeResult) -> str:
    lines = [
        f"## Multi-Agent PR Review: #{pr.number} {pr.title}",
        "",
        f"- Repository: `{pr.owner}/{pr.repo}`",
        f"- Author: `{pr.author}`",
        f"- Recommendation: **{judge.final_recommendation}**",
        "",
        "### Summary",
        judge.summary_for_pr_comment,
        "",
        "### Top Blockers",
    ]

    if judge.top_blockers:
        for blocker in judge.top_blockers:
            lines.append(f"- {blocker}")
    else:
        lines.append("- None")

    lines.extend(["", "### Findings"])
    if not judge.grouped_findings:
        lines.append("- No findings.")
    else:
        for finding in judge.grouped_findings:
            lines.extend(
                [
                    f"- [{finding.severity}] `{finding.file}`: {finding.title}",
                    f"  - Description: {finding.description}",
                    f"  - Evidence: {finding.evidence}",
                    f"  - Suggested fix: {finding.suggested_fix}",
                ]
            )

    return "\n".join(lines)
