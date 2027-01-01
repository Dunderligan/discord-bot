import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock, patch

import discord

from fakes import FakeInteraction, make_member, make_season
from support import ADMIN_ROLE, BotTestCase

import messages
from discord_wrappers.bot import Bot


class SettingsTest(BotTestCase):
    def make_role(self, default: bool = False, assignable: bool = True):
        return Mock(id=77, mention="<@&77>", is_default=lambda: default, is_assignable=lambda: assignable)

    async def test_set_season(self):
        self.website.seasons = [make_season(f"s{i}", f"Säsong {i}") for i in range(30)]

        async def pick(view):
            self.assertEqual(len(view.select.options), 25)
            self.assertEqual(view.select.options[0].value, "s29")
            with patch.object(type(view.select), "values", ["s28"]):
                await view.select.callback(SimpleNamespace(response=AsyncMock()))

        interaction = FakeInteraction(self.guild, make_member(administrator=True))
        interaction.on_view = pick
        await self.handler.set_season(interaction)
        self.assertEqual(self.backend.settings.current_season_id, "s28")
        self.assertIn("Säsong 28", interaction.messages[-1])

    async def test_admin_role_requires_administrator(self):
        self.backend.settings.admin_role_id = ADMIN_ROLE
        bot_admin = FakeInteraction(self.guild, make_member(role_ids=(ADMIN_ROLE,)))
        await self.handler.set_admin_role(bot_admin, self.make_role())
        administrator = FakeInteraction(self.guild, make_member(administrator=True))
        await self.handler.set_admin_role(administrator, self.make_role(default=True))
        self.assertEqual(self.backend.settings.admin_role_id, ADMIN_ROLE)
        await self.handler.set_admin_role(administrator, self.make_role())
        self.assertEqual(self.backend.settings.admin_role_id, 77)

    async def test_captain_role(self):
        member = FakeInteraction(self.guild, make_member())
        await self.handler.set_captain_role(member, self.make_role())
        administrator = FakeInteraction(self.guild, make_member(administrator=True))
        await self.handler.set_captain_role(administrator, self.make_role(assignable=False))
        self.assertIsNone(self.backend.settings.captain_role_id)
        await self.handler.set_captain_role(administrator, self.make_role())
        self.assertEqual(self.backend.settings.captain_role_id, 77)

    async def test_observer_role(self):
        member = FakeInteraction(self.guild, make_member())
        await self.handler.set_observer_role(member, self.make_role())
        administrator = FakeInteraction(self.guild, make_member(administrator=True))
        await self.handler.set_observer_role(administrator, self.make_role(default=True))
        self.assertIsNone(self.backend.settings.observer_role_id)
        await self.handler.set_observer_role(administrator, self.make_role())
        self.assertEqual(self.backend.settings.observer_role_id, 77)

    async def test_commands_are_registered(self):
        bot = Bot("token", "123", self.handler)
        names = {c.name for c in bot.bot.tree.get_commands(guild=discord.Object(123))}
        self.assertEqual(
            names,
            {"ping", "checkin", "setup", "set_season", "set_admin_role", "set_captain_role", "set_observer_role"},
        )

    async def test_unexpected_error_is_answered(self):
        bot = Bot("token", "123", self.handler)
        error = discord.app_commands.AppCommandError("oops")
        for done in (True, False):
            interaction = Mock()
            interaction.response.is_done.return_value = done
            interaction.followup.send = AsyncMock()
            interaction.response.send_message = AsyncMock()
            with patch("traceback.print_exception"):
                await bot.bot.tree.on_error(interaction, error)
            used = interaction.followup.send if done else interaction.response.send_message
            used.assert_awaited_once()


if __name__ == "__main__":
    unittest.main()
