"""
Admin cog — server management slash commands.

All commands require the Manage Guild permission (or Administrator).
"""
from __future__ import annotations

import logging
from typing import Optional

import discord
from discord import app_commands
from discord.ext import commands
from sqlalchemy import select

import config
from database.session import get_session
from database.models import GuildConfig
from services.personality_service import PersonalityService
from utils.embeds import EmbedBuilder

log = logging.getLogger(__name__)


def admin_only() -> app_commands.check:
    """Decorator: user must have Manage Guild or Administrator."""
    async def predicate(interaction: discord.Interaction) -> bool:
        if not interaction.guild:
            raise app_commands.CheckFailure("This command can only be used in a server.")
        member = interaction.user
        if isinstance(member, discord.Member):
            if member.guild_permissions.manage_guild or member.guild_permissions.administrator:
                return True
        raise app_commands.CheckFailure(
            "You need the **Manage Server** permission to use this command."
        )
    return app_commands.check(predicate)


async def ensure_guild_config(guild_id: int) -> GuildConfig:
    """Get or create GuildConfig for *guild_id*."""
    async with get_session() as session:
        result = await session.execute(
            select(GuildConfig).where(GuildConfig.guild_id == guild_id)
        )
        cfg = result.scalar_one_or_none()
        if cfg is None:
            cfg = GuildConfig(guild_id=guild_id)
            session.add(cfg)
    return cfg


class AdminCog(commands.Cog, name="Admin"):
    """Server management commands for SplatoonHub Bot."""

    admin_group = app_commands.Group(
        name="admin",
        description="Bot configuration (requires Manage Server)",
    )

    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    def _embed(self, guild_id: int) -> EmbedBuilder:
        # Try to read idol from cache; fall back to default
        return EmbedBuilder(config.DEFAULT_IDOL)

    # ── /admin set-channel ────────────────────────────────────────────────────

    @admin_group.command(name="set-channel", description="Set a bot output channel")
    @admin_only()
    @app_commands.describe(
        channel_type="Which channel to configure",
        channel="The text channel to use",
    )
    @app_commands.choices(
        channel_type=[
            app_commands.Choice(name="News", value="news"),
            app_commands.Choice(name="Rotations", value="rotations"),
            app_commands.Choice(name="Events", value="events"),
            app_commands.Choice(name="Splatfest", value="splatfest"),
        ]
    )
    async def set_channel(
        self,
        interaction: discord.Interaction,
        channel_type: app_commands.Choice[str],
        channel: discord.TextChannel,
    ) -> None:
        await interaction.response.defer(ephemeral=True)
        guild_id = interaction.guild_id

        async with get_session() as session:
            result = await session.execute(
                select(GuildConfig).where(GuildConfig.guild_id == guild_id)
            )
            cfg = result.scalar_one_or_none()
            if cfg is None:
                cfg = GuildConfig(guild_id=guild_id)
                session.add(cfg)

            field_map = {
                "news": "news_channel_id",
                "rotations": "rotation_channel_id",
                "events": "event_channel_id",
                "splatfest": "splatfest_channel_id",
            }
            setattr(cfg, field_map[channel_type.value], channel.id)

        embed = EmbedBuilder().success(
            f"**{channel_type.name}** channel set to {channel.mention}."
        )
        await interaction.followup.send(embed=embed, ephemeral=True)
        log.info("Guild %d: set %s channel to %d", guild_id, channel_type.value, channel.id)

    # ── /admin toggle ─────────────────────────────────────────────────────────

    @admin_group.command(name="toggle", description="Enable or disable a bot feature")
    @admin_only()
    @app_commands.describe(feature="Which feature to toggle")
    @app_commands.choices(
        feature=[
            app_commands.Choice(name="News", value="news"),
            app_commands.Choice(name="Rotations", value="rotations"),
            app_commands.Choice(name="Events", value="events"),
            app_commands.Choice(name="Splatfest", value="splatfest"),
            app_commands.Choice(name="Auto-create Discord Events", value="auto_events"),
        ]
    )
    async def toggle(
        self,
        interaction: discord.Interaction,
        feature: app_commands.Choice[str],
    ) -> None:
        await interaction.response.defer(ephemeral=True)
        guild_id = interaction.guild_id

        field_map = {
            "news": "news_enabled",
            "rotations": "rotations_enabled",
            "events": "events_enabled",
            "splatfest": "splatfest_enabled",
            "auto_events": "auto_create_events",
        }
        field = field_map[feature.value]

        async with get_session() as session:
            result = await session.execute(
                select(GuildConfig).where(GuildConfig.guild_id == guild_id)
            )
            cfg = result.scalar_one_or_none()
            if cfg is None:
                cfg = GuildConfig(guild_id=guild_id)
                session.add(cfg)
            current = getattr(cfg, field)
            setattr(cfg, field, not current)
            new_state = not current

        state_str = "**enabled** ✅" if new_state else "**disabled** ❌"
        embed = EmbedBuilder().success(f"**{feature.name}** is now {state_str}.")
        await interaction.followup.send(embed=embed, ephemeral=True)

    # ── /admin set-idol ───────────────────────────────────────────────────────

    @admin_group.command(name="set-idol", description="Set the bot's active personality / idol")
    @admin_only()
    @app_commands.describe(idol="Which idol to use", auto="Re-enable automatic idol switching")
    @app_commands.choices(
        idol=[
            app_commands.Choice(name="Shiver", value="shiver"),
            app_commands.Choice(name="Frye", value="frye"),
            app_commands.Choice(name="Big Man", value="bigman"),
            app_commands.Choice(name="Callie", value="callie"),
            app_commands.Choice(name="Marie", value="marie"),
            app_commands.Choice(name="Pearl", value="pearl"),
            app_commands.Choice(name="Marina", value="marina"),
            app_commands.Choice(name="Auto (let the bot decide)", value="auto"),
        ]
    )
    async def set_idol(
        self,
        interaction: discord.Interaction,
        idol: app_commands.Choice[str],
    ) -> None:
        await interaction.response.defer(ephemeral=True)
        guild_id = interaction.guild_id

        if idol.value == "auto":
            success = await PersonalityService.enable_auto(guild_id)
            msg = "Automatic idol selection **enabled**. The bot will switch idols based on game events."
        else:
            success = await PersonalityService.set_idol(guild_id, idol.value)
            msg = f"Idol set to **{idol.name}**. Automatic switching **disabled**."

        if success:
            embed = EmbedBuilder(idol.value if idol.value != "auto" else "shiver").success(msg)
        else:
            embed = EmbedBuilder().error("Guild config not found. Try again after the bot has been set up.")
        await interaction.followup.send(embed=embed, ephemeral=True)

    # ── /admin set-splatfest-roles ────────────────────────────────────────────

    @admin_group.command(
        name="set-splatfest-roles",
        description="Assign Discord roles to Splatfest teams",
    )
    @admin_only()
    @app_commands.describe(
        team_a="Role for Team A",
        team_b="Role for Team B",
        team_c="Role for Team C (optional for 2-team fests)",
    )
    async def set_splatfest_roles(
        self,
        interaction: discord.Interaction,
        team_a: discord.Role,
        team_b: discord.Role,
        team_c: Optional[discord.Role] = None,
    ) -> None:
        await interaction.response.defer(ephemeral=True)
        guild_id = interaction.guild_id

        async with get_session() as session:
            result = await session.execute(
                select(GuildConfig).where(GuildConfig.guild_id == guild_id)
            )
            cfg = result.scalar_one_or_none()
            if cfg is None:
                cfg = GuildConfig(guild_id=guild_id)
                session.add(cfg)
            cfg.splatfest_role_a = team_a.id
            cfg.splatfest_role_b = team_b.id
            cfg.splatfest_role_c = team_c.id if team_c else 0

        lines = [f"Team A → {team_a.mention}", f"Team B → {team_b.mention}"]
        if team_c:
            lines.append(f"Team C → {team_c.mention}")
        embed = EmbedBuilder().success("\n".join(lines), title="Splatfest roles updated")
        await interaction.followup.send(embed=embed, ephemeral=True)

    # ── /admin status ─────────────────────────────────────────────────────────

    @admin_group.command(name="status", description="Show current bot configuration for this server")
    @admin_only()
    async def status(self, interaction: discord.Interaction) -> None:
        await interaction.response.defer(ephemeral=True)
        guild_id = interaction.guild_id

        async with get_session() as session:
            result = await session.execute(
                select(GuildConfig).where(GuildConfig.guild_id == guild_id)
            )
            cfg = result.scalar_one_or_none()

        if cfg is None:
            embed = EmbedBuilder().error("No configuration found. The bot hasn't been set up yet.")
            await interaction.followup.send(embed=embed, ephemeral=True)
            return

        def ch(cid: int) -> str:
            return f"<#{cid}>" if cid else "*(not set)*"

        def on_off(val: bool) -> str:
            return "✅ On" if val else "❌ Off"

        embed = EmbedBuilder(cfg.active_idol).info(
            title="⚙️ SplatoonHub Bot Configuration",
            description=f"Guild ID: `{guild_id}`",
        )
        embed.add_field(name="📰 News", value=f"{on_off(cfg.news_enabled)}\n{ch(cfg.news_channel_id)}", inline=True)
        embed.add_field(name="🗺️ Rotations", value=f"{on_off(cfg.rotations_enabled)}\n{ch(cfg.rotation_channel_id)}", inline=True)
        embed.add_field(name="📅 Events", value=f"{on_off(cfg.events_enabled)}\n{ch(cfg.event_channel_id)}", inline=True)
        embed.add_field(name="🎉 Splatfest", value=f"{on_off(cfg.splatfest_enabled)}\n{ch(cfg.splatfest_channel_id)}", inline=True)
        embed.add_field(name="🤖 Auto Discord Events", value=on_off(cfg.auto_create_events), inline=True)
        embed.add_field(
            name="🎭 Active Idol",
            value=f"{cfg.active_idol.title()} ({'Auto' if cfg.personality_auto else 'Manual'})",
            inline=True,
        )
        await interaction.followup.send(embed=embed, ephemeral=True)

    # ── /admin refresh-cache ──────────────────────────────────────────────────

    @admin_group.command(name="refresh-cache", description="Force refresh of cached rotation data")
    @admin_only()
    async def refresh_cache(self, interaction: discord.Interaction) -> None:
        await interaction.response.defer(ephemeral=True)
        try:
            rotation_service = self.bot.rotation_service  # type: ignore[attr-defined]
            await rotation_service.invalidate_cache()
            embed = EmbedBuilder().success("Rotation cache cleared. Data will be refreshed on the next fetch.")
        except Exception as exc:
            embed = EmbedBuilder().error(f"Failed to clear cache: {exc}")
        await interaction.followup.send(embed=embed, ephemeral=True)

    # ── Error handler ─────────────────────────────────────────────────────────

    async def cog_app_command_error(
        self,
        interaction: discord.Interaction,
        error: app_commands.AppCommandError,
    ) -> None:
        msg = str(error)
        if isinstance(error, app_commands.CheckFailure):
            msg = str(error)
        else:
            log.error("Admin command error: %s", error, exc_info=error)
            msg = "An unexpected error occurred. Please try again."

        embed = EmbedBuilder().error(msg)
        if interaction.response.is_done():
            await interaction.followup.send(embed=embed, ephemeral=True)
        else:
            await interaction.response.send_message(embed=embed, ephemeral=True)


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(AdminCog(bot))
