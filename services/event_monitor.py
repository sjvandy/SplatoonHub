"""
Event monitor service.

Scrapes the Splatoon 3 in-game event schedule from splatoon3.ink and
optionally creates Discord scheduled events.
"""
from __future__ import annotations

import logging
from typing import TYPE_CHECKING, Optional
from datetime import datetime, timedelta

import aiohttp
from sqlalchemy import select

import config
from database.session import get_session
from database.models import GuildConfig, PostedItem
from utils.embeds import EmbedBuilder
from utils.time_helpers import parse_iso, utc_now

if TYPE_CHECKING:
    import discord

log = logging.getLogger(__name__)

HEADERS = {
    "User-Agent": "SplatoonHubBot/2.0 (Discord bot; +https://github.com/SplatoonHub)",
    "Accept-Language": "en-US,en;q=0.9",
}
EVENT_SCHEDULE_URL = "https://splatoon3.ink/data/schedules.json"


class GameEvent:
    __slots__ = ("event_id", "name", "description", "start_time", "end_time", "regulation")

    def __init__(
        self,
        event_id: str,
        name: str,
        description: str,
        start_time: datetime,
        end_time: datetime,
        regulation: str = "",
    ) -> None:
        self.event_id = event_id
        self.name = name
        self.description = description
        self.start_time = start_time
        self.end_time = end_time
        self.regulation = regulation


class EventMonitor:
    """Monitors in-game Splatoon events and announces them to Discord."""

    def __init__(self, bot: "discord.Client") -> None:
        self.bot = bot
        self._http: Optional[aiohttp.ClientSession] = None

    async def start(self) -> None:
        self._http = aiohttp.ClientSession(headers=HEADERS)

    async def close(self) -> None:
        if self._http:
            await self._http.close()
            self._http = None

    # ── Data fetch ────────────────────────────────────────────────────────────

    async def fetch_events(self) -> list[GameEvent]:
        """Fetch upcoming league / challenge events from splatoon3.ink."""
        if self._http is None:
            self._http = aiohttp.ClientSession(headers=HEADERS)
        try:
            async with self._http.get(
                EVENT_SCHEDULE_URL, timeout=aiohttp.ClientTimeout(total=15)
            ) as resp:
                resp.raise_for_status()
                data = await resp.json(content_type=None)
        except Exception as exc:
            log.error("Failed to fetch event schedule: %s", exc)
            return []

        events: list[GameEvent] = []
        now = utc_now()
        lookahead = now + timedelta(days=7)

        try:
            event_nodes = (
                data.get("data", {})
                .get("eventSchedules", {})
                .get("nodes", [])
            )
            for node in event_nodes:
                try:
                    league_match = node.get("leagueMatchSetting", {}) or {}
                    event_meta = league_match.get("leagueMatchEvent", {}) or {}
                    name = event_meta.get("name", "Splatoon Event")
                    desc = event_meta.get("desc", "")
                    regulation = event_meta.get("regulation", "")
                    event_id = event_meta.get("id", name)

                    time_slots = node.get("timePeriods", [])
                    for slot in time_slots:
                        start = parse_iso(slot["startTime"])
                        end = parse_iso(slot["endTime"])
                        if end < now or start > lookahead:
                            continue
                        events.append(
                            GameEvent(
                                event_id=f"{event_id}_{int(start.timestamp())}",
                                name=name,
                                description=desc,
                                start_time=start,
                                end_time=end,
                                regulation=regulation,
                            )
                        )
                except Exception as exc:
                    log.debug("Error parsing event node: %s", exc)
        except Exception as exc:
            log.error("Failed to parse event data: %s", exc)

        return events

    # ── Discord event creation ────────────────────────────────────────────────

    async def create_discord_event(
        self,
        guild: "discord.Guild",
        event: GameEvent,
    ) -> bool:
        """Create a Discord scheduled event for *event* in *guild*."""
        try:
            description = event.description
            if event.regulation:
                description += f"\n\n**Regulation:** {event.regulation}"

            await guild.create_scheduled_event(
                name=event.name,
                description=description[:1000],
                start_time=event.start_time,
                end_time=event.end_time,
                entity_type=discord.EntityType.external,
                privacy_level=discord.PrivacyLevel.guild_only,
                location="Splatoon 3",
            )
            return True
        except Exception as exc:
            log.error("Failed to create Discord event '%s': %s", event.name, exc)
            return False

    # ── Main check loop ───────────────────────────────────────────────────────

    async def check_and_post(self) -> None:
        """Fetch events and announce / create Discord events for all guilds."""
        events = await self.fetch_events()
        if not events:
            log.debug("No events fetched")
            return

        async with get_session() as session:
            result = await session.execute(
                select(GuildConfig).where(
                    GuildConfig.events_enabled == True,  # noqa: E712
                )
            )
            guilds: list[GuildConfig] = result.scalars().all()

        for guild_cfg in guilds:
            await self._process_for_guild(guild_cfg, events)

    async def _process_for_guild(
        self, guild_cfg: GuildConfig, events: list[GameEvent]
    ) -> None:
        guild = self.bot.get_guild(guild_cfg.guild_id)
        embed_builder = EmbedBuilder(guild_cfg.active_idol)

        channel = (
            self.bot.get_channel(guild_cfg.event_channel_id)
            if guild_cfg.event_channel_id
            else None
        )

        for event in events:
            async with get_session() as session:
                result = await session.execute(
                    select(PostedItem).where(
                        PostedItem.guild_id == guild_cfg.guild_id,
                        PostedItem.item_id == event.event_id,
                        PostedItem.item_type == "event",
                    )
                )
                if result.scalar_one_or_none():
                    continue

                try:
                    # Post announcement embed
                    if channel:
                        embed = embed_builder.event_announcement(
                            name=event.name,
                            description=(
                                event.description
                                + (f"\n\n**Regulation:** {event.regulation}" if event.regulation else "")
                            ),
                            start_time=event.start_time,
                            end_time=event.end_time,
                        )
                        await channel.send(embed=embed)  # type: ignore[attr-defined]

                    # Optionally create Discord scheduled event
                    if guild and guild_cfg.auto_create_events:
                        await self.create_discord_event(guild, event)

                    session.add(
                        PostedItem(
                            guild_id=guild_cfg.guild_id,
                            item_id=event.event_id,
                            item_type="event",
                        )
                    )
                    log.info(
                        "Processed event '%s' for guild %d",
                        event.name,
                        guild_cfg.guild_id,
                    )
                except Exception as exc:
                    log.error(
                        "Error processing event '%s' for guild %d: %s",
                        event.event_id,
                        guild_cfg.guild_id,
                        exc,
                    )
