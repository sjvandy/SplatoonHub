"""
Simple migration helpers.
For a production bot, consider using Alembic instead.
"""
from __future__ import annotations

import logging
from sqlalchemy.ext.asyncio import AsyncConnection
from sqlalchemy import text

log = logging.getLogger(__name__)


async def run_migrations(conn: AsyncConnection) -> None:
    """Apply incremental schema changes that may be missing from older installs."""

    migrations = [
        # v2.1: add personality_auto column
        (
            "ALTER TABLE guild_config ADD COLUMN personality_auto BOOLEAN NOT NULL DEFAULT 1",
            "guild_config.personality_auto",
        ),
        # v2.2: add auto_create_events column
        (
            "ALTER TABLE guild_config ADD COLUMN auto_create_events BOOLEAN NOT NULL DEFAULT 0",
            "guild_config.auto_create_events",
        ),
    ]

    for sql, label in migrations:
        try:
            await conn.execute(text(sql))
            log.info("Migration applied: %s", label)
        except Exception:
            # Column likely already exists – safe to ignore
            pass
