"""
Info cog — general-purpose user-facing commands.
"""
from __future__ import annotations

import datetime
import logging
import platform

import discord
from discord import app_commands
from discord.ext import commands
from sqlalchemy import select

from database.session import get_session
from database.models import GuildConfig
from utils.embeds import EmbedBuilder
from utils.personality import random_line
import config

log = logging.getLogger(__name__)

HELP_SECTIONS = [
    {
        "title": "🗺️ Rotations",
        "commands": [
            {"name": "rotations", "desc": "Current map rotations for all modes"},
            {"name": "salmon-run", "desc": "Current Grizzco Salmon Run shift"},
            {"name": "splatfest", "desc": "Active Splatfest info"},
        ],
    },
    {
        "title": "🎉 Splatfest Teams",
        "commands": [
            {"name": "team join", "desc": "Join a Splatfest team and get the role"},
            {"name": "team leave", "desc": "Leave your current Splatfest team"},
            {"name": "team stats", "desc": "See team membership counts"},
        ],
    },
    {
        "title": "⚙️ Admin (Manage Server required)",
        "commands": [
            {"name": "admin set-channel", "desc": "Configure bot output channels"},
            {"name": "admin toggle", "desc": "Enable/disable bot features"},
            {"name": "admin set-idol", "desc": "Choose the bot's personality / idol"},
            {"name": "admin set-splatfest-roles", "desc": "Link Discord roles to Splatfest teams"},
            {"name": "admin status", "desc": "Show current bot configuration"},
            {"name": "admin refresh-cache", "desc": "Force-refresh rotation data"},
        ],
    },
    {
        "title": "ℹ️ Info",
        "commands": [
            {"name": "help", "desc": "Show this help message"},
            {"name": "about", "desc": "About SplatoonHub Bot"},
            {"name": "ping", "desc": "Check the bot's latency"},
        ],
    },
]


async def _get_idol(guild_id: int | None) -> str:
    if guild_id is None:
        return config.DEFAULT_IDOL
    async with get_session() as session:
        result = await session.execute(
            select(GuildConfig.active_idol).where(GuildConfig.guild_id == guild_id)
        )
        idol = result.scalar_one_or_none()
    return idol or config.DEFAULT_IDOL


class InfoCog(commands.Cog, name="Info"):
    """General informational commands."""

    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    # ── /help ─────────────────────────────────────────────────────────────────

    @app_commands.command(name="help", description="Show all available commands")
    async def help(self, interaction: discord.Interaction) -> None:
        await interaction.response.defer()
        idol = await _get_idol(interaction.guild_id)
        embed = EmbedBuilder(idol).help_embed(HELP_SECTIONS)
        await interaction.followup.send(embed=embed)

    # ── /about ────────────────────────────────────────────────────────────────

    @app_commands.command(name="about", description="Learn about SplatoonHub Bot")
    async def about(self, interaction: discord.Interaction) -> None:
        await interaction.response.defer()
        idol = await _get_idol(interaction.guild_id)
        builder = EmbedBuilder(idol)

        embed = builder.info(
            title="🦑 About SplatoonHub Bot",
            description=(
                "SplatoonHub Bot keeps your Splatoon 3 community up to date with the latest "
                "news, map rotations, in-game events, and Splatfest info — all delivered with "
                "the personality of your favourite idol!"
            ),
        )
        embed.add_field(name="Version", value="2.0.0", inline=True)
        embed.add_field(name="Library", value=f"discord.py {discord.__version__}", inline=True)
        embed.add_field(name="Python", value=platform.python_version(), inline=True)
        embed.add_field(
            name="Features",
            value=(
                "• Real-time Splatoon news\n"
                "• Map rotation updates\n"
                "• In-game event detection\n"
                "• Splatfest team tracking\n"
                "• Dynamic idol personalities"
            ),
            inline=False,
        )
        embed.add_field(
            name="Data Sources",
            value="[splatoon3.ink](https://splatoon3.ink) · Nintendo.com · Twitter/X",
            inline=False,
        )
        await interaction.followup.send(embed=embed)

    # ── /ping ─────────────────────────────────────────────────────────────────

    @app_commands.command(name="ping", description="Check the bot's response latency")
    async def ping(self, interaction: discord.Interaction) -> None:
        latency_ms = round(self.bot.latency * 1000)
        idol = await _get_idol(interaction.guild_id)
        builder = EmbedBuilder(idol)

        if latency_ms < 100:
            quality = "Excellent 🟢"
        elif latency_ms < 200:
            quality = "Good 🟡"
        else:
            quality = "High 🔴"

        embed = builder.info(
            title="🏓 Pong!",
            description=f"**Gateway latency:** {latency_ms}ms\n**Quality:** {quality}",
        )
        await interaction.response.send_message(embed=embed)


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(InfoCog(bot))
