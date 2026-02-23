"""
Centralised embed builder.
All Discord embeds created by the bot go through here so styling
is consistent and personality-aware.
"""
from __future__ import annotations

import datetime
import random
from typing import Optional

import discord

import config
from .personality import get_personality, random_line
from .time_helpers import discord_timestamp


class EmbedBuilder:
    """Factory for styled Discord embeds."""

    def __init__(self, idol: str = "shiver") -> None:
        self.idol = idol
        self.personality = get_personality(idol)

    # ── Internal helpers ──────────────────────────────────────────────────────

    def _base(self, title: str, description: str = "") -> discord.Embed:
        embed = discord.Embed(
            title=title,
            description=description,
            color=self.personality["color"],
            timestamp=datetime.datetime.utcnow(),
        )
        embed.set_thumbnail(url=self.personality["thumbnail"])
        embed.set_footer(text=random_line(self.idol, "catchphrases"))
        return embed

    # ── Public builders ───────────────────────────────────────────────────────

    def news(
        self,
        title: str,
        url: str,
        summary: str = "",
        image_url: Optional[str] = None,
        source: str = "",
    ) -> discord.Embed:
        intro = random_line(self.idol, "news_intros")
        description = f"*{intro}*\n\n{summary}" if summary else f"*{intro}*"

        embed = self._base(title=title, description=description)
        embed.url = url
        if image_url:
            embed.set_image(url=image_url)
        if source:
            embed.add_field(name="Source", value=source, inline=True)
        return embed

    def event_announcement(
        self,
        name: str,
        description: str,
        start_time: datetime.datetime,
        end_time: Optional[datetime.datetime] = None,
        url: str = "",
        image_url: Optional[str] = None,
    ) -> discord.Embed:
        intro = random_line(self.idol, "event_intros")
        desc_parts = [f"*{intro}*", "", description]
        embed = self._base(title=f"📅 {name}", description="\n".join(desc_parts))

        embed.add_field(
            name="Starts",
            value=discord_timestamp(start_time, style="F"),
            inline=True,
        )
        if end_time:
            embed.add_field(
                name="Ends",
                value=discord_timestamp(end_time, style="F"),
                inline=True,
            )
        if url:
            embed.url = url
        if image_url:
            embed.set_image(url=image_url)
        return embed

    def rotation(
        self,
        mode: str,
        stages: list[tuple[str, Optional[str]]],  # [(name, image_url), …]
        rule: str = "",
        start_time: Optional[datetime.datetime] = None,
        end_time: Optional[datetime.datetime] = None,
    ) -> discord.Embed:
        intro = random_line(self.idol, "rotation_intros")
        title = f"🗺️ {mode}"
        desc = f"*{intro}*"
        if rule:
            desc += f"\n**Rule:** {rule}"
        embed = self._base(title=title, description=desc)

        for stage_name, stage_img in stages:
            embed.add_field(name="Stage", value=stage_name, inline=True)

        if start_time and end_time:
            embed.add_field(
                name="Time Window",
                value=(
                    f"{discord_timestamp(start_time, 't')} → "
                    f"{discord_timestamp(end_time, 't')}"
                ),
                inline=False,
            )
        # Set the first stage image as the embed image if available
        if stages and stages[0][1]:
            embed.set_image(url=stages[0][1])
        return embed

    def rotations_summary(
        self,
        rotations: list[dict],
    ) -> discord.Embed:
        """Multi-mode rotation summary embed."""
        intro = random_line(self.idol, "rotation_intros")
        embed = self._base(title="🗺️ Current Map Rotations", description=f"*{intro}*")

        for rot in rotations:
            mode = rot.get("mode", "Unknown")
            rule = rot.get("rule", "")
            stages = rot.get("stages", [])
            start = rot.get("start_time")
            end = rot.get("end_time")

            stage_text = " vs ".join(stages) if stages else "TBA"
            time_text = ""
            if start and end:
                time_text = (
                    f"\n{discord_timestamp(start, 't')} → {discord_timestamp(end, 't')}"
                )
            header = f"**{mode}**" + (f" — {rule}" if rule else "")
            embed.add_field(
                name=header,
                value=stage_text + time_text,
                inline=False,
            )
        return embed

    def salmon_run(
        self,
        stage: str,
        weapons: list[str],
        start_time: Optional[datetime.datetime] = None,
        end_time: Optional[datetime.datetime] = None,
        boss: str = "",
    ) -> discord.Embed:
        embed = self._base(title="🐟 Salmon Run — Grizzco Shift")
        embed.add_field(name="Stage", value=stage, inline=True)
        if boss:
            embed.add_field(name="King Salmonid", value=boss, inline=True)
        embed.add_field(name="Weapons", value="\n".join(f"• {w}" for w in weapons) or "Random", inline=False)
        if start_time and end_time:
            embed.add_field(
                name="Shift Window",
                value=(
                    f"{discord_timestamp(start_time, 'F')}\n→ {discord_timestamp(end_time, 'F')}"
                ),
                inline=False,
            )
        return embed

    def splatfest(
        self,
        fest_name: str,
        teams: list[str],
        start_time: Optional[datetime.datetime] = None,
        end_time: Optional[datetime.datetime] = None,
        image_url: Optional[str] = None,
    ) -> discord.Embed:
        intro = random_line(self.idol, "splatfest_intros")
        embed = self._base(title=f"🎉 Splatfest: {fest_name}", description=f"*{intro}*")

        team_emojis = ["🟣", "🟡", "🔵"]
        for i, team in enumerate(teams):
            emoji = team_emojis[i] if i < len(team_emojis) else "⬜"
            embed.add_field(name=f"Team {i + 1}", value=f"{emoji} {team}", inline=True)

        if start_time and end_time:
            embed.add_field(
                name="Dates",
                value=(
                    f"{discord_timestamp(start_time, 'D')} → "
                    f"{discord_timestamp(end_time, 'D')}"
                ),
                inline=False,
            )
        if image_url:
            embed.set_image(url=image_url)
        return embed

    def team_stats(
        self,
        fest_name: str,
        teams: list[dict],  # [{"name": str, "count": int}, …]
    ) -> discord.Embed:
        embed = self._base(
            title=f"📊 Splatfest Team Stats: {fest_name}",
            description="Current server team membership counts",
        )
        total = sum(t.get("count", 0) for t in teams)
        team_emojis = ["🟣", "🟡", "🔵"]
        for i, team in enumerate(teams):
            emoji = team_emojis[i] if i < len(team_emojis) else "⬜"
            count = team.get("count", 0)
            pct = f"{(count / total * 100):.1f}%" if total > 0 else "0%"
            bar = "█" * int(count / max(total, 1) * 10)
            embed.add_field(
                name=f"{emoji} {team['name']}",
                value=f"{count} members ({pct})\n`{bar:<10}`",
                inline=False,
            )
        return embed

    def error(self, message: str, title: str = "Oops!") -> discord.Embed:
        embed = discord.Embed(
            title=f"❌ {title}",
            description=message,
            color=0xFF4444,
            timestamp=datetime.datetime.utcnow(),
        )
        return embed

    def success(self, message: str, title: str = "Done!") -> discord.Embed:
        embed = discord.Embed(
            title=f"✅ {title}",
            description=message,
            color=0x44FF88,
            timestamp=datetime.datetime.utcnow(),
        )
        return embed

    def info(self, title: str, description: str = "") -> discord.Embed:
        return self._base(title=title, description=description)

    def help_embed(self, commands_data: list[dict]) -> discord.Embed:
        greeting = random_line(self.idol, "greetings")
        embed = self._base(
            title="📖 SplatoonHub Bot — Help",
            description=f"*{greeting}*\n\nHere's everything I can do:",
        )
        for section in commands_data:
            cmd_list = "\n".join(
                f"`/{cmd['name']}` — {cmd['desc']}"
                for cmd in section.get("commands", [])
            )
            embed.add_field(name=section["title"], value=cmd_list or "—", inline=False)
        return embed
