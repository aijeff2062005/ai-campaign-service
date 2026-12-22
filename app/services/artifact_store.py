import json
import secrets
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from app.core.config import settings


class ArtifactNotFoundError(LookupError):
    pass


class ArtifactStore:
    """Small persistent store for generated content and template drafts."""

    def __init__(self, database_path: str | None = None) -> None:
        self.database_path = database_path or settings.artifact_db_path

    @contextmanager
    def _connection(self):
        path = Path(self.database_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        connection = sqlite3.connect(path, timeout=10)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        connection.executescript(
            """
            CREATE TABLE IF NOT EXISTS content_generations (
                content_id TEXT PRIMARY KEY,
                format TEXT NOT NULL,
                content_json TEXT NOT NULL,
                created_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS design_drafts (
                design_id TEXT PRIMARY KEY,
                content_id TEXT NOT NULL REFERENCES content_generations(content_id),
                format TEXT NOT NULL,
                plan_json TEXT NOT NULL,
                html TEXT NOT NULL,
                preview_token TEXT NOT NULL,
                provider TEXT NOT NULL,
                created_at TEXT NOT NULL
            );
            CREATE INDEX IF NOT EXISTS idx_design_drafts_content_id
                ON design_drafts(content_id);
            """
        )
        try:
            yield connection
            connection.commit()
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()

    @staticmethod
    def _now() -> str:
        return datetime.now(timezone.utc).isoformat()

    def save_content(
        self, content_id: str, format: str, content: dict[str, Any]
    ) -> None:
        with self._connection() as connection:
            connection.execute(
                "INSERT INTO content_generations VALUES (?, ?, ?, ?)",
                (
                    content_id,
                    format,
                    json.dumps(content, ensure_ascii=False),
                    self._now(),
                ),
            )

    def get_content(self, content_id: str) -> tuple[str, dict[str, Any]]:
        with self._connection() as connection:
            row = connection.execute(
                "SELECT format, content_json FROM content_generations WHERE content_id = ?",
                (content_id,),
            ).fetchone()
        if row is None:
            raise ArtifactNotFoundError("Content generation ID was not found")
        return row["format"], json.loads(row["content_json"])

    def save_design(
        self,
        *,
        design_id: str,
        content_id: str,
        format: str,
        plan: dict[str, Any],
        html: str,
        provider: str,
        preview_token: str | None = None,
    ) -> str:
        preview_token = preview_token or secrets.token_urlsafe(24)
        with self._connection() as connection:
            connection.execute(
                "INSERT INTO design_drafts VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    design_id,
                    content_id,
                    format,
                    json.dumps(plan, ensure_ascii=False),
                    html,
                    preview_token,
                    provider,
                    self._now(),
                ),
            )
        return preview_token

    def get_design(self, design_id: str, preview_token: str) -> dict[str, Any]:
        with self._connection() as connection:
            row = connection.execute(
                """SELECT format, html, preview_token
                   FROM design_drafts WHERE design_id = ?""",
                (design_id,),
            ).fetchone()
        if row is None or not secrets.compare_digest(
            row["preview_token"], preview_token
        ):
            raise ArtifactNotFoundError("Design preview was not found")
        return {"format": row["format"], "html": row["html"]}

    def get_design_for_pdf(self, design_id: str) -> dict[str, Any]:
        with self._connection() as connection:
            row = connection.execute(
                "SELECT format, html FROM design_drafts WHERE design_id = ?",
                (design_id,),
            ).fetchone()
        if row is None:
            raise ArtifactNotFoundError("Design draft was not found")
        return {"format": row["format"], "html": row["html"]}

