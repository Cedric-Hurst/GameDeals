from __future__ import annotations

from typing import List

MAX_ITEMS = 20


def format_epic_embeds(games: List[dict]) -> List[dict]:
    embeds = []
    for g in games:
        title = g.get("title") or "Epic Free Game"
        start = g.get("start")
        end = g.get("end")
        window = None
        if start and end:
            window = f"Free: {start:%Y-%m-%d %H:%M} UTC → {end:%Y-%m-%d %H:%M} UTC"
        elif end:
            window = f"Free until: {end:%Y-%m-%d %H:%M} UTC"
        embed = {
            "title": title,
            "url": g.get("url"),
            "description": window or "Currently free on Epic",
            "thumbnail": {"url": g.get("image")} if g.get("image") else None,
            "color": 0x00AAFF,
        }
        embed = {k: v for k, v in embed.items() if v is not None}
        embeds.append(embed)
    return embeds


def format_humble_embeds(lineup) -> List[dict]:
    title = getattr(lineup, "month_label", None) or "Humble Choice"
    games = getattr(lineup, "games", []) or []
    if not games:
        return [
            {
                "title": title,
                "url": "https://www.humblebundle.com/membership",
                "description": "View the current lineup on Humble",
                "color": 0x2ecc71,
            }
        ]
    lines = []
    for g in games:
        t = g.get("title") or "Game"
        u = g.get("url") or ""
        if u:
            lines.append(f"• [{t}]({u})")
        else:
            lines.append(f"• {t}")
    desc = "\n".join(lines[:25])
    return [
        {
            "title": title,
            "url": "https://www.humblebundle.com/membership",
            "description": desc,
            "color": 0x2ecc71,
        }
    ]


def format_humble_bundles_embeds(bundles: List[dict]) -> List[dict]:
    if not bundles:
        return [
            {
                "title": "Humble Games Bundles",
                "url": "https://www.humblebundle.com/games",
                "description": "No bundles found right now.",
                "color": 0xf39c12,
            }
        ]
    embeds: List[dict] = []
    for b in bundles[:MAX_ITEMS]:
        t = b.get("title") or "Bundle"
        u = b.get("url") or "https://www.humblebundle.com/games"
        img = b.get("image")
        e = {
            "title": t,
            "url": u,
            "color": 0xf39c12,
        }
        if img:
            e["thumbnail"] = {"url": img}
        embeds.append(e)
    return embeds


def format_steam_sales_embeds(sales: List[dict]) -> List[dict]:
    if not sales:
        return [
            {
                "title": "Steam Sales",
                "url": "https://store.steampowered.com/sale/",
                "description": "No active sale hubs found.",
                "color": 0x66c0f4,
            }
        ]
    embeds: List[dict] = []
    for s in sales[:MAX_ITEMS]:
        t = s.get("title") or "Steam Sale"
        u = s.get("url") or "https://store.steampowered.com/sale/"
        embeds.append({
            "title": t,
            "url": u,
            "color": 0x66c0f4,
        })
    return embeds
