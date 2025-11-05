from __future__ import annotations

import json
import time
from typing import Any, Dict, List, Optional

import requests
from tenacity import retry, stop_after_attempt, wait_exponential


class DiscordPoster:
    def __init__(self, webhook_url: str) -> None:
        if not webhook_url:
            raise ValueError("DISCORD_WEBHOOK_URL is not set")
        self.webhook_url = webhook_url

    @retry(wait=wait_exponential(multiplier=1, min=1, max=10), stop=stop_after_attempt(5))
    def send(self, content: Optional[str] = None, embeds: Optional[List[Dict[str, Any]]] = None) -> None:
        payload: Dict[str, Any] = {}
        if content:
            payload["content"] = content
        if embeds:
            payload["embeds"] = embeds
        headers = {"Content-Type": "application/json"}
        resp = requests.post(self.webhook_url, headers=headers, data=json.dumps(payload), timeout=20)
        if resp.status_code == 429:
            retry_after = resp.json().get("retry_after", 1)
            time.sleep(float(retry_after))
            raise RuntimeError("Rate limited; retrying")
        resp.raise_for_status()

