import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from fakes import FakeInteraction, forbidden, make_member, make_player
from support import (
    CAPTAIN_ROLE,
    SEASON_ID,
    BotTestCase,
    confirm,  # noqa: F401
    cancel,  # noqa: F401
)

import messages
from backend.database_models import DiscordObjectType


class CheckinTest(BotTestCase):
    def setUp(self):
        super().setUp()
        self.website.players["Gnome#1337"] = make_player("Gnome#1337", ["a"])
        self.add_team_role(10, "a")

    def add_team_role(self, role_id: int, team: str):
        self.guild.add(role_id, f"Lag {team}", is_role=True)
        self.backend.store_created_object(
            role_id, DiscordObjectType.ROLE, SEASON_ID, "div-1", team
        )

    async def checkin(self, battletag: str | None, member=None) -> str | None:
        interaction = FakeInteraction(self.guild, member or make_member())
        interaction.modal_answers = None if battletag is None else [battletag]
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
        self.backend.settings.captain_role_id = CAPTAIN_ROLE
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
        self.assertEqual(await self.checkin("Gnome#1337"), messages.UNREACHABLE_API)
        self.backend.api.network.api_endpoint = "http://127.0.0.1:1"
        self.assertEqual(await self.checkin("Gnome#1337"), messages.UNREACHABLE_API)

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
        with patch.object(self.backend, "settings", SimpleNamespace(current_season_id=None)):
            interaction = FakeInteraction(self.guild, make_member())
            await self.handler.checkin_user(interaction)
        self.assertEqual(interaction.messages, [messages.NO_SEASON])


if __name__ == "__main__":
    unittest.main()
