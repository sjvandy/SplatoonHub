"""
Rotations cog — map rotation and Salmon Run slash commands.
"""
from __future__ import annotations

import logging

import discord
from discord import app_commands
from discord.ext import commands
from sqlalchemy import select

from database.session import get_session
from database.models import GuildConfig
from utils.embeds import EmbedBuilder
import config

log = logging.getLogger(__name__)


async def _get_idol(guild_id: int | None) -> str:
    if guild_id is None:
        return config.DEFAULT_IDOL
    async with get_session() as session:
        result = await session.execute(
            select(GuildConfig.active_idol).where(GuildConfig.guild_id == guild_id)
        )
        idol = result.scalar_one_or_none()
    return idol or config.DEFAULT_IDOL


class RotationsCog(commands.Cog, name="Rotations"):
    """Commands for viewing current and upcoming map rotations."""

    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    @property
    def _rotation_service(self):
        return self.bot.rotation_service  # type: ignore[attr-defined]

    # ── /rotations ────────────────────────────────────────────────────────────

    @app_commands.command(
        name="rotations",
        description="Show the current map rotations for all modes",
    )
    async def rotations(self, interaction: discord.Interaction) -> None:
        await interaction.response.defer()

        idol = await _get_idol(interaction.guild_id)
        builder = EmbedBuilder(idol)

        rotations = await self._rotation_service.get_current_rotations()

        if not rotations:
            embed = builder.error(
                "Couldn't fetch rotation data right now. Try again in a moment.",
                title="Rotation Unavailable",
            )
            await interaction.followup.send(embed=embed)
            return

        embed = builder.rotations_summary(rotations)
        await interaction.followup.send(embed=embed)

    # ── /salmon-run ───────────────────────────────────────────────────────────

    @app_commands.command(
        name="salmon-run",
        description="Show the current Grizzco Salmon Run shift details",
    )
    async def salmon_run(self, interaction: discord.Interaction) -> None:
        await interaction.response.defer()

        idol = await _get_idol(interaction.guild_id)
        builder = EmbedBuilder(idol)

        shift = await self._rotation_service.get_current_salmon_run()

        if not shift:
            embed = builder.error(
                "No active Salmon Run shift found. Check back when the next shift starts!",
                title="No Active Shift",
            )
            await interaction.followup.send(embed=embed)
            return

        embed = builder.salmon_run(
            stage=shift["stage"],
            weapons=shift["weapons"],
            start_time=shift.get("start_time"),
            end_time=shift.get("end_time"),
            boss=shift.get("boss", ""),
        )
        await interaction.followup.send(embed=embed)

    # ── /splatfest ────────────────────────────────────────────────────────────

    @app_commands.command(
        name="splatfest",
        description="Show current Splatfest information",
    )
    async def splatfest(self, interaction: discord.Interaction) -> None:
        await interaction.response.defer()

        idol = await _get_idol(interaction.guild_id)
        builder = EmbedBuilder(idol)

        fest = await self._rotation_service.get_active_splatfest()

        if not fest:
            embed = builder.info(
                title="🎉 No Active Splatfest",
                description="There is no Splatfest running right now. Keep an eye on the news channel for announcements!",
            )
            await interaction.followup.send(embed=embed)
            return

        embed = builder.splatfest(
            fest_name=fest["name"],
            teams=fest["teams"],
            start_time=fest.get("start_time"),
            end_time=fest.get("end_time"),
            image_url=fest.get("image_url"),
        )
        await interaction.followup.send(embed=embed)

    # ── Error handler ─────────────────────────────────────────────────────────

    async def cog_app_command_error(
        self,
        interaction: discord.Interaction,
        error: app_commands.AppCommandError,
    ) -> None:
        log.error("Rotation command error: %s", error, exc_info=error)
        embed = EmbedBuilder().error("An error occurred fetching rotation data. Please try again.")
        if interaction.response.is_done():
            await interaction.followup.send(embed=embed)
        else:
            await interaction.response.send_message(embed=embed)


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(RotationsCog(bot))
