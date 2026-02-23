"""
Fetches and caches map rotation data from splatoon3.ink.
"""
from __future__ import annotations

import json
import logging
from typing import Any, Optional

import aiohttp

import config
from utils.cache import SimpleCache
from utils.time_helpers import parse_iso, utc_now

log = logging.getLogger(__name__)

HEADERS = {
    "User-Agent": "SplatoonHubBot/2.0 (Discord bot; contact via GitHub)",
    "Accept-Language": "en-US,en;q=0.9",
}


class RotationService:
    """Wraps splatoon3.ink schedule endpoints."""

    def __init__(self) -> None:
        self._cache = SimpleCache(default_ttl=config.ROTATION_CACHE_TTL)
        self._session: Optional[aiohttp.ClientSession] = None

    # ── Lifecycle ─────────────────────────────────────────────────────────────

    async def start(self) -> None:
        self._session = aiohttp.ClientSession(headers=HEADERS)

    async def close(self) -> None:
        if self._session:
            await self._session.close()
            self._session = None

    # ── Data fetch ────────────────────────────────────────────────────────────

    async def _fetch_json(self, url: str) -> Optional[dict]:
        if self._session is None:
            self._session = aiohttp.ClientSession(headers=HEADERS)
        try:
            async with self._session.get(url, timeout=aiohttp.ClientTimeout(total=15)) as resp:
                resp.raise_for_status()
                return await resp.json(content_type=None)
        except Exception as exc:
            log.error("Failed to fetch %s: %s", url, exc)
            return None

    async def get_schedules(self) -> Optional[dict]:
        """Return raw schedules JSON (cached)."""
        cached = await self._cache.get("schedules")
        if cached is not None:
            return cached

        data = await self._fetch_json(config.SPLATOON3_INK_SCHEDULES)
        if data:
            await self._cache.set("schedules", data)
            await self._cache.save_to_disk("schedules", data)
        else:
            data = await self._cache.load_from_disk("schedules")
        return data

    async def get_coop_schedules(self) -> Optional[dict]:
        """Return raw Salmon Run schedule JSON (cached)."""
        cached = await self._cache.get("coop")
        if cached is not None:
            return cached

        data = await self._fetch_json(config.SPLATOON3_INK_COOP)
        if data:
            await self._cache.set("coop", data)
            await self._cache.save_to_disk("coop", data)
        else:
            data = await self._cache.load_from_disk("coop")
        return data

    async def get_festivals(self) -> Optional[dict]:
        """Return Splatfest / festival data (cached)."""
        cached = await self._cache.get("festivals")
        if cached is not None:
            return cached

        data = await self._fetch_json(config.SPLATOON3_INK_FESTIVALS)
        if data:
            await self._cache.set("festivals", data, ttl=config.FESTIVAL_CACHE_TTL)
            await self._cache.save_to_disk("festivals", data)
        else:
            data = await self._cache.load_from_disk("festivals")
        return data

    async def invalidate_cache(self) -> None:
        await self._cache.clear()

    # ── Parsed helpers ────────────────────────────────────────────────────────

    async def get_current_rotations(self) -> list[dict]:
        """
        Return list of current rotation dicts:
        {mode, rule, stages: [str], start_time, end_time}
        """
        raw = await self.get_schedules()
        if not raw:
            return []

        now = utc_now()
        results: list[dict] = []

        schedule_data = raw.get("data", {})

        mode_map = {
            "regularSchedules": "Turf War",
            "bankaraSchedules": "Anarchy Battle",
            "xSchedules": "X Battle",
            "leagueSchedules": "League Battle",
        }

        for key, label in mode_map.items():
            nodes = (
                schedule_data.get(key, {})
                .get("nodes", [])
            )
            for node in nodes:
                try:
                    start = parse_iso(node["startTime"])
                    end = parse_iso(node["endTime"])
                    if start <= now <= end:
                        setting_key = (
                            "regularMatchSetting"
                            if key == "regularSchedules"
                            else (
                                "bankaraMatchSettings"
                                if key == "bankaraSchedules"
                                else "xMatchSetting"
                                if key == "xSchedules"
                                else "leagueMatchSetting"
                            )
                        )
                        setting = node.get(setting_key)
                        # Anarchy has two settings (open / series)
                        if isinstance(setting, list):
                            for s in setting:
                                results.append(
                                    self._parse_setting(label, s, start, end)
                                )
                        elif setting:
                            results.append(
                                self._parse_setting(label, setting, start, end)
                            )
                        break
                except Exception as exc:
                    log.debug("Error parsing rotation node: %s", exc)

        return results

    @staticmethod
    def _parse_setting(mode: str, setting: dict, start, end) -> dict:
        vs_stages = setting.get("vsStages", [])
        stages = [s.get("name", "Unknown") for s in vs_stages]
        rule = setting.get("vsRule", {}).get("name", "")
        mode_label = mode
        if "bankaraMode" in setting:
            mode_label = f"{mode} ({setting['bankaraMode'].title()})"
        return {
            "mode": mode_label,
            "rule": rule,
            "stages": stages,
            "start_time": start,
            "end_time": end,
        }

    async def get_current_salmon_run(self) -> Optional[dict]:
        """Return current (or next) Salmon Run shift info."""
        raw = await self.get_coop_schedules()
        if not raw:
            return None

        now = utc_now()
        nodes = (
            raw.get("data", {})
            .get("coopGroupingSchedule", {})
            .get("regularSchedules", {})
            .get("nodes", [])
        )
        for node in nodes:
            try:
                start = parse_iso(node["startTime"])
                end = parse_iso(node["endTime"])
                if start <= now <= end or start > now:
                    setting = node.get("setting", {})
                    stage = setting.get("coopStage", {}).get("name", "Unknown")
                    weapons = [
                        w.get("name", "Random")
                        for w in setting.get("weapons", [])
                    ]
                    boss = node.get("__splatoon3ink_king_salmonid_guess", "")
                    return {
                        "stage": stage,
                        "weapons": weapons,
                        "boss": boss,
                        "start_time": start,
                        "end_time": end,
                    }
            except Exception as exc:
                log.debug("Error parsing salmon run node: %s", exc)
        return None

    async def get_active_splatfest(self) -> Optional[dict]:
        """Return active Splatfest info if one is currently running."""
        raw = await self.get_festivals()
        if not raw:
            return None

        now = utc_now()
        us_festivals = (
            raw.get("US", {}).get("data", {}).get("festRecords", {}).get("nodes", [])
        )
        for fest in us_festivals:
            try:
                start = parse_iso(fest["startTime"])
                end = parse_iso(fest["endTime"])
                if start <= now <= end:
                    teams = [t.get("teamName", "") for t in fest.get("teams", [])]
                    return {
                        "name": fest.get("title", "Splatfest"),
                        "teams": teams,
                        "start_time": start,
                        "end_time": end,
                        "image_url": fest.get("image", {}).get("url"),
                    }
            except Exception as exc:
                log.debug("Error parsing festival node: %s", exc)
        return None
