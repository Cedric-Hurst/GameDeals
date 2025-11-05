from __future__ import annotations

import argparse
from datetime import datetime
from typing import List

from src.gamedeals.config import load_settings
from src.gamedeals.epic import get_current_free_games
from src.gamedeals.humble import get_current_choice, get_game_bundles
from src.gamedeals.steam import get_current_sales
from src.gamedeals.poster import DiscordPoster
from src.gamedeals.state import load_state, save_state
from src.gamedeals.formatting import (
    format_epic_embeds,
    format_humble_embeds,
    format_humble_bundles_embeds,
    format_steam_sales_embeds,
)


def run_once() -> None:
    settings = load_settings()
    if not settings.discord_webhook_url:
        raise SystemExit("Please set DISCORD_WEBHOOK_URL in .env")
    poster = DiscordPoster(settings.discord_webhook_url)

    state = load_state()
    new_state = {
        "epic": set(state.get("epic", set())),
        "humble": set(state.get("humble", set())),
        "bundles": set(state.get("bundles", set())),
    }

    # Epic free games
    epic_games = get_current_free_games(settings.epic_locale, settings.epic_country)
    epic_new = []
    for g in epic_games:
        gid = str(g.get("id"))
        # include start date to avoid re-posting weekly
        stamp = g.get("start")
        uniq = f"{gid}:{stamp:%Y%m%d%H%M}" if stamp else gid
        if uniq not in new_state["epic"]:
            epic_new.append(g)
            new_state["epic"].add(uniq)
    if epic_new:
        embeds = format_epic_embeds(epic_new)
        # Discord caps embeds per message at 10; batch if needed
        for i in range(0, len(embeds), 10):
            poster.send(content=f"Epic Free Games Update ({datetime.utcnow():%Y-%m-%d})", embeds=embeds[i : i + 10])

    # Humble Games Bundles
    bundles = get_game_bundles()
    bundle_new = []
    for b in bundles:
        url = b.get("url") or ""
        uniq = url
        if uniq not in new_state.get("bundles", set()):
            bundle_new.append(b)
            new_state.setdefault("bundles", set()).add(uniq)
    if bundle_new:
        embeds = format_humble_bundles_embeds(bundle_new)
        for i in range(0, len(embeds), 10):
            poster.send(content="Humble Games Bundles", embeds=embeds[i : i + 10])

    # Steam Sales
    sales = get_current_sales()
    steam_new = []
    for s in sales:
        url = s.get("url") or ""
        uniq = url
        if uniq not in new_state.get("steam", set()):
            steam_new.append(s)
            new_state.setdefault("steam", set()).add(uniq)
    if steam_new:
        embeds = format_steam_sales_embeds(steam_new)
        for i in range(0, len(embeds), 10):
            poster.send(content="Steam Sales", embeds=embeds[i : i + 10])

    save_state(new_state)


def main() -> None:
    parser = argparse.ArgumentParser(description="Post game deals to Discord")
    sub = parser.add_subparsers(dest="cmd", required=False)
    sub.add_parser("run-once", help="Fetch and post new items once")
    sub.add_parser("bot", help="Run the Discord bot")

    args = parser.parse_args()
    if args.cmd == "run-once":
        run_once()
    elif args.cmd == "bot":
        # Lazy import to avoid requiring discord.py for CLI-only users
        from src.gamedeals.bot import run_bot
        run_bot()
    else:
        # Default behavior: run bot if token exists, else one-off webhook mode
        settings = load_settings()
        if settings.bot_token:
            from src.gamedeals.bot import run_bot
            run_bot()
        elif settings.discord_webhook_url:
            run_once()
        else:
            parser.print_help()
            raise SystemExit(2)


if __name__ == "__main__":
    main()
