"""Stand-ins for dunderligan.se and Discord, so that tests never touch anything real."""

import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

import discord

API_KEY = "test-key"
SEASON_ID = "season-1"


def make_roster(team_id: str, name: str | None = None) -> dict:
    return {"id": team_id, "name": name or f"Lag {team_id}", "slug": team_id}


def make_division(
    id: str = "div-1",
    name: str = "Division 1",
    slug: str = "1",
    teams: list | None = None,
) -> dict:
    rosters = []
    for team in teams or []:
        if isinstance(team, dict):
            rosters.append(team)
        elif isinstance(team, tuple):
            rosters.append(make_roster(*team))
        else:
            rosters.append(make_roster(team))
    groups = (
        [{"id": f"group-{id}", "name": "Grupp 1", "slug": "1", "rosters": rosters}]
        if rosters
        else []
    )
    return {
        "id": id,
        "name": name,
        "slug": slug,
        "groups": groups,
        "brackets": [],
    }


def make_season(
    id: str = SEASON_ID,
    name: str = "Säsong 1",
    divisions: list[dict] | None = None,
) -> dict:
    if divisions is None:
        divisions = [make_division()]
    return {
        "id": id,
        "name": name,
        "slug": "sasong-1",
        "legacyRanks": False,
        "hidden": False,
        "startedAt": "2027-03-01T00:00:00.000Z",
        "endedAt": None,
        "divisions": divisions,
    }


def make_player(battletag: str, teams: list[str], captain: bool = False) -> dict:
    return {
        "id": f"player-{battletag}",
        "battletag": battletag,
        "memberships": [
            {
                "rank": None,
                "role": "tank",
                "tier": None,
                "sr": None,
                "isCaptain": captain,
                "registeredName": None,
                "roster": {"id": team, "name": f"Lag {team}", "slug": team},
            }
            for team in teams
        ],
    }


class FakeWebsite:
    """Copies the checkin behaviour of the real website, including the redirect after a checkin."""

    def __init__(self):
        self.players: dict[str, dict] = {}
        self.checkins: dict[str, str] = {}
        self.seasons: list[dict] = [make_season()]
        self.divisions: dict[str, dict] = {"div-1": make_division()}
        self.forced_status: int | None = None
        self.raw_body: bytes | None = None
        website = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def answer(self, status: int, body=None, headers: dict | None = None):
                self.send_response(status)
                for key, value in (headers or {}).items():
                    self.send_header(key, value)
                content = website.raw_body or json.dumps(body).encode()
                self.send_header("Content-Length", str(len(content)))
                self.end_headers()
                self.wfile.write(content)

            def rejected(self) -> bool:
                if website.forced_status:
                    self.answer(website.forced_status)
                    return True
                if self.headers.get("Authorization") != f"Bearer {API_KEY}":
                    self.answer(401)
                    return True
                return False

            def do_GET(self):
                if self.rejected():
                    return
                if self.path == "/api/season":
                    self.answer(200, {"seasons": website.seasons})
                    return
                if self.path.startswith("/api/division/"):
                    division_id = self.path.split("/")[-1]
                    division = website.divisions.get(division_id)
                    if division is None:
                        self.answer(404)
                    else:
                        self.answer(200, division)
                    return
                battletag = website.checkins.get(self.path.split("/")[-1])
                if battletag is None:
                    self.answer(404)
                    return
                self.answer(200, {
                    "discordId": self.path.split("/")[-1],
                    "checkedInAt": "2027-03-01T12:00:00.000Z",
                    "player": website.players[battletag],
                })

            def do_POST(self):
                body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                if self.rejected():
                    return
                discord_id = self.path.split("/")[-1]
                battletag = next((b for b in website.players if b.lower() == body["battletag"].lower()), None)
                if battletag is None:
                    self.answer(404)
                elif discord_id in website.checkins or battletag in website.checkins.values():
                    self.answer(409)
                else:
                    website.checkins[discord_id] = battletag
                    self.answer(303, headers={"Location": self.path})

        self.server = HTTPServer(("127.0.0.1", 0), Handler)
        self.url = f"http://127.0.0.1:{self.server.server_port}/api"
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()

    def close(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join()


def forbidden() -> discord.Forbidden:
    return discord.Forbidden(Mock(status=403, reason="Forbidden"), "Missing Permissions")


def not_found() -> discord.NotFound:
    return discord.NotFound(Mock(status=404, reason="Not Found"), "Unknown Channel")


class FakeObject(SimpleNamespace):
    """Hashable by identity so fake roles can be used as dict keys in overwrites."""

    __hash__ = object.__hash__
    __eq__ = object.__eq__


class FakeGuild:
    def __init__(self):
        self.objects: dict[int, SimpleNamespace] = {}
        self.role_ids: set[int] = set()
        self.next_id = 1000
        self.default_role = FakeObject(id=0, name="@everyone", kind="role")
        self.me = FakeObject(id=999, name="DunderliganBot", kind="member")
        self.creation_log: list[str] = []

    def add(self, id: int, name: str, is_role: bool = False) -> SimpleNamespace:
        obj = FakeObject(id=id, name=name, kind="role" if is_role else "object")

        async def delete():
            self.objects.pop(id, None)
            self.role_ids.discard(id)

        async def create_text_channel(name: str, overwrites: dict):
            channel = self.add_new(name)
            channel.kind = "text_channel"
            channel.overwrites = overwrites
            channel.category = obj
            self.creation_log.append(f"text_channel:{name}")
            return channel

        async def create_voice_channel(name: str, overwrites: dict, user_limit: int = 0):
            channel = self.add_new(name)
            channel.kind = "voice_channel"
            channel.overwrites = overwrites
            channel.category = obj
            channel.user_limit = user_limit
            self.creation_log.append(f"voice_channel:{name}:{user_limit}")
            return channel

        obj.delete = AsyncMock(side_effect=delete)
        obj.create_text_channel = AsyncMock(side_effect=create_text_channel)
        obj.create_voice_channel = AsyncMock(side_effect=create_voice_channel)
        self.objects[id] = obj
        if is_role:
            self.role_ids.add(id)
        return obj

    def add_new(self, name: str, is_role: bool = False) -> SimpleNamespace:
        self.next_id += 1
        return self.add(self.next_id, name, is_role=is_role)

    async def create_category(self, name: str, overwrites: dict):
        category = self.add_new(name)
        category.kind = "category"
        category.overwrites = overwrites
        self.creation_log.append(f"category:{name}")
        return category

    async def create_role(self, name: str, hoist: bool = True, mentionable: bool = True):
        role = self.add_new(name, is_role=True)
        role.kind = "role"
        self.creation_log.append(f"role:{name}")
        return role

    def get_channel(self, id: int):
        return None if id in self.role_ids else self.objects.get(id)

    async def fetch_channel(self, id: int):
        channel = self.get_channel(id)
        if channel is None:
            raise not_found()
        return channel

    async def fetch_channels(self):
        return [
            channel
            for id in self.objects
            if (channel := self.get_channel(id)) is not None
        ]

    def get_role(self, id: int):
        return self.objects.get(id) if id in self.role_ids else None

    def names(self) -> list[str]:
        return [o.name for o in self.objects.values()]

    def by_name_and_kind(self, name: str, kind: str) -> SimpleNamespace:
        return next(
            obj
            for obj in self.objects.values()
            if obj.name == name and obj.kind == kind
        )


def make_member(id: int = 1, administrator: bool = False, role_ids: tuple[int, ...] = ()):
    return SimpleNamespace(
        id=id,
        name=f"user{id}",
        guild_permissions=SimpleNamespace(administrator=administrator),
        get_role=lambda role_id: object() if role_id in role_ids else None,
        add_roles=AsyncMock(),
        edit=AsyncMock(),
    )


class FakeInteraction:
    """Records every message, and lets a test act on views and modals like a user would."""

    def __init__(self, guild: FakeGuild, user, channel_id: int = 1):
        self.guild = guild
        self.user = user
        self.channel_id = channel_id
        self.messages: list[str] = []
        self.on_view = None
        self.modal_answers: list[str] | None = None
        self.modal_interaction: FakeInteraction | None = None
        self._response_done = False
        self.response = SimpleNamespace(
            defer=AsyncMock(side_effect=self._defer),
            send_message=AsyncMock(side_effect=self._send_message),
            send_modal=AsyncMock(side_effect=self._send_modal),
            is_done=lambda: self._response_done,
        )

    async def _defer(self, *args, **kwargs):
        self._response_done = True

    async def _send_message(self, content: str, ephemeral: bool = False):
        self._response_done = True
        self._record(content)

    async def _send_modal(self, modal):
        self._response_done = True
        if self.modal_answers is None:
            modal.stop()
            return
        self.modal_interaction = FakeInteraction(self.guild, self.user)
        answers = list(self.modal_answers)
        for item in modal.children:
            if not answers:
                break
            component = getattr(item, "component", item)
            value = answers.pop(0)
            if isinstance(component, discord.ui.Select):
                component._values = [value]
            else:
                component._value = value
        await modal.on_submit(self.modal_interaction)

    async def edit_original_response(self, content: str, view=None):
        self._record(content)
        if view is not None:
            await self.on_view(view)

    def _record(self, content: str):
        assert len(content) <= 2000, f"Message exceeds Discord's limit: {len(content)}"
        self.messages.append(content)
