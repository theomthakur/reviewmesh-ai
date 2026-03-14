from __future__ import annotations

import json
import sqlite3
from datetime import datetime, UTC
from pathlib import Path

from ..config import settings
from ..models import ReviewResponse


def _get_connection() -> sqlite3.Connection:
    db_path = Path(settings.db_path)
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path))
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS review_runs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            pr_url TEXT NOT NULL,
            generated_at TEXT NOT NULL,
            recommendation TEXT NOT NULL,
            payload_json TEXT NOT NULL
        )
        """
    )
    conn.commit()
    return conn


def save_run(response: ReviewResponse) -> int:
    conn = _get_connection()
    payload_json = json.dumps(response.model_dump(mode="json"))
    generated_at = datetime.now(UTC).isoformat()

    cursor = conn.execute(
        """
        INSERT INTO review_runs (pr_url, generated_at, recommendation, payload_json)
        VALUES (?, ?, ?, ?)
        """,
        (
            response.pr_url,
            generated_at,
            response.judge.final_recommendation,
            payload_json,
        ),
    )
    conn.commit()
    run_id = int(cursor.lastrowid)
    conn.close()
    return run_id
