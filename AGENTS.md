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
```

`DATABASE_PATH` set in the shell takes precedence over `.env`. For testing, `DUNDERLIGAN_API_ENDPOINT` should be `https://dev.dunderligan.se/api`.

## Structure

- `src/main.py`: entry point, connects the parts below.
- `src/config.py`, `messages.py`: environment configuration and all Swedish user-facing messages.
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

## Status (2026-12-31)

Update this section when something important changes.

- Done: checkin, admin-only `/setup` with confirmation, and the `/set_*` commands. Tested on the test server, except `/set_observer_role`, `/setup` as a non-admin, and a successful captain rename.
- Refactored (2027-01-01): split handlers/services and commands, centralized messages, simplified the database schema (with automatic migration), and consolidated modals and Discord object creation.
- In progress, by the user: the rest of `/setup`. It only creates the info category of the first division, without permissions or team roles. `overrides.py` contains the permission overwrite helpers for this.
- Next: proper logging instead of `print`, and a working Docker image (`Dockerfile` starts `src/bot.py`, which doesn't exist, and the database needs persistent storage).
- Later: match-booking, rescheduling, result reporting, then YouTube and Twitch notifications.
