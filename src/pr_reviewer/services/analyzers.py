from __future__ import annotations

import json
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Any

from ..models import PullRequestContext


def run_semgrep(pr: PullRequestContext) -> list[dict[str, Any]]:
    if shutil.which("semgrep") is None:
        return []

    with tempfile.TemporaryDirectory(prefix="pr-reviewer-") as tmp_dir:
        root = Path(tmp_dir)
        for file in pr.files:
            if not file.patch:
                continue
            # We only have patch hunks, so write patch text for signal extraction.
            destination = root / file.filename
            destination.parent.mkdir(parents=True, exist_ok=True)
            destination.write_text(file.patch, encoding="utf-8")

        command = [
            "semgrep",
            "scan",
            "--config",
            "auto",
            "--json",
            str(root),
        ]
        try:
            completed = subprocess.run(command, check=False, capture_output=True, text=True, timeout=45)
        except Exception:  # noqa: BLE001
            return []

        if not completed.stdout:
            return []

        try:
            parsed = json.loads(completed.stdout)
        except json.JSONDecodeError:
            return []

        return parsed.get("results", [])
