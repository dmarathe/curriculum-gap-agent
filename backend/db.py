"""SQLite persistence for generated teaching materials.

Stores each generation so teachers can revisit and refine past topics. Uses the
stdlib sqlite3 with a fresh connection per call (simple and thread-safe); the
async routes call these via asyncio.to_thread.
"""

import json
import sqlite3
import uuid
from datetime import datetime, timezone
from pathlib import Path

_BACKEND_DIR = Path(__file__).resolve().parent
DB_PATH = _BACKEND_DIR / "data" / "curriculum.db"

_ARTIFACT_KEYS = ("lesson_plan", "worksheet", "explainer", "research_notes")


def _connect() -> sqlite3.Connection:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    with _connect() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS generations (
                id TEXT PRIMARY KEY,
                created_at TEXT NOT NULL,
                topic TEXT NOT NULL,
                region TEXT,
                grade TEXT,
                subject TEXT,
                language TEXT,
                artifacts TEXT NOT NULL
            )
            """
        )


def save_generation(
    topic: str,
    region: str | None,
    grade: str | None,
    subject: str | None,
    language: str,
    artifacts: dict,
) -> str:
    gen_id = str(uuid.uuid4())
    created_at = datetime.now(timezone.utc).isoformat()
    payload = {k: artifacts.get(k, "") for k in _ARTIFACT_KEYS}
    with _connect() as conn:
        conn.execute(
            """
            INSERT INTO generations
                (id, created_at, topic, region, grade, subject, language, artifacts)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                gen_id,
                created_at,
                topic,
                region,
                grade,
                subject,
                language,
                json.dumps(payload),
            ),
        )
    return gen_id


def list_generations(limit: int = 50) -> list[dict]:
    with _connect() as conn:
        rows = conn.execute(
            """
            SELECT id, created_at, topic, region, grade, subject, language
            FROM generations
            ORDER BY created_at DESC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()
    return [dict(row) for row in rows]


def get_generation(gen_id: str) -> dict | None:
    with _connect() as conn:
        row = conn.execute(
            "SELECT * FROM generations WHERE id = ?", (gen_id,)
        ).fetchone()
    if row is None:
        return None
    record = dict(row)
    record["artifacts"] = json.loads(record.pop("artifacts"))
    return record
