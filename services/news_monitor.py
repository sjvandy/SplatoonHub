"""
News monitor service.

Polls:
  1. A Nitter RSS feed for @SplatoonNA tweets
  2. The Nintendo news page for Splatoon-related articles

De-duplicates against the database and posts new items to the configured
news channel.
"""
from __future__ import annotations

import logging
import re
from typing import TYPE_CHECKING, Optional
from datetime import datetime

import aiohttp
import feedparser
from bs4 import BeautifulSoup
from sqlalchemy import select

import config
from database.session import get_session
from database.models import GuildConfig, PostedItem
from utils.embeds import EmbedBuilder

if TYPE_CHECKING:
    import discord

log = logging.getLogger(__name__)

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (compatible; SplatoonHubBot/2.0; +https://github.com/SplatoonHub)"
    )
}

NINTENDO_SEARCH_URL = (
    "https://www.nintendo.com/en-US/search/#q=splatoon&p=1&cat=all&sort=df"
)
NINTENDO_NEWS_BASE = "https://www.nintendo.com"


class NewsItem:
    __slots__ = ("item_id", "title", "url", "summary", "image_url", "source")

    def __init__(
        self,
        item_id: str,
        title: str,
        url: str,
        summary: str = "",
        image_url: Optional[str] = None,
        source: str = "",
    ) -> None:
        self.item_id = item_id
        self.title = title
        self.url = url
        self.summary = summary
        self.image_url = image_url
        self.source = source


class NewsMonitor:
    """Polls news sources and dispatches embeds to Discord channels."""

    def __init__(self, bot: "discord.Client") -> None:
        self.bot = bot
        self._http: Optional[aiohttp.ClientSession] = None

    async def start(self) -> None:
        self._http = aiohttp.ClientSession(headers=HEADERS)

    async def close(self) -> None:
        if self._http:
            await self._http.close()
            self._http = None

    # ── Internal fetch helpers ────────────────────────────────────────────────

    async def _fetch_text(self, url: str) -> Optional[str]:
        if self._http is None:
            self._http = aiohttp.ClientSession(headers=HEADERS)
        try:
            async with self._http.get(
                url, timeout=aiohttp.ClientTimeout(total=20)
            ) as resp:
                resp.raise_for_status()
                return await resp.text()
        except Exception as exc:
            log.warning("Failed to fetch %s: %s", url, exc)
            return None

    # ── Source scrapers ───────────────────────────────────────────────────────

    async def fetch_twitter_rss(self) -> list[NewsItem]:
        """Parse Nitter RSS feed for @SplatoonNA."""
        text = await self._fetch_text(config.SPLATOON_TWITTER_RSS)
        if not text:
            return []

        try:
            feed = feedparser.parse(text)
            items: list[NewsItem] = []
            for entry in feed.entries[:10]:  # latest 10
                item_id = entry.get("id") or entry.get("link", "")
                title = entry.get("title", "New Tweet from @SplatoonNA")
                url = entry.get("link", "")
                summary = entry.get("summary", "")
                # Strip HTML tags from summary
                if summary:
                    summary = BeautifulSoup(summary, "lxml").get_text(separator=" ")
                    summary = re.sub(r"\s+", " ", summary).strip()

                image_url: Optional[str] = None
                # Try to extract image from content
                content = entry.get("content", [{}])
                if content:
                    soup = BeautifulSoup(content[0].get("value", ""), "lxml")
                    img = soup.find("img")
                    if img:
                        image_url = img.get("src")

                items.append(
                    NewsItem(
                        item_id=item_id,
                        title=title,
                        url=url,
                        summary=summary[:500] if summary else "",
                        image_url=image_url,
                        source="@SplatoonNA on Twitter/X",
                    )
                )
            return items
        except Exception as exc:
            log.error("Failed to parse Twitter RSS: %s", exc)
            return []

    async def fetch_nintendo_news(self) -> list[NewsItem]:
        """
        Scrape Nintendo's search results page for Splatoon news.
        Note: Nintendo search is JS-rendered so results may be limited.
        Falls back gracefully if the page structure changes.
        """
        text = await self._fetch_text(NINTENDO_SEARCH_URL)
        if not text:
            return []

        items: list[NewsItem] = []
        try:
            soup = BeautifulSoup(text, "lxml")
            # Try to find news cards (structure may vary)
            cards = soup.select("article, .search-result-item, .card")
            for card in cards[:5]:
                link_el = card.find("a", href=True)
                if not link_el:
                    continue
                href = link_el["href"]
                url = href if href.startswith("http") else f"{NINTENDO_NEWS_BASE}{href}"
                title_el = card.find(["h2", "h3", "h4", ".title"])
                title = title_el.get_text(strip=True) if title_el else "Nintendo News"
                if not title or "splatoon" not in title.lower():
                    continue
                img_el = card.find("img")
                image_url = img_el.get("src") if img_el else None
                desc_el = card.find(["p", ".description", ".excerpt"])
                summary = desc_el.get_text(strip=True)[:400] if desc_el else ""

                items.append(
                    NewsItem(
                        item_id=url,
                        title=title,
                        url=url,
                        summary=summary,
                        image_url=image_url,
                        source="Nintendo.com",
                    )
                )
        except Exception as exc:
            log.error("Failed to scrape Nintendo news: %s", exc)

        return items

    # ── Main check loop ───────────────────────────────────────────────────────

    async def check_and_post(self) -> None:
        """Fetch news from all sources and post new items to all guilds."""
        all_items: list[NewsItem] = []
        all_items.extend(await self.fetch_twitter_rss())
        all_items.extend(await self.fetch_nintendo_news())

        if not all_items:
            log.debug("No news items fetched")
            return

        async with get_session() as session:
            # Load all guild configs that have news enabled
            result = await session.execute(
                select(GuildConfig).where(
                    GuildConfig.news_enabled == True,  # noqa: E712
                    GuildConfig.news_channel_id != 0,
                )
            )
            guilds: list[GuildConfig] = result.scalars().all()

        for guild_cfg in guilds:
            await self._post_new_items(guild_cfg, all_items)

    async def _post_new_items(
        self, guild_cfg: GuildConfig, items: list[NewsItem]
    ) -> None:
        channel = self.bot.get_channel(guild_cfg.news_channel_id)
        if channel is None:
            log.debug("News channel %d not found for guild %d", guild_cfg.news_channel_id, guild_cfg.guild_id)
            return

        embed_builder = EmbedBuilder(guild_cfg.active_idol)

        for item in items:
            # Check if already posted
            async with get_session() as session:
                result = await session.execute(
                    select(PostedItem).where(
                        PostedItem.guild_id == guild_cfg.guild_id,
                        PostedItem.item_id == item.item_id,
                        PostedItem.item_type == "news",
                    )
                )
                existing = result.scalar_one_or_none()
                if existing:
                    continue

                try:
                    embed = embed_builder.news(
                        title=item.title,
                        url=item.url,
                        summary=item.summary,
                        image_url=item.image_url,
                        source=item.source,
                    )
                    await channel.send(embed=embed)  # type: ignore[attr-defined]

                    # Record as posted
                    session.add(
                        PostedItem(
                            guild_id=guild_cfg.guild_id,
                            item_id=item.item_id,
                            item_type="news",
                        )
                    )
                    log.info(
                        "Posted news '%s' to guild %d",
                        item.title[:60],
                        guild_cfg.guild_id,
                    )
                except Exception as exc:
                    log.error(
                        "Failed to post news item '%s' to guild %d: %s",
                        item.item_id,
                        guild_cfg.guild_id,
                        exc,
                    )
