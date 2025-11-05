from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

import requests


EPIC_API = (
    "https://store-site-backend-static.ak.epicgames.com/freeGamesPromotions"
)


def _parse_dt(s: Optional[str]) -> Optional[datetime]:
    if not s:
        return None
    try:
        return datetime.fromisoformat(s.replace("Z", "+00:00")).astimezone(timezone.utc)
    except Exception:
        return None


def _pick_image(key_images: List[Dict[str, Any]]) -> Optional[str]:
    preferred = [
        "OfferImageWide",
        "DieselStoreFrontWide",
        "VaultClosed",
        "OfferImageTall",
        "DieselStoreFrontTall",
    ]
    by_type = {img.get("type"): img.get("url") for img in key_images or []}
    for t in preferred:
        if t in by_type:
            return by_type[t]
    for img in key_images or []:
        if img.get("url"):
            return img.get("url")
    return None


def _pick_slug(el: Dict[str, Any]) -> Optional[str]:
    # Try productSlug first
    slug = el.get("productSlug")
    if slug:
        return slug.split("?")[0]
    # Fallbacks
    for ns in (el.get("catalogNs") or {}).get("mappings", []) or []:
        if ns.get("pageSlug"):
            return ns["pageSlug"]
    # Final fallback: URL slug-like fields
    for k in ("urlSlug", "url"):
        v = el.get(k)
        if v and isinstance(v, str):
            return v.split("?")[0].strip("/")
    return None


def get_current_free_games(locale: str = "en-US", country: str = "US") -> List[Dict[str, Any]]:
    params = {"locale": locale, "country": country, "allowCountries": country}
    r = requests.get(EPIC_API, params=params, timeout=20)
    r.raise_for_status()
    data = r.json()
    elements = (
        data.get("data", {})
        .get("Catalog", {})
        .get("searchStore", {})
        .get("elements", [])
    )
    out: List[Dict[str, Any]] = []
    now = datetime.now(timezone.utc)
    for el in elements:
        promos = el.get("promotions") or {}
        current = (promos.get("promotionalOffers") or [])
        offers = []
        for g in current:
            offers.extend(g.get("promotionalOffers") or [])
        zero_percent = [
            o for o in offers
            if (o.get("discountSetting") or {}).get("discountType") == "PERCENTAGE"
            and (o.get("discountSetting") or {}).get("discountPercentage") == 0
        ]
        if not zero_percent:
            # Some offers show as free via price, use that as a heuristic.
            try:
                if (el.get("price") or {}).get("totalPrice", {}).get("discountPrice", 1) != 0:
                    continue
            except Exception:
                continue
        # Determine active window
        start, end = None, None
        for o in zero_percent:
            s = _parse_dt(o.get("startDate"))
            e = _parse_dt(o.get("endDate"))
            if s and e and s <= now <= e:
                start, end = s, e
                break
            # if none are currently active, still include if discount is zero (edge cases)
            if start is None and s:
                start = s
            if end is None and e:
                end = e

        slug = _pick_slug(el)
        url = f"https://store.epicgames.com/p/{slug}" if slug else "https://store.epicgames.com/"
        out.append(
            {
                "id": el.get("id") or slug or el.get("title"),
                "title": el.get("title"),
                "start": start,
                "end": end,
                "url": url,
                "image": _pick_image(el.get("keyImages") or []),
            }
        )
    # Only keep clearly free entries and dedupe by id
    seen = set()
    deduped: List[Dict[str, Any]] = []
    for g in out:
        gid = g.get("id")
        if gid in seen:
            continue
        seen.add(gid)
        deduped.append(g)
    return deduped

