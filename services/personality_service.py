"""
Personality service.

Automatically switches the active idol based on game context:
  - During a Splatfest → host idols (Deep Cut: Shiver / Frye / Big Man)
  - After Splatfest    → rotate through all idols
  - Default            → use guild-configured idol
"""
from __future__ import annotations

import logging
import random
from typing import Optional

from sqlalchemy import select

import config
from database.session import get_session
from database.models import GuildConfig
from services.rotation_service import RotationService

log = logging.getLogger(__name__)

DEEP_CUT = ["shiver", "frye", "bigman"]
SQUID_SISTERS = ["callie", "marie"]
OFF_THE_HOOK = ["pearl", "marina"]
ALL_IDOLS = config.VALID_IDOLS


class PersonalityService:
    """Manages automatic idol selection per guild."""

    def __init__(self, rotation_service: RotationService) -> None:
        self._rotation_service = rotation_service

    async def update_all_guilds(self) -> None:
        """Update idol for every guild with personality_auto=True."""
        async with get_session() as session:
            result = await session.execute(
                select(GuildConfig).where(GuildConfig.personality_auto == True)  # noqa: E712
            )
            guilds: list[GuildConfig] = result.scalars().all()

        for guild_cfg in guilds:
            new_idol = await self._pick_idol(guild_cfg)
            if new_idol and new_idol != guild_cfg.active_idol:
                async with get_session() as session:
                    result = await session.execute(
                        select(GuildConfig).where(GuildConfig.guild_id == guild_cfg.guild_id)
                    )
                    cfg = result.scalar_one_or_none()
                    if cfg:
                        cfg.active_idol = new_idol
                log.info(
                    "Auto-switched idol for guild %d: %s → %s",
                    guild_cfg.guild_id,
                    guild_cfg.active_idol,
                    new_idol,
                )

    async def _pick_idol(self, guild_cfg: GuildConfig) -> Optional[str]:
        """Decide which idol to use based on current game context."""
        try:
            fest = await self._rotation_service.get_active_splatfest()
            if fest:
                # During Splatfest → Deep Cut hosts
                return random.choice(DEEP_CUT)
        except Exception as exc:
            log.debug("Could not fetch festival data for personality: %s", exc)

        # Outside Splatfest → rotate randomly across all idols
        return random.choice(ALL_IDOLS)

    @staticmethod
    async def set_idol(guild_id: int, idol: str) -> bool:
        """
        Manually set the idol for a guild and disable auto-switching.
        Returns True on success.
        """
        if idol.lower() not in config.VALID_IDOLS:
            return False
        async with get_session() as session:
            result = await session.execute(
                select(GuildConfig).where(GuildConfig.guild_id == guild_id)
            )
            cfg = result.scalar_one_or_none()
            if not cfg:
                return False
            cfg.active_idol = idol.lower()
            cfg.personality_auto = False
        return True

    @staticmethod
    async def enable_auto(guild_id: int) -> bool:
        """Re-enable automatic idol selection for a guild."""
        async with get_session() as session:
            result = await session.execute(
                select(GuildConfig).where(GuildConfig.guild_id == guild_id)
            )
            cfg = result.scalar_one_or_none()
            if not cfg:
                return False
            cfg.personality_auto = True
        return True
