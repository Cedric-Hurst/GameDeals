from __future__ import annotations

import json
import re
from dataclasses import dataclass
from typing import Any, Dict, List, Optional

import requests


HUMBLE_MEMBERSHIP = "https://www.humblebundle.com/membership"
HUMBLE_GAMES = "https://www.humblebundle.com/games"


@dataclass
class ChoiceLineup:
    month_label: Optional[str]
    games: List[Dict[str, Any]]


def _extract_initial_state(html: str) -> Optional[Dict[str, Any]]:
    # Try common patterns Humble uses to embed initial JSON state.
    patterns = [
        r"window\.__INITIAL_STATE__\s*=\s*(\{.*?\})\s*;\s*</script>",
        r"window\.__NUXT__\s*=\s*(\{.*?\})\s*;\s*</script>",
    ]
    for pat in patterns:
        m = re.search(pat, html, re.DOTALL)
        if m:
            blob = m.group(1)
            try:
                return json.loads(blob)
            except Exception:
                # Try to relax JSON by trimming trailing script closing if captured
                try:
                    cleaned = blob.rsplit("</", 1)[0]
                    return json.loads(cleaned)
                except Exception:
                    pass
    return None


def get_current_choice() -> ChoiceLineup:
    r = requests.get(HUMBLE_MEMBERSHIP, timeout=25)
    r.raise_for_status()
    html = r.text

    state = _extract_initial_state(html)
    games: List[Dict[str, Any]] = []
    month_label: Optional[str] = None

    # Best-effort parse: search for likely containers of choice data.
    # The structure changes occasionally; this is resilient to some changes.
    candidates: List[Any] = []
    if state:
        candidates.append(state)
        # Some apps put data under a "state" or "data" node
        for k in ("state", "data", "payload", "content"):
            v = state.get(k)
            if isinstance(v, dict):
                candidates.append(v)

    # Look for keys that typically describe the lineup
    keys_of_interest = {"choice", "membership", "lineup", "games", "tiles", "current"}

    def collect_games(obj: Any) -> None:
        nonlocal games, month_label
        if isinstance(obj, dict):
            keyset = set(obj.keys())
            if ("title" in keyset and ("cta" in keyset or "price" in keyset)) or (
                "contentType" in keyset and obj.get("contentType") == "game"
            ):
                title = obj.get("title") or obj.get("name")
                image = obj.get("image") or obj.get("logo") or obj.get("img")
                url = obj.get("url") or obj.get("href")
                if title:
                    games.append({"title": str(title), "image": image, "url": url})
            # Capture month label if present
            for label_key in ("month", "monthLabel", "displayMonth", "headline", "title"):
                if month_label:
                    break
                val = obj.get(label_key)
                if val and isinstance(val, str) and any(x in val.lower() for x in ["choice", "humble", "month", "lineup"]):
                    month_label = val
            # Recurse into nested dicts/lists when suspicious keys appear
            if keys_of_interest & keyset:
                for v in obj.values():
                    collect_games(v)
        elif isinstance(obj, list):
            for it in obj:
                collect_games(it)

    for c in candidates:
        collect_games(c)

    # Fallback: very rough scrape of anchor tags that look like product tiles
    if not games:
        for m in re.finditer(r'<a[^>]+href="([^"]+)"[^>]*>(.*?)</a>', html, re.DOTALL | re.IGNORECASE):
            href, inner = m.group(1), m.group(2)
            if "/membership" in href:
                continue
            text = re.sub(r"<[^>]+>", " ", inner)
            text = re.sub(r"\s+", " ", text).strip()
            if text and any(k in text.lower() for k in ["humble", "choice", "bundle", "game"]):
                games.append({"title": text, "url": href, "image": None})

    return ChoiceLineup(month_label=month_label, games=games)


def get_game_bundles(url: str = HUMBLE_GAMES) -> List[Dict[str, Any]]:
    r = requests.get(url, timeout=25)
    r.raise_for_status()
    html = r.text

    bundles: List[Dict[str, Any]] = []
    seen = set()

    # Try BeautifulSoup if available for robust parsing
    soup = None
    try:
        from bs4 import BeautifulSoup  # type: ignore

        soup = BeautifulSoup(html, "html.parser")
    except Exception:
        soup = None

    if soup is not None:
        for a in soup.select('a[href^="/bundle/"]'):
            href = a.get("href")
            if not href or href in seen:
                continue
            seen.add(href)
            title = a.get("aria-label") or a.get_text(strip=True)
            img = a.find("img")
            img_url = None
            if img:
                img_url = img.get("data-src") or img.get("src")
            if not title:
                tnode = a.find(class_=re.compile(r"title|heading|name", re.I))
                if tnode:
                    title = tnode.get_text(strip=True)
            full_url = href if href.startswith("http") else f"https://www.humblebundle.com{href}"
            if "/bundle/" in full_url:
                bundles.append({"title": title or "Humble Bundle", "url": full_url, "image": img_url})

    # Regex fallback or supplement
    if not bundles:
        for m in re.finditer(r'<a[^>]+href=\"(/bundle/[^\"]+)\"[^>]*>(.*?)</a>', html, re.DOTALL | re.IGNORECASE):
            href, inner = m.group(1), m.group(2)
            text = re.sub(r"<[^>]+>", " ", inner)
            text = re.sub(r"\s+", " ", text).strip()
            full_url = f"https://www.humblebundle.com{href}"
            bundles.append({"title": text or "Humble Bundle", "url": full_url, "image": None})

    deduped: List[Dict[str, Any]] = []
    seen_urls = set()
    for b in bundles:
        u = b.get("url")
        if not u or u in seen_urls:
            continue
        seen_urls.add(u)
        deduped.append(b)
    return deduped
