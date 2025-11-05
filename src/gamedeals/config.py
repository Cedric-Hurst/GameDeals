import os
from dataclasses import dataclass
from typing import Optional
from dotenv import load_dotenv


@dataclass
class Settings:
    discord_webhook_url: str
    epic_locale: str = "en-US"
    epic_country: str = "US"
    bot_token: str = ""
    deals_channel_id: Optional[int] = None
    post_interval_minutes: int = 360


def load_settings() -> Settings:
    load_dotenv()
    webhook = os.getenv("DISCORD_WEBHOOK_URL", "").strip()
    locale = os.getenv("EPIC_LOCALE", "en-US").strip() or "en-US"
    country = os.getenv("EPIC_COUNTRY", "US").strip() or "US"
    bot_token = os.getenv("DISCORD_BOT_TOKEN", "").strip()
    deals_channel_env = os.getenv("DEALS_CHANNEL_ID", "").strip()
    deals_channel_id = int(deals_channel_env) if deals_channel_env.isdigit() else None
    try:
        post_interval = int(os.getenv("POST_INTERVAL_MINUTES", "360").strip())
    except Exception:
        post_interval = 360
    return Settings(
        discord_webhook_url=webhook,
        epic_locale=locale,
        epic_country=country,
        bot_token=bot_token,
        deals_channel_id=deals_channel_id,
        post_interval_minutes=post_interval,
    )
