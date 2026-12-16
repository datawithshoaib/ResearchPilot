"""Persists finished reports to each user's history in Neon Postgres."""

from __future__ import annotations

import logging
from datetime import datetime
from typing import Protocol

from psycopg.types.json import Jsonb
from psycopg_pool import AsyncConnectionPool
from pydantic import BaseModel

from app.graph.models import Analyst
from app.schemas.research import Source

logger = logging.getLogger(__name__)


class ReportRecord(BaseModel):
    user_id: str
    thread_id: str
    topic: str
    analysts: list[Analyst]
    sources: list[Source]
    final_report: str
    created_at: datetime
    completed_at: datetime


class ReportStore(Protocol):
    async def save(self, record: ReportRecord) -> None: ...

    async def list_for_user(self, user_id: str, limit: int = 50) -> list[ReportRecord]: ...

    async def get_for_user(self, user_id: str, thread_id: str) -> ReportRecord | None: ...

    async def delete_for_user(self, user_id: str, thread_id: str) -> bool: ...

    async def aclose(self) -> None: ...


class NullReportStore:
    """Used when DATABASE_URL is not configured; reports are simply not archived."""

    async def save(self, record: ReportRecord) -> None:
        logger.warning("No report store configured; report %s was not saved", record.thread_id)

    async def list_for_user(self, user_id: str, limit: int = 50) -> list[ReportRecord]:
        return []

    async def get_for_user(self, user_id: str, thread_id: str) -> ReportRecord | None:
        return None

    async def delete_for_user(self, user_id: str, thread_id: str) -> bool:
        return False

    async def aclose(self) -> None:
        return None


class InMemoryReportStore:
    """Test double that keeps records in a list."""

    def __init__(self) -> None:
        self.records: list[ReportRecord] = []

    async def save(self, record: ReportRecord) -> None:
        self.records = [r for r in self.records if r.thread_id != record.thread_id] + [record]

    async def list_for_user(self, user_id: str, limit: int = 50) -> list[ReportRecord]:
        mine = [r for r in self.records if r.user_id == user_id]
        return sorted(mine, key=lambda r: r.completed_at, reverse=True)[:limit]

    async def get_for_user(self, user_id: str, thread_id: str) -> ReportRecord | None:
        return next((r for r in self.records if r.user_id == user_id and r.thread_id == thread_id), None)

    async def delete_for_user(self, user_id: str, thread_id: str) -> bool:
        before = len(self.records)
        self.records = [r for r in self.records if not (r.user_id == user_id and r.thread_id == thread_id)]
        return len(self.records) < before

    async def aclose(self) -> None:
        return None


COLUMNS = "user_id, thread_id, topic, analysts, sources, final_report, created_at, completed_at"


class PostgresReportStore:
    """Reads and writes the `reports` table in Neon Postgres (see db/migrations/).

    Every query is filtered by `user_id`, which comes from the verified access token,
    never from client input.
    """

    def __init__(self, database_url: str) -> None:
        # prepare_threshold=None: Neon's pooled (PgBouncer) endpoint can't keep prepared statements.
        self._pool = AsyncConnectionPool(
            database_url,
            min_size=0,
            max_size=5,
            kwargs={"autocommit": True, "prepare_threshold": None},
            check=AsyncConnectionPool.check_connection,
            open=False,
        )
        self._opened = False

    async def _connection(self):
        if not self._opened:
            await self._pool.open()
            self._opened = True
        return self._pool.connection()

    @staticmethod
    def _record(row: tuple) -> ReportRecord:
        return ReportRecord(**dict(zip(COLUMNS.split(", "), row, strict=True)))

    async def save(self, record: ReportRecord) -> None:
        data = record.model_dump(mode="json")
        async with await self._connection() as conn:
            await conn.execute(
                f"""
                insert into reports ({COLUMNS})
                values (%s, %s, %s, %s, %s, %s, %s, %s)
                on conflict (thread_id) do update set
                    topic = excluded.topic,
                    analysts = excluded.analysts,
                    sources = excluded.sources,
                    final_report = excluded.final_report,
                    completed_at = excluded.completed_at
                where reports.user_id = excluded.user_id
                """,
                (
                    record.user_id,
                    record.thread_id,
                    record.topic,
                    Jsonb(data["analysts"]),
                    Jsonb(data["sources"]),
                    record.final_report,
                    record.created_at,
                    record.completed_at,
                ),
            )

    async def list_for_user(self, user_id: str, limit: int = 50) -> list[ReportRecord]:
        async with await self._connection() as conn:
            cursor = await conn.execute(
                f"select {COLUMNS} from reports where user_id = %s order by completed_at desc limit %s",
                (user_id, limit),
            )
            return [self._record(row) for row in await cursor.fetchall()]

    async def get_for_user(self, user_id: str, thread_id: str) -> ReportRecord | None:
        async with await self._connection() as conn:
            cursor = await conn.execute(
                f"select {COLUMNS} from reports where user_id = %s and thread_id = %s",
                (user_id, thread_id),
            )
            row = await cursor.fetchone()
            return self._record(row) if row else None

    async def delete_for_user(self, user_id: str, thread_id: str) -> bool:
        async with await self._connection() as conn:
            cursor = await conn.execute(
                "delete from reports where user_id = %s and thread_id = %s", (user_id, thread_id)
            )
            return cursor.rowcount > 0

    async def aclose(self) -> None:
        if self._opened:
            await self._pool.close()
