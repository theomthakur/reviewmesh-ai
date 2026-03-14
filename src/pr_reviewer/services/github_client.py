from __future__ import annotations

from typing import Any

import httpx

from ..config import settings
from ..models import ChangedFile, PullRequestContext


class GitHubClient:
    def __init__(self) -> None:
        headers = {
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
        }
        if settings.github_token:
            headers["Authorization"] = f"Bearer {settings.github_token}"
        self._client = httpx.AsyncClient(
            base_url=settings.github_api_base,
            timeout=30,
            headers=headers,
        )

    async def close(self) -> None:
        await self._client.aclose()

    async def fetch_pr_context(self, owner: str, repo: str, number: int, max_patch_chars: int) -> PullRequestContext:
        pr_resp = await self._client.get(f"/repos/{owner}/{repo}/pulls/{number}")
        pr_resp.raise_for_status()
        pr_data = pr_resp.json()

        files_resp = await self._client.get(f"/repos/{owner}/{repo}/pulls/{number}/files")
        files_resp.raise_for_status()
        files_data = files_resp.json()

        files = [self._to_changed_file(item, max_patch_chars) for item in files_data]

        return PullRequestContext(
            owner=owner,
            repo=repo,
            number=number,
            title=pr_data.get("title", ""),
            body=pr_data.get("body"),
            base_branch=pr_data["base"]["ref"],
            head_branch=pr_data["head"]["ref"],
            author=pr_data["user"]["login"],
            html_url=pr_data["html_url"],
            files=files,
        )

    async def post_comment(self, owner: str, repo: str, number: int, body: str) -> dict[str, Any]:
        resp = await self._client.post(
            f"/repos/{owner}/{repo}/issues/{number}/comments",
            json={"body": body},
        )
        resp.raise_for_status()
        return resp.json()

    @staticmethod
    def _to_changed_file(item: dict[str, Any], max_patch_chars: int) -> ChangedFile:
        patch = item.get("patch") or ""
        if len(patch) > max_patch_chars:
            patch = patch[:max_patch_chars] + "\n...<truncated>"

        return ChangedFile(
            filename=item["filename"],
            status=item.get("status", "modified"),
            additions=item.get("additions", 0),
            deletions=item.get("deletions", 0),
            changes=item.get("changes", 0),
            patch=patch,
            raw_url=item.get("raw_url"),
        )
