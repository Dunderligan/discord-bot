"""Shared test fixtures for the offline test suite."""

import logging
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from fakes import API_KEY, SEASON_ID, FakeGuild, FakeInteraction, FakeWebsite, make_member

from backend.backend_client import Backend
from discord_wrappers import edit_guild
from discord_wrappers.discord_handler import DiscordHandler

ADMIN_ROLE = 50
CAPTAIN_ROLE = 60
OBSERVER_ROLE = 70


async def confirm(view):
    await view.confirm.callback(SimpleNamespace(response=AsyncMock()))


async def cancel(view):
    await view.cancel.callback(SimpleNamespace(response=AsyncMock()))


class BotTestCase(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        original_disable_level = logging.root.manager.disable
        logging.disable(logging.CRITICAL)
        self.addCleanup(logging.disable, original_disable_level)
        patcher = patch.object(edit_guild, "sleep", AsyncMock())
        patcher.start()
        self.addCleanup(patcher.stop)
        self.website = FakeWebsite()
        self.addCleanup(self.website.close)
        config = SimpleNamespace(
            database_path=":memory:",
            dunderligan_api_endpoint=self.website.url,
            dunderligan_api_key=API_KEY,
        )
        self.backend = Backend(config)
        self.addCleanup(self.backend.database.connection.close)
        self.backend.settings.current_season_id = SEASON_ID
        self.handler = DiscordHandler(self.backend)
        self.guild = FakeGuild()

    def rows(self, table: str) -> list:
        return self.backend.database.connection.execute(f"SELECT * FROM {table}").fetchall()


__all__ = [
    "ADMIN_ROLE",
    "CAPTAIN_ROLE",
    "BotTestCase",
    "FakeInteraction",
    "OBSERVER_ROLE",
    "SEASON_ID",
    "cancel",
    "confirm",
    "make_member",
]
