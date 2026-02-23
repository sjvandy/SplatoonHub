"""
SplatoonHub Bot — entry point.

Starts the Discord bot, registers cogs, initialises the database,
and schedules background tasks.
"""
from __future__ import annotations

import asyncio
import logging
import sys
from pathlib import Path

import colorlog
import discord
from discord.ext import commands, tasks
from apscheduler.schedulers.asyncio import AsyncIOScheduler

import config
from database.session import init_db
from services.rotation_service import RotationService
from services.news_monitor import NewsMonitor
from services.event_monitor import EventMonitor
from services.personality_service import PersonalityService

# ── Logging setup ─────────────────────────────────────────────────────────────

def setup_logging() -> None:
    config.LOG_DIR.mkdir(parents=True, exist_ok=True)
    fmt = "%(log_color)s%(levelname)-8s%(reset)s %(cyan)s%(name)s%(reset)s | %(message)s"
    handler = colorlog.StreamHandler()
    handler.setFormatter(colorlog.ColoredFormatter(fmt))

    file_handler = logging.FileHandler(
        config.LOG_DIR / "splatoonhub.log", encoding="utf-8"
    )
    file_handler.setFormatter(
        logging.Formatter("%(asctime)s %(levelname)-8s %(name)s | %(message)s")
    )

    root = logging.getLogger()
    root.setLevel(getattr(logging, config.LOG_LEVEL.upper(), logging.INFO))
    root.addHandler(handler)
    root.addHandler(file_handler)

    # Quiet noisy libraries
    logging.getLogger("discord").setLevel(logging.WARNING)
    logging.getLogger("aiohttp").setLevel(logging.WARNING)
    logging.getLogger("apscheduler").setLevel(logging.WARNING)


log = logging.getLogger(__name__)

# ── Intents ───────────────────────────────────────────────────────────────────

intents = discord.Intents.default()
intents.guilds = True
intents.guild_scheduled_events = True
intents.members = True   # needed for Splatfest role counting


# ── Bot class ─────────────────────────────────────────────────────────────────

class SplatoonHubBot(commands.Bot):
    """Main bot class."""

    def __init__(self) -> None:
        super().__init__(
            command_prefix=commands.when_mentioned,
            intents=intents,
            help_command=None,
        )
        # Services (initialised in setup_hook)
        self.rotation_service: RotationService = RotationService()
        self.news_monitor: NewsMonitor = NewsMonitor(self)
        self.event_monitor: EventMonitor = EventMonitor(self)
        self.personality_service: PersonalityService = PersonalityService(self.rotation_service)
        self.scheduler: AsyncIOScheduler = AsyncIOScheduler()

    # ── Lifecycle ─────────────────────────────────────────────────────────────

    async def setup_hook(self) -> None:
        log.info("Running setup_hook…")

        # Ensure data directories exist
        config.DATABASE_PATH.parent.mkdir(parents=True, exist_ok=True)
        config.CACHE_DIR.mkdir(parents=True, exist_ok=True)

        # Database
        await init_db()
        log.info("Database initialised at %s", config.DATABASE_PATH)

        # Start HTTP services
        await self.rotation_service.start()
        await self.news_monitor.start()
        await self.event_monitor.start()
        log.info("Services started")

        # Load cogs
        cogs = ["cogs.info", "cogs.admin", "cogs.rotations", "cogs.teams"]
        for cog in cogs:
            await self.load_extension(cog)
            log.info("Loaded cog: %s", cog)

        # Sync slash commands to the configured guild (fast) and globally
        if config.DISCORD_GUILD_ID:
            guild = discord.Object(id=config.DISCORD_GUILD_ID)
            self.tree.copy_global_to(guild=guild)
            await self.tree.sync(guild=guild)
            log.info("Slash commands synced to guild %d", config.DISCORD_GUILD_ID)

        # Scheduler
        self._setup_scheduler()
        self.scheduler.start()
        log.info("Scheduler started")

    def _setup_scheduler(self) -> None:
        """Register all periodic jobs."""
        self.scheduler.add_job(
            self._job_check_news,
            "interval",
            seconds=config.NEWS_CHECK_INTERVAL,
            id="news_check",
            max_instances=1,
            misfire_grace_time=60,
        )
        self.scheduler.add_job(
            self._job_check_events,
            "interval",
            seconds=config.EVENT_CHECK_INTERVAL,
            id="event_check",
            max_instances=1,
            misfire_grace_time=120,
        )
        self.scheduler.add_job(
            self._job_update_personality,
            "interval",
            seconds=config.PERSONALITY_CHECK_INTERVAL,
            id="personality_update",
            max_instances=1,
            misfire_grace_time=300,
        )
        # Rotation announcements: run every 2 hours to catch rotation changes
        self.scheduler.add_job(
            self._job_post_rotations,
            "interval",
            seconds=7200,
            id="rotation_post",
            max_instances=1,
            misfire_grace_time=120,
        )

    # ── Scheduled jobs ────────────────────────────────────────────────────────

    async def _job_check_news(self) -> None:
        try:
            await self.news_monitor.check_and_post()
        except Exception as exc:
            log.error("News check job failed: %s", exc, exc_info=True)

    async def _job_check_events(self) -> None:
        try:
            await self.event_monitor.check_and_post()
        except Exception as exc:
            log.error("Event check job failed: %s", exc, exc_info=True)

    async def _job_update_personality(self) -> None:
        try:
            await self.personality_service.update_all_guilds()
        except Exception as exc:
            log.error("Personality update job failed: %s", exc, exc_info=True)

    async def _job_post_rotations(self) -> None:
        """Post rotation updates to guilds that have rotation channels configured."""
        try:
            from sqlalchemy import select
            from database.session import get_session
            from database.models import GuildConfig
            from utils.embeds import EmbedBuilder

            rotations = await self.rotation_service.get_current_rotations()
            if not rotations:
                return

            async with get_session() as session:
                result = await session.execute(
                    select(GuildConfig).where(
                        GuildConfig.rotations_enabled == True,  # noqa: E712
                        GuildConfig.rotation_channel_id != 0,
                    )
                )
                guilds = result.scalars().all()

            for guild_cfg in guilds:
                channel = self.get_channel(guild_cfg.rotation_channel_id)
                if not channel:
                    continue
                builder = EmbedBuilder(guild_cfg.active_idol)
                embed = builder.rotations_summary(rotations)
                try:
                    await channel.send(embed=embed)  # type: ignore[attr-defined]
                except Exception as exc:
                    log.error("Failed to post rotations to guild %d: %s", guild_cfg.guild_id, exc)
        except Exception as exc:
            log.error("Rotation post job failed: %s", exc, exc_info=True)

    # ── Events ────────────────────────────────────────────────────────────────

    async def on_ready(self) -> None:
        log.info("Logged in as %s (ID: %d)", self.user, self.user.id)
        log.info("Connected to %d guild(s)", len(self.guilds))
        await self.change_presence(
            activity=discord.Activity(
                type=discord.ActivityType.watching,
                name="Splatoon 3 | /help",
            )
        )

    async def on_guild_join(self, guild: discord.Guild) -> None:
        """Create a default config row when the bot joins a new server."""
        from sqlalchemy import select
        from database.session import get_session
        from database.models import GuildConfig

        async with get_session() as session:
            result = await session.execute(
                select(GuildConfig).where(GuildConfig.guild_id == guild.id)
            )
            if not result.scalar_one_or_none():
                session.add(GuildConfig(guild_id=guild.id))
        log.info("Joined guild '%s' (ID: %d) — config initialised", guild.name, guild.id)

    async def on_guild_remove(self, guild: discord.Guild) -> None:
        log.info("Removed from guild '%s' (ID: %d)", guild.name, guild.id)

    async def close(self) -> None:
        log.info("Shutting down…")
        self.scheduler.shutdown(wait=False)
        await self.rotation_service.close()
        await self.news_monitor.close()
        await self.event_monitor.close()
        await super().close()


# ── Entry point ───────────────────────────────────────────────────────────────

async def main() -> None:
    setup_logging()

    errors = config.validate()
    if errors:
        for err in errors:
            log.critical("Config error: %s", err)
        sys.exit(1)

    bot = SplatoonHubBot()
    async with bot:
        await bot.start(config.DISCORD_TOKEN)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        log.info("Bot stopped by user")
