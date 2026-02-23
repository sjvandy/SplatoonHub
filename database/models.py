"""
SQLAlchemy ORM models for SplatoonHub Bot.
"""
from __future__ import annotations

import datetime
from typing import Optional

from sqlalchemy import (
    BigInteger,
    Boolean,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


class GuildConfig(Base):
    """Per-guild bot configuration stored in the database."""
    __tablename__ = "guild_config"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    guild_id: Mapped[int] = mapped_column(BigInteger, unique=True, nullable=False, index=True)

    # Channel IDs (0 = not set)
    news_channel_id: Mapped[int] = mapped_column(BigInteger, default=0)
    rotation_channel_id: Mapped[int] = mapped_column(BigInteger, default=0)
    event_channel_id: Mapped[int] = mapped_column(BigInteger, default=0)
    splatfest_channel_id: Mapped[int] = mapped_column(BigInteger, default=0)

    # Feature toggles
    news_enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    rotations_enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    events_enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    splatfest_enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    auto_create_events: Mapped[bool] = mapped_column(Boolean, default=False)

    # Personality
    active_idol: Mapped[str] = mapped_column(String(32), default="shiver")
    personality_auto: Mapped[bool] = mapped_column(Boolean, default=True)

    # Splatfest role IDs
    splatfest_role_a: Mapped[int] = mapped_column(BigInteger, default=0)
    splatfest_role_b: Mapped[int] = mapped_column(BigInteger, default=0)
    splatfest_role_c: Mapped[int] = mapped_column(BigInteger, default=0)

    # Timestamps
    created_at: Mapped[datetime.datetime] = mapped_column(
        DateTime, server_default=func.now()
    )
    updated_at: Mapped[datetime.datetime] = mapped_column(
        DateTime, server_default=func.now(), onupdate=func.now()
    )

    # Relationships
    posted_items: Mapped[list["PostedItem"]] = relationship(
        back_populates="guild", cascade="all, delete-orphan"
    )
    splatfest_teams: Mapped[list["SplatfestTeam"]] = relationship(
        back_populates="guild", cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        return f"<GuildConfig guild_id={self.guild_id} idol={self.active_idol}>"


class PostedItem(Base):
    """Tracks news / event items that have already been posted to avoid duplicates."""
    __tablename__ = "posted_items"
    __table_args__ = (
        UniqueConstraint("guild_id", "item_id", "item_type", name="uq_guild_item"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    guild_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("guild_config.guild_id", ondelete="CASCADE"), index=True
    )
    item_id: Mapped[str] = mapped_column(String(256), nullable=False)
    item_type: Mapped[str] = mapped_column(String(64), nullable=False)  # "news" | "event"
    posted_at: Mapped[datetime.datetime] = mapped_column(
        DateTime, server_default=func.now()
    )

    guild: Mapped["GuildConfig"] = relationship(back_populates="posted_items")

    def __repr__(self) -> str:
        return f"<PostedItem guild={self.guild_id} type={self.item_type} id={self.item_id}>"


class SplatfestTeam(Base):
    """Tracks Splatfest team membership counts per guild."""
    __tablename__ = "splatfest_teams"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    guild_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("guild_config.guild_id", ondelete="CASCADE"), index=True
    )
    splatfest_name: Mapped[str] = mapped_column(String(128), nullable=False)
    team_name: Mapped[str] = mapped_column(String(64), nullable=False)
    member_count: Mapped[int] = mapped_column(Integer, default=0)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime.datetime] = mapped_column(
        DateTime, server_default=func.now()
    )

    guild: Mapped["GuildConfig"] = relationship(back_populates="splatfest_teams")

    def __repr__(self) -> str:
        return f"<SplatfestTeam guild={self.guild_id} fest={self.splatfest_name} team={self.team_name}>"


class ScheduledRotation(Base):
    """Cache of the last-known rotation schedule to detect changes."""
    __tablename__ = "scheduled_rotations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    mode: Mapped[str] = mapped_column(String(64), nullable=False)   # e.g. "turf_war", "ranked"
    stage_a: Mapped[Optional[str]] = mapped_column(String(128))
    stage_b: Mapped[Optional[str]] = mapped_column(String(128))
    rule: Mapped[Optional[str]] = mapped_column(String(64))
    start_time: Mapped[datetime.datetime] = mapped_column(DateTime, nullable=False)
    end_time: Mapped[datetime.datetime] = mapped_column(DateTime, nullable=False)
    raw_data: Mapped[Optional[str]] = mapped_column(Text)  # JSON snapshot
    fetched_at: Mapped[datetime.datetime] = mapped_column(
        DateTime, server_default=func.now()
    )

    __table_args__ = (
        UniqueConstraint("mode", "start_time", name="uq_rotation_mode_start"),
    )

    def __repr__(self) -> str:
        return f"<ScheduledRotation mode={self.mode} start={self.start_time}>"
