# Dunderligan Discord Bot

Discord bot for the Swedish Overwatch tournament Dunderligan. It works alongside [dunderligan.se](https://dunderligan.se) and uses the website's API for season data and player check-ins.

The project specification and decisions are in [`what.md`](what.md). Agent-specific development notes are in [`AGENTS.md`](AGENTS.md).

## Requirements

For Docker deployment (recommended):

- Docker Engine with the Docker Compose plugin (`docker compose version`).

For local development without Docker:

- Python 3.13
- The dependencies in `requirements.txt`

## Environment variables

Create a `.env` file in the repository root. Never commit it or share its contents.

```env
DISCORD_TOKEN=your-bot-token
DISCORD_SERVER_ID=your-discord-server-id
DUNDERLIGAN_API_ENDPOINT=https://dunderligan.se/api
DUNDERLIGAN_API_KEY=your-website-api-key
DATABASE_PATH=local.db
LOG_LEVEL=INFO
LOG_FILE=logs/bot.log
```

Required:

| Variable | Description |
| --- | --- |
| `DISCORD_TOKEN` | Bot token from the Discord Developer Portal. |
| `DISCORD_SERVER_ID` | Discord server ID where the bot's commands are registered. |
| `DUNDERLIGAN_API_ENDPOINT` | Website API base URL, including `/api`. Use `https://dev.dunderligan.se/api` for the test environment. |
| `DUNDERLIGAN_API_KEY` | Website API key with the privileges needed for check-ins. |
| `DATABASE_PATH` | Path to the SQLite database. Docker Compose sets this to `/data/dunderligan.db`. |

Optional:

| Variable | Description |
| --- | --- |
| `YOUTUBE_API_KEY` | Reserved for the planned YouTube integration. |
| `LOG_LEVEL` | Log level, default `INFO`. |
| `LOG_FILE` | Optional log file path. Logs always go to stdout as well. Docker Compose sets this to `/data/bot.log`. |

Use a **separate database per Discord server**. Do not share one database file between deployments for different servers.

## Discord bot setup

1. Create an application and bot in the [Discord Developer Portal](https://discord.com/developers/applications).
2. Copy the bot token into `DISCORD_TOKEN`.
3. Under the bot's settings, enable the privileged **Message Content** and **Server Members** intents.
4. Invite the bot to the server with the `bot` and `applications.commands` scopes. Give it at least these permissions:
   - View Channels
   - Manage Channels
   - Manage Roles
   - Manage Nicknames
   - Send Messages
   - Read Message History
   - Connect
   - Speak

   Make sure the bot's role is higher than the team, captain, and observer roles it needs to create or assign. The bot cannot rename the server owner.
5. Start the bot (see below). Slash commands are registered for `DISCORD_SERVER_ID` on startup.
6. Run the initial setup commands in Discord as a server administrator:
   - `/set_admin_role` — role allowed to use the bot's admin commands.
   - `/set_captain_role` — role given to captains at check-in.
   - `/set_observer_role` — role that can read the info categories.
   - `/set_season` — choose the current season.
   - `/setup` — create/delete season roles, categories, and channels. Run it in a persistent channel, not in a channel created by the bot.

`/setup` only deletes Discord objects recorded in the bot's database. Persistent channels are never touched.

## Deploy with Docker

Docker Compose is the recommended deployment method. The provided `compose.yaml`:

- Builds `Dockerfile`.
- Reads configuration from `.env`.
- Forces `DATABASE_PATH=/data/dunderligan.db` and `LOG_FILE=/data/bot.log`.
- Stores `/data` in the named volume `dunderligan-data`.
- Restarts automatically unless stopped manually.
- Rotates Docker's stdout logs.

From the repository root:

```sh
docker compose up -d --build
```

Check that it is running:

```sh
docker compose ps
docker compose logs -f bot
```

The bot only makes outbound connections to Discord and the Dunderligan API; no inbound ports need to be opened.

### Persistent data

The SQLite database lives inside the Docker volume, not inside the container filesystem:

- Database: `/data/dunderligan.db`
- Optional rotating log file: `/data/bot.log`
- Volume: `dunderligan-data`

The data survives container restarts, crashes, image rebuilds, and `docker compose down`. Only `docker compose down -v` (or manually removing the volume) deletes it.

The container runs as UID `10001`. If you replace the named volume with a bind mount, make sure UID `10001` can write to the mounted directory.

### Update the deployment

```sh
git pull
docker compose up -d --build
```

Compose recreates the container with the new image and keeps the existing database volume. Database schema migrations run automatically when the bot starts.

### Stop the deployment

```sh
docker compose down
```

This stops and removes the container but keeps the database volume.

### Back up and restore the database

Stop the bot first so the SQLite file is consistent:

```sh
docker compose stop bot
docker compose cp bot:/data/dunderligan.db ./dunderligan-backup.db
docker compose start bot
```

To restore, stop the bot, copy the backup back into the volume, make the bot's user its owner, and start the bot again:

```sh
docker compose stop bot
docker compose cp ./dunderligan-backup.db bot:/data/dunderligan.db
docker compose run --rm --no-deps --user root bot chown app:app /data/dunderligan.db
docker compose start bot
```

Don't skip the `chown` step. Copied files are owned by root, and the bot then fails with `attempt to write a readonly database`.

### Move an existing database into Docker

A new deployment starts with an empty database. If the bot has already been used on the same Discord server without Docker, copy its database in before running any commands. Otherwise the bot doesn't know about the channels and roles it created earlier, so `/setup` creates duplicates and leaves the old ones.

Stop the old bot, then run the following, replacing `local.db` with the path to the existing database:

```sh
docker compose build
docker compose create
docker compose cp ./local.db bot:/data/dunderligan.db
docker compose run --rm --no-deps --user root bot chown app:app /data/dunderligan.db
docker compose up -d
```

Only do this with a database that belongs to the same Discord server.

### Troubleshooting

If `docker compose ps` shows that the bot keeps restarting, check the error with `docker compose logs --tail 50 bot`. Common causes:

- `Missing required environment variable`: a value is missing in `.env`.
- `LoginFailure`: `DISCORD_TOKEN` is wrong.
- `PrivilegedIntentsRequired`: the intents under [Discord bot setup](#discord-bot-setup) aren't enabled.

After changing `.env`, run `docker compose up -d` to apply it. `docker compose restart` doesn't reload `.env`.

## Run locally without Docker

```sh
python3.13 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python -u src/main.py
```

Make sure `DATABASE_PATH` in `.env` points somewhere persistent for the machine. Database schema migrations run automatically.

## Tests

Offline tests do not require `.env`, network access, or a running bot:

```sh
.venv/bin/python -m unittest discover tests
```
