from __future__ import annotations

import asyncio
from datetime import UTC, datetime

from ..agents.judge import run_judge_agent
from ..agents.performance import run_performance_agent
from ..agents.security import run_security_agent
from ..agents.test_coverage import run_test_coverage_agent
from ..config import settings
from ..models import ReviewRequest, ReviewResponse
from ..utils.parsing import parse_pr_url
from .analyzers import run_semgrep
from .db import save_run
from .github_client import GitHubClient
from .llm_client import LLMClient
from .reporting import build_markdown_report


async def run_review(request: ReviewRequest) -> ReviewResponse:
    owner, repo, number = parse_pr_url(str(request.pr_url))

    gh = GitHubClient()
    llm = LLMClient()
    try:
        pr = await gh.fetch_pr_context(owner, repo, number, settings.max_patch_chars)
        semgrep_results = run_semgrep(pr)

        security_task = run_security_agent(pr, llm, semgrep_results)
        performance_task = run_performance_agent(pr, llm)
        tests_task = run_test_coverage_agent(pr, llm)

        security, performance, test_coverage = await asyncio.gather(
            security_task,
            performance_task,
            tests_task,
        )

        judge = run_judge_agent(security, performance, test_coverage)
        markdown_report = build_markdown_report(pr, judge)
        llm_usage = {
            "security": security.metadata,
            "performance": performance.metadata,
            "test_coverage": test_coverage.metadata,
        }

        response = ReviewResponse(
            pr_url=pr.html_url,
            generated_at=datetime.now(UTC),
            security=security,
            performance=performance,
            test_coverage=test_coverage,
            judge=judge,
            markdown_report=markdown_report,
            llm_usage=llm_usage,
        )

        response.run_id = save_run(response)

        should_comment = request.post_comment
        if should_comment is None:
            should_comment = settings.post_comment_by_default

        if should_comment:
            await gh.post_comment(owner, repo, number, markdown_report)

        return response
    finally:
        await gh.close()
        await llm.close()
