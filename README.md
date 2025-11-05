**Game Deals Bot**

A small Python tool that posts current Epic Games free titles and the latest Humble Choice lineup to a Discord channel via webhook.

**Features**
- Fetches current Epic free promotions (title, window, link, image)
- Fetches current Humble Games Bundles from https://www.humblebundle.com/games
- Detects and posts current Steam sale hubs from https://store.steampowered.com/sale/
- De-duplicates posts using a local state file
- Simple CLI to run once (suitable for Task Scheduler / cron)

**Setup**
- Install Python 3.10+.
- Create and activate a virtual environment.
- Install dependencies: `pip install -r requirements.txt`.
- Create a Discord webhook in your target channel and copy its URL.
- Copy `.env.example` to `.env` and set `DISCORD_WEBHOOK_URL`.

**Run (Webhook Mode)**
- One-off run: `python main.py run-once`
- By default, state is stored in `data/state.json` to avoid duplicate posts.

**Run (Discord Bot Mode)**
- Create a Discord application and bot in the Developer Portal.
- Add the bot to your server with permissions to send messages and embed links.
- Set `DISCORD_BOT_TOKEN` in `.env`.
- Optional: set `DEALS_CHANNEL_ID` to auto-post into a specific channel and `POST_INTERVAL_MINUTES` for the schedule (default 360).
- Start the bot: `python main.py bot`
- Commands:
  - Slash: `/ping`, `/epic`, `/humble`, `/steam`, `/post`
  - Prefix: `!epic`, `!humble`, `!steam`, `!post`
  - `/humble` now shows current Humble Games Bundles (from /games)
  - `/steam` lists currently featured sale hubs on Steam
  - Use `/post` in a channel to post new items (Epic + Humble Bundles) with de-duplication to that channel.
  - For readability, Humble and Steam listings are capped to 20 items per invocation.

Required permissions for the bot role
- View Channel
- Send Messages
- Embed Links
- If using threads: Send Messages in Threads; for private threads, add the bot to the thread or give it permission to join threads.

**Scheduling (Windows Task Scheduler)**
- Action: Start a program
- Program/script: `python`
- Add arguments: `main.py run-once`
- Start in: this project folder

**Notes**
- Epic free games are fetched from Epic's public store backend endpoint. Availability varies by region; tweak `EPIC_COUNTRY`/`EPIC_LOCALE` in `.env` as needed.
- Humble Games Bundles are parsed from the /games listing; if the page structure changes, the scraper falls back to best-effort link extraction.
- Steam sales are gathered from the sale hub; if empty, we fall back to the Specials page as a generic sale indicator.
- Bot slash commands may take several minutes to propagate globally; prefix commands `!epic`/`!humble`/`!post` work immediately.
