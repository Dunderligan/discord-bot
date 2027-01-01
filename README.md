# Dunderligan Discord Bot

Discord bot for the Swedish Overwatch tournament Dunderligan. It works alongside [dunderligan.se](https://dunderligan.se) and uses the website's API for season data and player check-ins.

The bot runs in Docker and is deployed via [Coolify](https://coolify.io). The project specification and decisions are in [`what.md`](what.md). Agent-specific development notes are in [`AGENTS.md`](AGENTS.md).

## Requirements

For deployment (recommended):

- A server with Coolify managing Docker.
- A Git repository containing this project.

For local development without Docker:

- Python 3.13
- The dependencies in `requirements.txt`

## Environment variables

Never commit `.env` or share its contents.

The repository `.env` is not deployed. When deploying with Coolify, add the variables under the application's **Environment Variables** tab. For local development, create a `.env` file in the repository root.

Example values:

```env
DISCORD_TOKEN=your-bot-token
DISCORD_SERVER_ID=your-discord-server-id
DUNDERLIGAN_API_ENDPOINT=https://dunderligan.se/api
DUNDERLIGAN_API_KEY=your-website-api-key
LOG_LEVEL=INFO
```

Required:

| Variable | Description |
| --- | --- |
| `DISCORD_TOKEN` | Bot token from the Discord Developer Portal. |
| `DISCORD_SERVER_ID` | Discord server ID where the bot's commands are registered. |
| `DUNDERLIGAN_API_ENDPOINT` | Website API base URL, including `/api`. Use `https://dev.dunderligan.se/api` for the test environment. |
| `DUNDERLIGAN_API_KEY` | Website API key with the privileges needed for check-ins. |

Optional:

| Variable | Description |
| --- | --- |
| `YOUTUBE_API_KEY` | Reserved for the planned YouTube integration. |
| `LOG_LEVEL` | Log level, default `INFO`. |

Docker Compose sets these automatically:

| Variable | Value |
| --- | --- |
| `DATABASE_PATH` | `/data/dunderligan.db` (inside the persistent volume). |
| `LOG_FILE` | `/data/bot.log` (inside the persistent volume; logs also go to stdout). |

Set `DATABASE_PATH` yourself only when running the Docker image without `compose.yaml`, or for local development (for example `local.db`).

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
5. Deploy the bot (see below). Slash commands are registered for `DISCORD_SERVER_ID` on startup.
6. Run the initial setup commands in Discord as a server administrator:
   - `/set_admin_role` — role allowed to use the bot's admin commands.
   - `/set_captain_role` — role given to captains at check-in.
   - `/set_observer_role` — role that can read the info categories.
   - `/set_season` — choose the current season.
   - `/setup` — create/delete season roles, categories, and channels. Run it in a persistent channel, not in a channel created by the bot.

`/setup` only deletes Discord objects recorded in the bot's database. Persistent channels are never touched.

## Deploy with Coolify

The provided `compose.yaml` is set up for Coolify's **Docker Compose** build pack. It:

- Builds `Dockerfile`.
- Passes the required environment variables from Coolify into the container.
- Sets `DATABASE_PATH=/data/dunderligan.db` and `LOG_FILE=/data/bot.log`.
- Stores `/data` in the named volume `dunderligan-data`.
- Restarts automatically unless stopped manually.
- Rotates Docker's stdout logs.

Steps:

1. In Coolify, create a new resource from the project's Git repository.
2. Choose the **Docker Compose** build pack and use `compose.yaml` from the repository root.
3. Add the required environment variables from the table above under **Environment Variables**. Add optional ones if needed.
4. Deploy. Coolify builds the image and starts the bot.
5. Open the application's **Logs** tab in Coolify to follow stdout, or inspect `/data/bot.log` in the volume.

The bot only makes outbound connections to Discord and the Dunderligan API; no inbound ports or domain need to be configured.

If you use Coolify's **Dockerfile** build pack instead of Docker Compose, you must also add persistent storage mounted at `/data` and set `DATABASE_PATH=/data/dunderligan.db` and `LOG_FILE=/data/bot.log` manually.

### Persistent data

The SQLite database lives inside the Docker volume, not inside the container filesystem:

- Database: `/data/dunderligan.db`
- Optional rotating log file: `/data/bot.log`
- Volume: `dunderligan-data`

The data survives container restarts, crashes, Coolify redeploys, image rebuilds, and compose restarts. Deleting the volume (or the Coolify resource together with its volumes) deletes the database.

The container runs as UID `10001`. If you replace the named volume with a bind mount, make sure UID `10001` can write to the mounted directory.

### Update the deployment

Push the new commit to the Git repository and trigger **Redeploy** in Coolify (or enable automatic deployment). The container is recreated with the new image and keeps the existing database volume. Database schema migrations run automatically when the bot starts.

### Stop the deployment

Use Coolify's **Stop** action. This keeps the persistent volume and database.

### Back up, restore, and move an existing database

These instructions use Docker Compose commands. For a Coolify deployment, run them from the application's Compose project directory on the server (the deployment directory Coolify shows for the application), or through the server terminal. Always stop the bot before copying the SQLite file.

#### Back up and restore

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

#### Move an existing database into Docker

A new deployment starts with an empty database. If the bot has already been used on the same Discord server without Docker, copy its database in before running any commands. Otherwise the bot doesn't know about the channels and roles it created earlier, so `/setup` creates duplicates and leaves the old ones.

Stop the old bot, then run the following from the Compose project directory, replacing `local.db` with the path to the existing database:

```sh
docker compose build
docker compose create
docker compose cp ./local.db bot:/data/dunderligan.db
docker compose run --rm --no-deps --user root bot chown app:app /data/dunderligan.db
docker compose up -d
```

Only do this with a database that belongs to the same Discord server.

### Troubleshooting

Check the bot's output in Coolify's **Logs** tab, or run `docker compose logs --tail 50 bot` from the Compose project directory. Common causes:

- `Missing required environment variable`: a value is missing in Coolify's environment variables.
- `LoginFailure`: `DISCORD_TOKEN` is wrong.
- `PrivilegedIntentsRequired`: the intents under [Discord bot setup](#discord-bot-setup) aren't enabled.

After changing environment variables in Coolify, trigger **Redeploy** so the container receives the new values. A plain restart does not reload them.

## Run with Docker Compose manually

The same `compose.yaml` can be run directly on a machine with Docker and the Docker Compose plugin, using a local `.env` file.

```sh
docker compose up -d --build
docker compose ps
docker compose logs -f bot
docker compose down
```

`docker compose down` keeps the database volume; only `docker compose down -v` removes it.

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
