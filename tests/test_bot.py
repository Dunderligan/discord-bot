"""Run from the repository root with: python -m unittest discover tests"""

import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock, patch

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

import discord
from fakes import (
    API_KEY,
    SEASON_ID,
    FakeGuild,
    FakeInteraction,
    FakeWebsite,
    forbidden,
    make_member,
    make_player,
    make_season,
    not_found,
)

from backend.backend_client import Backend
from battletag import get_battletag_name, is_valid_battletag
from discord_wrappers import edit_guild
from discord_wrappers.bot import Bot
from discord_wrappers.discord_client import NO_SEASON_ERROR, UNREACHABLE_API_ERROR, DiscordHandler

ADMIN_ROLE = 50
CAPTAIN_ROLE = 60


async def confirm(view):
    await view.confirm.callback(SimpleNamespace(response=AsyncMock()))


async def cancel(view):
    await view.cancel.callback(SimpleNamespace(response=AsyncMock()))


class BotTestCase(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        for patcher in (patch("builtins.print"), patch("traceback.print_exc"), patch.object(edit_guild, "sleep", AsyncMock())):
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
        self.addCleanup(self.backend.database.connection.connection.close)
        self.backend.set_current_season_id(SEASON_ID)
        self.handler = DiscordHandler(config, self.backend)
        self.guild = FakeGuild()

    def rows(self, table: str) -> list:
        return self.backend.database.connection.connection.execute(f"SELECT * FROM {table}").fetchall()


class BattletagTest(unittest.TestCase):
    def test_validation(self):
        for battletag in ("Gnome#1337", "Åke#12345", "Gnome#123"):
            self.assertTrue(is_valid_battletag(battletag), battletag)
        for battletag in ("", "Gnome", "Gnome#", "#1337", "Gnome#12", "Gnome#abcd", "a#b#1234", "Gnome#1234567"):
            self.assertFalse(is_valid_battletag(battletag), battletag)

    def test_name_has_no_numbers(self):
        self.assertEqual(get_battletag_name("Gnome2#1337"), "Gnome2")


class CheckinTest(BotTestCase):
    def setUp(self):
        super().setUp()
        self.website.players["Gnome#1337"] = make_player("Gnome#1337", ["a"])
        self.add_team_role(10, "a")

    def add_team_role(self, role_id: int, team: str):
        self.guild.add(role_id, f"Lag {team}", is_role=True)
        self.backend.store_role_id(role_id, SEASON_ID, "div-1", team)

    async def checkin(self, battletag: str | None, member=None) -> str | None:
        interaction = FakeInteraction(self.guild, member or make_member())
        interaction.battletag = battletag
        await self.handler.checkin_user(interaction)
        return interaction.modal_interaction.messages[-1] if interaction.modal_interaction else None

    def given_roles(self, member) -> list[int]:
        return [r.id for r in member.add_roles.await_args.args]

    async def test_player_gets_team_role_and_is_stored(self):
        member = make_member()
        message = await self.checkin(" gnome#1337 ", member)
        self.assertIn("incheckad som Gnome#1337", message)
        self.assertNotIn("Kontakta admin", message)
        self.assertEqual(self.given_roles(member), [10])
        member.edit.assert_not_awaited()
        self.assertEqual(self.rows("checkin")[0][:4], (SEASON_ID, 1, "player-Gnome#1337", "Gnome#1337"))

    async def test_captain_of_several_teams(self):
        self.add_team_role(11, "b")
        self.guild.add(CAPTAIN_ROLE, "Kapten", is_role=True)
        self.backend.set_captain_role_id(CAPTAIN_ROLE)
        self.website.players["Gnome#1337"] = make_player("Gnome#1337", ["a", "b"], captain=True)
        member = make_member()
        await self.checkin("Gnome#1337", member)
        self.assertEqual(self.given_roles(member), [10, 11, CAPTAIN_ROLE])
        member.edit.assert_awaited_once_with(nick="Gnome")

    async def test_checkin_again_restores_roles(self):
        await self.checkin("Gnome#1337")
        member = make_member()
        self.assertIn("incheckad som", await self.checkin("Gnome#1337", member))
        self.assertEqual(self.given_roles(member), [10])
        self.assertEqual(len(self.rows("checkin")), 1)

    async def test_battletag_taken_by_other_account(self):
        await self.checkin("Gnome#1337")
        member = make_member(id=2)
        self.assertIn("annat Discord-konto", await self.checkin("Gnome#1337", member))
        member.add_roles.assert_not_awaited()
        self.assertEqual(len(self.rows("checkin")), 1)

    async def test_rejections(self):
        self.assertIn("Ogiltig battletag", await self.checkin("Gnome"))
        self.assertIn("hittades inte", await self.checkin("Unknown#1234"))
        for status, text in ((400, "flera spelare"), (401, "ogiltig"), (403, "behörighet"), (500, "Något gick fel")):
            self.website.forced_status = status
            self.assertIn(text, await self.checkin("Gnome#1337"))
        self.assertEqual(self.rows("checkin"), [])

    async def test_website_down_or_broken(self):
        self.website.raw_body = b"<html>"
        self.assertEqual(await self.checkin("Gnome#1337"), UNREACHABLE_API_ERROR)
        self.backend.api.network.api_endpoint = "http://127.0.0.1:1"
        self.assertEqual(await self.checkin("Gnome#1337"), UNREACHABLE_API_ERROR)

    async def test_one_missing_team_role_doesnt_stop_the_other(self):
        self.website.players["Gnome#1337"] = make_player("Gnome#1337", ["a", "missing"])
        member = make_member()
        self.assertIn("Lag missing hittades inte", await self.checkin("Gnome#1337", member))
        self.assertEqual(self.given_roles(member), [10])

    async def test_missing_permissions_are_explained(self):
        self.website.players["Gnome#1337"] = make_player("Gnome#1337", ["a"], captain=True)
        member = make_member()
        member.add_roles.side_effect = forbidden()
        member.edit.side_effect = forbidden()
        message = await self.checkin("Gnome#1337", member)
        self.assertIn("kunde inte ge dig dina roller", message)
        self.assertIn("kunde inte byta ditt smeknamn", message)

    async def test_no_team_and_dismissed_modal(self):
        self.website.players["Gnome#1337"] = make_player("Gnome#1337", [])
        self.assertIn("inte med i något lag", await self.checkin("Gnome#1337"))
        self.assertIsNone(await self.checkin(None))

    async def test_no_season_chosen(self):
        with patch.object(self.backend, "get_current_season_id", return_value=None):
            interaction = FakeInteraction(self.guild, make_member())
            await self.handler.checkin_user(interaction)
        self.assertEqual(interaction.messages, [NO_SEASON_ERROR])


class SetupTest(BotTestCase):
    def setUp(self):
        super().setUp()
        self.guild.add(1, "persistent")
        self.guild.add(20, "old-channel")
        self.guild.add(21, "old-role", is_role=True)
        self.backend.store_text_channel_id(20, "old", "d", None)
        self.backend.store_role_id(21, "old", "d", "t")

    async def setup_season(self, action=confirm, member=None, channel_id: int = 1) -> FakeInteraction:
        interaction = FakeInteraction(self.guild, member or make_member(administrator=True), channel_id)
        interaction.on_view = action
        await self.handler.setup(interaction)
        return interaction

    def stored_ids(self) -> set[int]:
        return set(self.backend.get_old_object_ids())

    async def test_replaces_only_own_objects(self):
        interaction = await self.setup_season()
        self.assertEqual(interaction.messages[-1], "Alla kanaler har skapats.")
        self.assertIn("old-channel", interaction.messages[0])
        self.assertIn("old-role", interaction.messages[0])
        self.assertNotIn("persistent", interaction.messages[0])
        self.assertIn("persistent", self.guild.names())
        self.assertNotIn("old-channel", self.guild.names())
        self.assertNotIn("old-role", self.guild.names())
        self.assertIn("spelschema-div1-s1", self.guild.names())
        self.assertEqual(len(self.stored_ids()), 6)
        self.assertEqual(self.stored_ids(), set(self.guild.objects) - {1})

    async def test_nothing_happens_without_confirmation(self):
        async def time_out(view):
            view.stop()

        for action in (cancel, time_out):
            interaction = await self.setup_season(action)
            self.assertIn("Inget har ändrats", interaction.messages[-1])
            self.assertEqual(self.stored_ids(), {20, 21})
            self.assertEqual(len(self.guild.objects), 3)

    async def test_only_admins(self):
        interaction = await self.setup_season(member=make_member())
        self.assertIn("Endast admins", interaction.messages[-1])
        self.assertEqual(self.stored_ids(), {20, 21})
        self.backend.set_admin_role_id(ADMIN_ROLE)
        interaction = await self.setup_season(cancel, make_member(role_ids=(ADMIN_ROLE,)))
        self.assertIn("Setup avbröts", interaction.messages[-1])

    async def test_failed_delete_keeps_record_and_can_be_repeated(self):
        role = self.guild.get_role(21)
        working_delete = role.delete.side_effect
        role.delete.side_effect = forbidden()
        interaction = await self.setup_season()
        self.assertIn("innan den blev klar", interaction.messages[-1])
        self.assertEqual(self.stored_ids(), {21})
        role.delete.side_effect = working_delete
        interaction = await self.setup_season()
        self.assertEqual(interaction.messages[-1], "Alla kanaler har skapats.")
        self.assertNotIn(21, self.stored_ids())

    async def test_failed_creation_can_be_cleaned_up(self):
        with patch.object(edit_guild, "create_text_channel", AsyncMock(side_effect=forbidden())):
            await self.setup_season()
        self.assertEqual(self.stored_ids(), set(self.guild.objects) - {1})
        await self.setup_season()
        self.assertEqual(self.stored_ids(), set(self.guild.objects) - {1})
        self.assertEqual(len(self.stored_ids()), 6)

    async def test_already_deleted_objects_are_skipped(self):
        del self.guild.objects[20]
        self.guild.get_role(21).delete.side_effect = not_found()
        interaction = await self.setup_season()
        self.assertEqual(interaction.messages[-1], "Alla kanaler har skapats.")

    async def test_api_problems_leave_server_untouched(self):
        self.website.forced_status = 500
        self.assertEqual((await self.setup_season()).messages[-1], UNREACHABLE_API_ERROR)
        self.website.forced_status = None
        self.website.seasons = []
        self.assertIn("Säsongen hittades inte", (await self.setup_season()).messages[-1])
        self.assertEqual(self.stored_ids(), {20, 21})

    async def test_refuses_to_delete_channel_it_runs_in(self):
        self.assertIn("annan kanal", (await self.setup_season(channel_id=20)).messages[-1])
        self.assertEqual(self.stored_ids(), {20, 21})

    async def test_only_one_setup_at_a_time(self):
        async def second_setup(view):
            interaction = await self.setup_season()
            self.assertEqual(interaction.messages, ["FEL: Setup körs redan."])
            await cancel(view)

        await self.setup_season(second_setup)

    async def test_long_list_fits_in_message(self):
        for id in range(100, 400):
            self.guild.add(id, f"a-rather-long-channel-name-{id}")
            self.backend.store_text_channel_id(id, "old", "d", None)
        self.assertIn("till", (await self.setup_season(cancel)).messages[0])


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
        self.assertEqual(self.backend.get_current_season_id(), "s28")
        self.assertIn("Säsong 28", interaction.messages[-1])

    async def test_admin_role_requires_administrator(self):
        self.backend.set_admin_role_id(ADMIN_ROLE)
        bot_admin = FakeInteraction(self.guild, make_member(role_ids=(ADMIN_ROLE,)))
        await self.handler.set_admin_role(bot_admin, self.make_role())
        administrator = FakeInteraction(self.guild, make_member(administrator=True))
        await self.handler.set_admin_role(administrator, self.make_role(default=True))
        self.assertEqual(self.backend.get_admin_role_id(), ADMIN_ROLE)
        await self.handler.set_admin_role(administrator, self.make_role())
        self.assertEqual(self.backend.get_admin_role_id(), 77)

    async def test_captain_role(self):
        member = FakeInteraction(self.guild, make_member())
        await self.handler.set_captain_role(member, self.make_role())
        administrator = FakeInteraction(self.guild, make_member(administrator=True))
        await self.handler.set_captain_role(administrator, self.make_role(assignable=False))
        self.assertIsNone(self.backend.get_captain_role_id())
        await self.handler.set_captain_role(administrator, self.make_role())
        self.assertEqual(self.backend.get_captain_role_id(), 77)

    async def test_observer_role(self):
        member = FakeInteraction(self.guild, make_member())
        await self.handler.set_observer_role(member, self.make_role())
        administrator = FakeInteraction(self.guild, make_member(administrator=True))
        await self.handler.set_observer_role(administrator, self.make_role(default=True))
        self.assertIsNone(self.backend.get_observer_role_id())
        await self.handler.set_observer_role(administrator, self.make_role())
        self.assertEqual(self.backend.get_observer_role_id(), 77)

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
