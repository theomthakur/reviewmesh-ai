from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field, HttpUrl


Severity = Literal["Critical", "High", "Medium", "Low"]
Recommendation = Literal["Approve", "Approve with follow-ups", "Request changes"]


class ReviewRequest(BaseModel):
    pr_url: HttpUrl
    post_comment: bool | None = None


class ChangedFile(BaseModel):
    filename: str
    status: str
    additions: int
    deletions: int
    changes: int
    patch: str = ""
    raw_url: str | None = None


class PullRequestContext(BaseModel):
    owner: str
    repo: str
    number: int
    title: str
    body: str | None = None
    base_branch: str
    head_branch: str
    author: str
    html_url: str
    files: list[ChangedFile]


class Finding(BaseModel):
    agent_name: str
    finding_id: str
    file: str
    line_start: int = 1
    line_end: int = 1
    title: str
    description: str
    severity: Severity
    confidence: float = Field(ge=0, le=1)
    evidence: str
    suggested_fix: str
    category: str


class AgentResult(BaseModel):
    agent_name: str
    findings: list[Finding] = Field(default_factory=list)
    notes: str = ""
    metadata: dict[str, Any] = Field(default_factory=dict)


class JudgeResult(BaseModel):
    final_recommendation: Recommendation
    top_blockers: list[str] = Field(default_factory=list)
    grouped_findings: list[Finding] = Field(default_factory=list)
    summary_for_pr_comment: str


class ReviewResponse(BaseModel):
    pr_url: str
    generated_at: datetime
    security: AgentResult
    performance: AgentResult
    test_coverage: AgentResult
    judge: JudgeResult
    markdown_report: str
    llm_usage: dict[str, Any] = Field(default_factory=dict)
    run_id: int | None = None
