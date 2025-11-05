from __future__ import annotations

import asyncio
import re
from datetime import datetime
from typing import List

import discord
from discord.ext import commands, tasks

from .config import load_settings
from .epic import get_current_free_games
from .humble import get_current_choice, get_game_bundles
from .state import load_state, save_state
from .formatting import format_epic_embeds, format_humble_embeds
from .steam import get_current_sales


def _build_discord_embeds(embed_dicts: List[dict]) -> List[discord.Embed]:
    embeds: List[discord.Embed] = []
    for e in embed_dicts:
        color_val = e.get("color") or 0x2f3136
        embed = discord.Embed(
            title=e.get("title"),
            url=e.get("url"),
            description=e.get("description"),
            color=discord.Color(color_val),
        )
        thumb = e.get("thumbnail") or {}
        if isinstance(thumb, dict) and thumb.get("url"):
            embed.set_thumbnail(url=thumb.get("url"))
        embeds.append(embed)
    return embeds


class DealsBot(commands.Bot):
    def __init__(self) -> None:
        intents = discord.Intents.default()
        super().__init__(command_prefix="!", intents=intents)
        self.settings = load_settings()
        self.auto_post_task = self._auto_post_loop

    async def setup_hook(self) -> None:
        # Register slash commands
        @self.tree.command(name="ping", description="Check if the bot is alive")
        async def ping_cmd(interaction: discord.Interaction):
            await interaction.response.send_message("Pong!", ephemeral=True)

        @self.tree.command(name="epic", description="Show current Epic free games")
        async def epic_cmd(interaction: discord.Interaction):
            await interaction.response.defer(thinking=True)
            games = get_current_free_games(self.settings.epic_locale, self.settings.epic_country)
            embeds = _build_discord_embeds(format_epic_embeds(games))
            if not embeds:
                await interaction.followup.send("No current Epic free games found.")
                return
            # Batch sends for >10 embeds
            for i in range(0, len(embeds), 10):
                await interaction.followup.send(
                    content=f"Epic Free Games Update ({datetime.utcnow():%Y-%m-%d})",
                    embeds=embeds[i : i + 10],
                )

        @self.tree.command(name="humble", description="Show current Humble games bundles")
        async def humble_cmd(interaction: discord.Interaction):
            await interaction.response.defer(thinking=True)
            bundles = get_game_bundles()
            from .formatting import format_humble_bundles_embeds

            embeds = _build_discord_embeds(format_humble_bundles_embeds(bundles))
            for i in range(0, len(embeds), 10):
                await interaction.followup.send(content="Humble Games Bundles", embeds=embeds[i : i + 10])

        @self.tree.command(name="steam", description="Show current Steam sale hubs")
        async def steam_cmd(interaction: discord.Interaction):
            await interaction.response.defer(thinking=True)
            sales = get_current_sales()
            from .formatting import format_steam_sales_embeds

            embeds = _build_discord_embeds(format_steam_sales_embeds(sales))
            for i in range(0, len(embeds), 10):
                await interaction.followup.send(content="Steam Sales", embeds=embeds[i : i + 10])

        @self.tree.command(name="post", description="Post new deals here with de-duplication")
        async def post_cmd(interaction: discord.Interaction):
            await interaction.response.defer(thinking=True)
            channel = interaction.channel
            if channel is None or not isinstance(channel, (discord.TextChannel, discord.Thread)):
                await interaction.followup.send("Unsupported channel type. Use a text channel or thread.", ephemeral=True)
                return
            # Ensure bot has permission to send
            me = interaction.guild.me if interaction.guild else None
            if me is None:
                await interaction.followup.send("Cannot resolve guild member for permission check.", ephemeral=True)
                return
            perms = channel.permissions_for(me)
            needed = ["view_channel", "send_messages", "embed_links"]
            missing = [p for p in needed if not getattr(perms, p, False)]
            if isinstance(channel, discord.Thread) and not getattr(perms, "send_messages_in_threads", False):
                missing.append("send_messages_in_threads")
            if missing:
                await interaction.followup.send(
                    f"Missing permissions in this channel: {', '.join(missing)}.",
                    ephemeral=True,
                )
                return
            # Join thread if necessary
            if isinstance(channel, discord.Thread) and not channel.me:
                try:
                    await channel.join()
                except Exception:
                    pass
            try:
                count = await self._post_new_to_channel(channel)
                await interaction.followup.send(f"Posted {count} message(s).")
            except discord.Forbidden:
                await interaction.followup.send("Missing access to send messages here.", ephemeral=True)
            except Exception as e:
                await interaction.followup.send(f"Failed to post: {e}", ephemeral=True)

        # Also add quick prefix commands for immediate testing
        @self.command(name="epic")
        async def epic_prefix(ctx: commands.Context):
            games = get_current_free_games(self.settings.epic_locale, self.settings.epic_country)
            embeds = _build_discord_embeds(format_epic_embeds(games))
            if not embeds:
                await ctx.send("No current Epic free games found.")
                return
            for i in range(0, len(embeds), 10):
                await ctx.send(content=f"Epic Free Games Update ({datetime.utcnow():%Y-%m-%d})", embeds=embeds[i : i + 10])

        @self.command(name="humble")
        async def humble_prefix(ctx: commands.Context):
            bundles = get_game_bundles()
            from .formatting import format_humble_bundles_embeds

            embeds = _build_discord_embeds(format_humble_bundles_embeds(bundles))
            for i in range(0, len(embeds), 10):
                await ctx.send(content="Humble Games Bundles", embeds=embeds[i : i + 10])

        @self.command(name="steam")
        async def steam_prefix(ctx: commands.Context):
            sales = get_current_sales()
            from .formatting import format_steam_sales_embeds

            embeds = _build_discord_embeds(format_steam_sales_embeds(sales))
            for i in range(0, len(embeds), 10):
                await ctx.send(content="Steam Sales", embeds=embeds[i : i + 10])

        @self.command(name="post")
        async def post_prefix(ctx: commands.Context):
            channel = ctx.channel
            if not isinstance(channel, (discord.TextChannel, discord.Thread)):
                await ctx.send("Unsupported channel type. Use a text channel or thread.")
                return
            me = ctx.guild.me if ctx.guild else None
            if me is None:
                await ctx.send("Cannot resolve guild member for permission check.")
                return
            perms = channel.permissions_for(me)
            if isinstance(channel, discord.Thread) and not channel.me:
                try:
                    await channel.join()
                except Exception:
                    pass
            needed = ["view_channel", "send_messages", "embed_links"]
            missing = [p for p in needed if not getattr(perms, p, False)]
            if isinstance(channel, discord.Thread) and not getattr(perms, "send_messages_in_threads", False):
                missing.append("send_messages_in_threads")
            if missing:
                await ctx.send(f"Missing permissions: {', '.join(missing)}")
                return
            try:
                count = await self._post_new_to_channel(channel)
                await ctx.send(f"Posted {count} message(s).")
            except discord.Forbidden:
                await ctx.send("Missing access to send messages here.")
            except Exception as e:
                await ctx.send(f"Failed to post: {e}")

        # Start background task after bot is ready
        if self.settings.deals_channel_id:
            self._auto_post_loop.change_interval(minutes=max(1, self.settings.post_interval_minutes))
            self._auto_post_loop.start()

    async def on_ready(self):
        try:
            await self.tree.sync()
        except Exception:
            pass
        print(f"Logged in as {self.user} (ID: {self.user.id})")

    async def _post_new_to_channel(self, channel: discord.abc.Messageable) -> int:
        state = load_state()
        new_state = {
            "epic": set(state.get("epic", set())),
            "humble": set(state.get("humble", set())),
            "bundles": set(state.get("bundles", set())),
        }
        messages_sent = 0

        # Epic
        epic_games = get_current_free_games(self.settings.epic_locale, self.settings.epic_country)
        epic_new = []
        for g in epic_games:
            gid = str(g.get("id"))
            stamp = g.get("start")
            uniq = f"{gid}:{stamp:%Y%m%d%H%M}" if stamp else gid
            if uniq not in new_state["epic"]:
                epic_new.append(g)
                new_state["epic"].add(uniq)
        if epic_new:
            embeds = _build_discord_embeds(format_epic_embeds(epic_new))
            for i in range(0, len(embeds), 10):
                await channel.send(content=f"Epic Free Games Update ({datetime.utcnow():%Y-%m-%d})", embeds=embeds[i : i + 10])
                messages_sent += 1

        # Humble Games Bundles (dedupe by bundle slug)
        bundles = get_game_bundles()
        from .formatting import format_humble_bundles_embeds
        bundle_new = []
        for b in bundles:
            url = b.get("url") or ""
            m = re.search(r"/bundle/([^/?#]+)", url)
            uniq = m.group(1) if m else url
            if uniq and uniq not in new_state["bundles"]:
                bundle_new.append(b)
                new_state["bundles"].add(uniq)
        if bundle_new:
            embeds = _build_discord_embeds(format_humble_bundles_embeds(bundle_new))
            for i in range(0, len(embeds), 10):
                await channel.send(content="Humble Games Bundles", embeds=embeds[i : i + 10])
                messages_sent += 1

        # Steam Sales (dedupe by sale slug)
        sales = get_current_sales()
        from .formatting import format_steam_sales_embeds
        steam_new = []
        for s in sales:
            url = s.get("url") or ""
            m = re.search(r"/sale/([^/?#]+)", url)
            uniq = m.group(1) if m else url
            if uniq and uniq not in new_state["steam"]:
                steam_new.append(s)
                new_state["steam"].add(uniq)
        if steam_new:
            embeds = _build_discord_embeds(format_steam_sales_embeds(steam_new))
            for i in range(0, len(embeds), 10):
                await channel.send(content="Steam Sales", embeds=embeds[i : i + 10])
                messages_sent += 1

        save_state(new_state)
        return messages_sent

    @tasks.loop(minutes=360)
    async def _auto_post_loop(self):
        await self.wait_until_ready()
        if not self.settings.deals_channel_id:
            return
        channel = self.get_channel(self.settings.deals_channel_id)
        if channel is None:
            return
        # Join thread if needed
        if isinstance(channel, discord.Thread) and not channel.me:
            try:
                await channel.join()
            except Exception:
                pass
        try:
            await self._post_new_to_channel(channel)
        except Exception as e:
            print(f"Auto-post failed: {e}")


def run_bot() -> None:
    settings = load_settings()
    if not settings.bot_token:
        raise SystemExit("Please set DISCORD_BOT_TOKEN in .env")
    bot = DealsBot()
    bot.run(settings.bot_token)
