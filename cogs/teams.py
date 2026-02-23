"""
Teams cog — Splatfest team membership tracking slash commands.
"""
from __future__ import annotations

import logging
from typing import Optional

import discord
from discord import app_commands
from discord.ext import commands
from sqlalchemy import select

from database.session import get_session
from database.models import GuildConfig, SplatfestTeam
from utils.embeds import EmbedBuilder
import config

log = logging.getLogger(__name__)


async def _get_guild_cfg(guild_id: int) -> Optional[GuildConfig]:
    async with get_session() as session:
        result = await session.execute(
            select(GuildConfig).where(GuildConfig.guild_id == guild_id)
        )
        return result.scalar_one_or_none()


class TeamsCog(commands.Cog, name="Teams"):
    """Splatfest team tracking commands."""

    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    # ── /team join ────────────────────────────────────────────────────────────

    team_group = app_commands.Group(
        name="team",
        description="Splatfest team commands",
    )

    @team_group.command(name="join", description="Join a Splatfest team and get the team role")
    @app_commands.describe(team="Which team are you joining?")
    @app_commands.choices(
        team=[
            app_commands.Choice(name="Team A", value="a"),
            app_commands.Choice(name="Team B", value="b"),
            app_commands.Choice(name="Team C", value="c"),
        ]
    )
    async def team_join(
        self, interaction: discord.Interaction, team: app_commands.Choice[str]
    ) -> None:
        await interaction.response.defer(ephemeral=True)

        if not interaction.guild or not isinstance(interaction.user, discord.Member):
            await interaction.followup.send("This command must be used in a server.", ephemeral=True)
            return

        guild_cfg = await _get_guild_cfg(interaction.guild_id)
        if not guild_cfg:
            embed = EmbedBuilder().error("Bot not configured for this server. Contact an admin.")
            await interaction.followup.send(embed=embed, ephemeral=True)
            return

        role_id_map = {"a": guild_cfg.splatfest_role_a, "b": guild_cfg.splatfest_role_b, "c": guild_cfg.splatfest_role_c}
        role_id = role_id_map.get(team.value, 0)

        if not role_id:
            embed = EmbedBuilder(guild_cfg.active_idol).error(
                f"Team {team.name} role hasn't been configured yet. Ask an admin to set it up with `/admin set-splatfest-roles`."
            )
            await interaction.followup.send(embed=embed, ephemeral=True)
            return

        role = interaction.guild.get_role(role_id)
        if not role:
            embed = EmbedBuilder(guild_cfg.active_idol).error("Team role not found. It may have been deleted.")
            await interaction.followup.send(embed=embed, ephemeral=True)
            return

        member = interaction.user

        # Remove other team roles first
        all_role_ids = {
            interaction.guild.get_role(guild_cfg.splatfest_role_a),
            interaction.guild.get_role(guild_cfg.splatfest_role_b),
            interaction.guild.get_role(guild_cfg.splatfest_role_c),
        }
        roles_to_remove = [r for r in all_role_ids if r and r != role and r in member.roles]
        if roles_to_remove:
            await member.remove_roles(*roles_to_remove, reason="Splatfest team switch")

        await member.add_roles(role, reason="Joined Splatfest team via /team join")

        embed = EmbedBuilder(guild_cfg.active_idol).success(
            f"You've joined **{role.name}** for this Splatfest! Good luck out there! 🎉",
            title="Team Joined!",
        )
        await interaction.followup.send(embed=embed, ephemeral=True)
        log.info("User %d joined Splatfest team %s in guild %d", interaction.user.id, team.value, interaction.guild_id)

    # ── /team leave ───────────────────────────────────────────────────────────

    @team_group.command(name="leave", description="Leave your current Splatfest team")
    async def team_leave(self, interaction: discord.Interaction) -> None:
        await interaction.response.defer(ephemeral=True)

        if not interaction.guild or not isinstance(interaction.user, discord.Member):
            await interaction.followup.send("This command must be used in a server.", ephemeral=True)
            return

        guild_cfg = await _get_guild_cfg(interaction.guild_id)
        if not guild_cfg:
            await interaction.followup.send("Bot not configured.", ephemeral=True)
            return

        member = interaction.user
        role_ids = {guild_cfg.splatfest_role_a, guild_cfg.splatfest_role_b, guild_cfg.splatfest_role_c}
        roles_to_remove = [
            r for rid in role_ids
            if rid and (r := interaction.guild.get_role(rid)) and r in member.roles
        ]

        if not roles_to_remove:
            embed = EmbedBuilder(guild_cfg.active_idol).info(
                title="No Team",
                description="You're not currently on a Splatfest team.",
            )
            await interaction.followup.send(embed=embed, ephemeral=True)
            return

        await member.remove_roles(*roles_to_remove, reason="Left Splatfest team via /team leave")
        embed = EmbedBuilder(guild_cfg.active_idol).success(
            "You've left your Splatfest team. You can rejoin at any time with `/team join`.",
            title="Team Left",
        )
        await interaction.followup.send(embed=embed, ephemeral=True)

    # ── /team stats ───────────────────────────────────────────────────────────

    @team_group.command(name="stats", description="See current Splatfest team membership counts")
    async def team_stats(self, interaction: discord.Interaction) -> None:
        await interaction.response.defer()

        if not interaction.guild:
            await interaction.followup.send("This command must be used in a server.")
            return

        guild_cfg = await _get_guild_cfg(interaction.guild_id)
        if not guild_cfg:
            embed = EmbedBuilder().error("Bot not configured for this server.")
            await interaction.followup.send(embed=embed)
            return

        builder = EmbedBuilder(guild_cfg.active_idol)

        # Count members in each role
        role_labels = {
            guild_cfg.splatfest_role_a: "Team A",
            guild_cfg.splatfest_role_b: "Team B",
            guild_cfg.splatfest_role_c: "Team C",
        }
        teams_data: list[dict] = []
        for role_id, label in role_labels.items():
            if not role_id:
                continue
            role = interaction.guild.get_role(role_id)
            if not role:
                continue
            teams_data.append({"name": role.name or label, "count": len(role.members)})

        if not teams_data:
            embed = builder.info(
                title="📊 No Teams Configured",
                description="Splatfest team roles haven't been set up yet. Ask an admin to use `/admin set-splatfest-roles`.",
            )
            await interaction.followup.send(embed=embed)
            return

        # Get active Splatfest name
        fest_name = "Current Splatfest"
        try:
            fest = await self.bot.rotation_service.get_active_splatfest()  # type: ignore[attr-defined]
            if fest:
                fest_name = fest["name"]
        except Exception:
            pass

        embed = builder.team_stats(fest_name=fest_name, teams=teams_data)
        await interaction.followup.send(embed=embed)

    # ── Error handler ─────────────────────────────────────────────────────────

    async def cog_app_command_error(
        self,
        interaction: discord.Interaction,
        error: app_commands.AppCommandError,
    ) -> None:
        log.error("Teams command error: %s", error, exc_info=error)
        embed = EmbedBuilder().error(str(error) if isinstance(error, app_commands.CheckFailure) else "An unexpected error occurred.")
        if interaction.response.is_done():
            await interaction.followup.send(embed=embed, ephemeral=True)
        else:
            await interaction.response.send_message(embed=embed, ephemeral=True)


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(TeamsCog(bot))
