# Dunderligan Discord bot

Discord bot for the Swedish Overwatch tournament Dunderligan. It works alongside the website dunderligan.se.

Read `what.md` before planning features. It contains the full specification, decisions, and open questions.

## Rules

- Ask before starting the bot, or testing against a Discord server or website. The offline tests can be run freely.
- Never print or ask for the values of `DISCORD_TOKEN` and `DUNDERLIGAN_API_KEY` in `.env`.
- The bot may only delete Discord objects recorded in its own database. Persistent channels must never be touched.
- Store each created Discord object right after creating it, and remove its record only after it has been deleted.
- Use a separate database file for each Discord server. Otherwise `/setup` treats the other server's objects as already deleted and forgets them.
- Messages shown to users are in Swedish. Code, command descriptions, and logs are in English.
- Extend through small modules rather than growing existing ones (see SOLID in `what.md`).

## Commands

Run from the repository root:

```sh
.venv/bin/python -m unittest discover tests   # offline tests, no .env or network needed
DATABASE_PATH=test.db .venv/bin/python -u src/main.py   # start the bot (ask first)
docker compose up -d --build                  # build and start the Docker deployment
docker compose logs -f bot                    # follow logs
docker compose down                           # stop the container (keeps the database volume)
```

`DATABASE_PATH` set in the shell takes precedence over `.env`. For testing, `DUNDERLIGAN_API_ENDPOINT` should be `https://dev.dunderligan.se/api`.

Docker deployments use `compose.yaml`, which sets `DATABASE_PATH=/data/dunderligan.db` and stores `/data` in the named volume `dunderligan-data`. The database persists across container restarts and recreation as long as the volume is not removed with `docker compose down -v`. The container runs as UID `10001`; if using a bind mount instead of the named volume, make sure that UID can write to it. Files copied in with `docker compose cp` are owned by root and must be given to `app:app`, see `README.md`.

## Structure

- `src/main.py`: entry point, connects the parts below.
- `src/config.py`, `messages.py`, `logging_config.py`: environment configuration, Swedish user-facing messages, and logging setup.
- `src/models.py`, `battletag.py`, `checkin_workflow.py`: API models and Discord-independent use cases.
- `src/discord_wrappers/bot.py`: starts the Discord bot.
- `src/discord_wrappers/commands/`: slash command definitions, which only forward to `DiscordHandler`.
- `src/discord_wrappers/discord_handler.py`: thin facade forwarding to the feature handlers.
- `src/discord_wrappers/handlers/`: one handler per feature (`checkin.py`, `setup.py`, `settings.py`).
- `src/discord_wrappers/edit_guild.py`, `object_registry.py`: creates, edits, and deletes Discord objects, and records each creation immediately.
- `src/discord_wrappers/modals.py`, `views.py`, `overrides.py`: prompts, buttons/menus, and permission overwrites.
- `src/backend/backend_client.py`: `Backend`, the only way for the Discord code to reach the database and API. Internals are split into `checkins.py`, `created_objects.py`, and `settings.py`.
- `src/backend/database.py`, `database_models.py`: storage of created objects, checkins, and settings.
- `src/backend/dunderligan_api.py`, `network.py`: website API.
- `docs/legacy/cogs/`: old code that can't be imported. Kept as reference: `_setup.py` describes the channel layout, `_youtube_integration.py` the notifications.
- `tests/fakes.py`, `support.py`: fake website and Discord objects, and the shared test fixture.

## Good to know

- API docs: https://github.com/Dunderligan/web/blob/master/docs/api.md
- API calls are blocking, so call them with `asyncio.to_thread`. Database calls must stay on the main thread.
- `GET /season` doesn't include teams. Use `GET /division/[id]`.
- Checkin finds team roles by roster ID, so store them with `store_created_object(role.id, DiscordObjectType.ROLE, season.id, division.id, roster.id)`.
- A 409 at checkin means that either the Discord user or the battletag is already checked in. `Backend.checkin_player` handles both.
- Checkins can't be deleted through the API.
- Interaction replies can only be edited for 15 minutes.
- Bots can't rename the server owner.
- Logs go to stdout. Set `LOG_LEVEL` (default `INFO`) and optionally `LOG_FILE` to also write rotating logs to a file.

## Lessons for agents

### Dunderligan API

- The API uses camelCase JSON keys (`isCaptain`, `registeredName`, `checkedInAt`, `startedAt`); `models.py` maps them to snake_case dataclass fields.
- `GET /season` returns season/division summaries without team rosters. Fetch `GET /division/[id]` for each division to get groups and rosters. Plan for that extra request before deleting or creating anything.
- Check-in success can be a `303` redirect; `requests` follows it. A `409` is ambiguous: either this Discord user is already checked in or the battletag belongs to another Discord user. `Backend.checkin_player` re-fetches the user's check-in to tell them apart.
- API requests are blocking `requests` calls with a 15-second timeout. Always run them through `asyncio.to_thread`; keep database calls on the main thread.
- Keep the API key secret and never log request headers or `.env` values.

### Discord / discord.py

- Respond to every interaction within 3 seconds. Defer slash commands and admin commands immediately, then edit the deferred response. Component interactions need their own acknowledgement (`edit_message(...)` or `defer()`); don't leave them pending while the original command handler edits the message.
- Modals have a separate submit interaction. Acknowledge the modal submission before doing slow work, then edit the modal interaction's original response.
- `Interaction.created_at` comes from the interaction snowflake timestamp, so subtracting it from local wall-clock time can show bogus latency if the host clock differs. Use `bot.latency` for ping.
- Permission overwrites apply to roles and members. Do not add the configured admin role to channel overwrites: server administrators already have access, and assigning overwrites to an admin role can fail. Explicitly add the bot member (`guild.me`) with `view_channel`/`manage_channels` on private channels, otherwise denying `@everyone` can hide the channel from the bot itself.
- Deleting a hidden channel can return `403 Missing Access`. If deletion is forbidden, grant the bot member access via `set_permissions` and retry before giving up.
- `READ_PERMS` deliberately leaves `send_messages` neutral instead of explicitly denying it, so `@everyone`'s deny still applies while a separate captain role can explicitly allow writing in `rapportera-bans`.
- Channel names have different rules/components: text channels are normalized to lowercase with hyphens, while voice channels keep the full team name including spaces and capitalization. Both have a 100-character limit.
- `guild.get_channel()` only sees cached channels; for old or hidden channels fall back to `fetch_channel()`/`fetch_channels()`. Roles are in the cache via `guild.get_role()`.
- `Role.is_assignable()` and `role.is_default()` are useful guards; bots cannot rename the server owner. Role/channel creation requires proper bot permissions and should apply a small rate-limit delay between calls.
- Use `interaction.response.is_done()` before choosing between an initial response and a follow-up/edit in the global tree error handler.

### Libraries, storage, and tests

- The bot is configured with `python-dotenv`; `DATABASE_PATH`, `LOG_LEVEL`, and `LOG_FILE` can come from the shell or `.env`, with the shell winning.
- SQLite schema migration from the old `created_object.type_id` schema is automatic in `Database._migrate_created_objects()`. Keep the repository DB layer as the only storage path and preserve the `CreatedObject` metadata (season/division/team) needed for lookups.
- Use `DiscordObjectRegistry` for all setup-created objects. It records objects immediately and deletes them if recording fails; never create objects without recording them.
- Logging uses stdlib `logging`: stdout by default, plus optional rotating file logging. Use module loggers, never `print`, and keep user messages in `messages.py` in Swedish while logs/code stay in English.
- Offline tests use only local fakes: `FakeWebsite` emulates auth, redirects, and errors; `FakeGuild` uses hashable `FakeObject` roles (roles are dict keys in overwrites); `FakeInteraction` tracks response state and modal answers; `edit_guild.sleep` is patched. Add tests for permission overwrites and hidden-object cleanup when changing setup.
- Avoid relying on real Discord/server/API behavior in tests; run `.venv/bin/python -m unittest discover tests` freely, and only test against live Discord/API after asking.

## Status (2027-01-01)

Update this section when something important changes.

- Done: checkin, admin-only `/setup` with confirmation, and the `/set_*` commands. `/setup` creates team roles first, then all three categories per division (info, clubhouse, voice channels) with permission overwrites for observers, captains, and teams. Admins are not given channel overwrites; they see private channels through Discord administrator permissions.
- Live testing: simple admin-user check-in and setup testing passed on the test server. Still worth manually checking non-admin check-in, successful captain rename, and team/observer/captain permission visibility as changes are made.
- Refactored (2027-01-01): split handlers/services and commands, centralized messages, simplified the database schema (with automatic migration), and consolidated modals and Discord object creation.
- Done: proper logging via `src/logging_config.py` (`LOG_LEVEL` and optional `LOG_FILE` environment variables).
- Done: Docker deployment (`Dockerfile`, `.dockerignore`, `compose.yaml`) with a persistent SQLite volume at `/data/dunderligan.db` and optional rotating file logs at `/data/bot.log`. The image was built and its persistence tested with Podman, without starting the bot. `compose.yaml` has not been run, and nothing is tested on the deployment server.
- Later: match-booking, rescheduling, result reporting, then YouTube and Twitch notifications.
