"""
Central configuration for SplatoonHub Bot.
Loads settings from environment variables with sensible defaults.
"""
import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).parent

# ── Discord ──────────────────────────────────────────────────────────────────
DISCORD_TOKEN: str = os.getenv("DISCORD_TOKEN", "")
DISCORD_GUILD_ID: int = int(os.getenv("DISCORD_GUILD_ID", "0"))

# ── Database ─────────────────────────────────────────────────────────────────
DATABASE_URL: str = os.getenv(
    "DATABASE_URL",
    f"sqlite+aiosync:///{BASE_DIR / 'data' / 'splatoonhub.db'}"
)
DATABASE_PATH: Path = BASE_DIR / "data" / "splatoonhub.db"

# ── External APIs ─────────────────────────────────────────────────────────────
SPLATOON3_INK_API: str = "https://splatoon3.ink/data"
SPLATOON3_INK_SCHEDULES: str = f"{SPLATOON3_INK_API}/schedules.json"
SPLATOON3_INK_GEAR: str = f"{SPLATOON3_INK_API}/gear.json"
SPLATOON3_INK_FESTIVALS: str = f"{SPLATOON3_INK_API}/festivals.json"
SPLATOON3_INK_COOP: str = f"{SPLATOON3_INK_API}/coop.json"

NINTENDO_NEWS_RSS: str = "https://www.nintendo.com/en-US/search/#q=splatoon&p=1&cat=all&sort=df"
SPLATOON_TWITTER_RSS: str = os.getenv(
    "TWITTER_RSS_URL",
    "https://nitter.poast.org/SplatoonNA/rss"
)

# ── Cache ─────────────────────────────────────────────────────────────────────
CACHE_DIR: Path = BASE_DIR / "data" / "cache"
ROTATION_CACHE_TTL: int = 300        # seconds
NEWS_CACHE_TTL: int = 600
FESTIVAL_CACHE_TTL: int = 1800

# ── Scheduler Intervals (seconds) ────────────────────────────────────────────
NEWS_CHECK_INTERVAL: int = int(os.getenv("NEWS_CHECK_INTERVAL", "300"))      # 5 min
ROTATION_CHECK_INTERVAL: int = int(os.getenv("ROTATION_CHECK_INTERVAL", "300"))  # 5 min
EVENT_CHECK_INTERVAL: int = int(os.getenv("EVENT_CHECK_INTERVAL", "3600"))   # 1 hr
PERSONALITY_CHECK_INTERVAL: int = int(os.getenv("PERSONALITY_CHECK_INTERVAL", "3600"))

# ── Idols / Personality ───────────────────────────────────────────────────────
DEFAULT_IDOL: str = os.getenv("DEFAULT_IDOL", "shiver")
VALID_IDOLS: list[str] = ["shiver", "frye", "bigman", "callie", "marie", "pearl", "marina"]

# ── Splatfest ─────────────────────────────────────────────────────────────────
SPLATFEST_TEAM_ROLES: dict[str, str] = {
    "team_a": os.getenv("SPLATFEST_ROLE_A", ""),
    "team_b": os.getenv("SPLATFEST_ROLE_B", ""),
    "team_c": os.getenv("SPLATFEST_ROLE_C", ""),
}

# ── Logging ───────────────────────────────────────────────────────────────────
LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO")
LOG_DIR: Path = BASE_DIR / "data" / "logs"

# ── Embed Colours ─────────────────────────────────────────────────────────────
IDOL_COLOURS: dict[str, int] = {
    "shiver":  0x6B4FBB,   # deep purple
    "frye":    0xF4A300,   # vivid amber
    "bigman":  0x2A9D8F,   # teal
    "callie":  0xE040FB,   # purple-pink
    "marie":   0x8BC34A,   # lime green
    "pearl":   0xFF4081,   # hot pink
    "marina":  0x26C6DA,   # cyan
    "default": 0x1E96E0,   # Splatoon blue
}

IDOL_IMAGES: dict[str, str] = {
    "shiver":  "https://cdn.wikimg.net/en/splatoonwiki/images/thumb/7/7c/S3_art_Shiver.png/250px-S3_art_Shiver.png",
    "frye":    "https://cdn.wikimg.net/en/splatoonwiki/images/thumb/a/a8/S3_art_Frye.png/250px-S3_art_Frye.png",
    "bigman":  "https://cdn.wikimg.net/en/splatoonwiki/images/thumb/3/3c/S3_art_Big_Man.png/250px-S3_art_Big_Man.png",
    "callie":  "https://cdn.wikimg.net/en/splatoonwiki/images/thumb/2/27/S2_art_Callie.png/250px-S2_art_Callie.png",
    "marie":   "https://cdn.wikimg.net/en/splatoonwiki/images/thumb/9/9b/S2_art_Marie.png/250px-S2_art_Marie.png",
    "pearl":   "https://cdn.wikimg.net/en/splatoonwiki/images/thumb/a/a8/S2_art_Pearl.png/250px-S2_art_Pearl.png",
    "marina":  "https://cdn.wikimg.net/en/splatoonwiki/images/thumb/9/95/S2_art_Marina.png/250px-S2_art_Marina.png",
}

# ── Validation ────────────────────────────────────────────────────────────────
def validate() -> list[str]:
    """Return list of missing required config values."""
    errors: list[str] = []
    if not DISCORD_TOKEN:
        errors.append("DISCORD_TOKEN is not set")
    if not DISCORD_GUILD_ID:
        errors.append("DISCORD_GUILD_ID is not set")
    return errors
