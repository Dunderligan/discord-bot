import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from fakes import (
    FakeInteraction,
    forbidden,
    make_division,
    make_member,
    make_season,
    not_found,
)
from support import (
    ADMIN_ROLE,
    CAPTAIN_ROLE,
    OBSERVER_ROLE,
    SEASON_ID,
    BotTestCase,
    cancel,
    confirm,
)

import messages
from backend.database_models import DiscordObjectType
from discord_wrappers import edit_guild


class SetupTest(BotTestCase):
    def setUp(self):
        super().setUp()
        self.persistent_ids = {1, ADMIN_ROLE, CAPTAIN_ROLE, OBSERVER_ROLE}
        self.guild.add(1, "persistent")
        self.guild.add(ADMIN_ROLE, "Admin", is_role=True)
        self.guild.add(CAPTAIN_ROLE, "Kapten", is_role=True)
        self.guild.add(OBSERVER_ROLE, "Observatör", is_role=True)
        self.guild.add(20, "old-channel")
        self.guild.add(21, "old-role", is_role=True)
        self.backend.store_created_object(20, DiscordObjectType.TEXT_CHANNEL, "old", "d", None)
        self.backend.store_created_object(21, DiscordObjectType.ROLE, "old", "d", "t")
        self.backend.settings.admin_role_id = ADMIN_ROLE
        self.backend.settings.captain_role_id = CAPTAIN_ROLE
        self.backend.settings.observer_role_id = OBSERVER_ROLE
        self.set_divisions([make_division(teams=[("a", "Lag A"), ("b", "Lag B")])])

    def set_divisions(self, divisions):
        self.website.divisions = {division["id"]: division for division in divisions}
        self.website.seasons = [make_season(divisions=divisions)]

    async def setup_season(self, action=confirm, member=None, channel_id: int = 1) -> FakeInteraction:
        interaction = FakeInteraction(self.guild, member or make_member(administrator=True), channel_id)
        interaction.on_view = action
        await self.handler.setup(interaction)
        return interaction

    def stored_ids(self) -> set[int]:
        return set(self.backend.get_old_object_ids())

    def role_by_name(self, name: str):
        return self.guild.by_name_and_kind(name, "role")

    async def test_replaces_only_own_objects(self):
        interaction = await self.setup_season()
        self.assertEqual(interaction.messages[-1], messages.SETUP_DONE)
        self.assertIn("Textkanaler: 1", interaction.messages[0])
        self.assertIn("Roller: 1", interaction.messages[0])
        self.assertNotIn("old-channel", interaction.messages[0])
        self.assertNotIn("old-role", interaction.messages[0])
        self.assertNotIn("persistent", interaction.messages[0])
        self.assertIn("persistent", self.guild.names())
        self.assertNotIn("old-channel", self.guild.names())
        self.assertNotIn("old-role", self.guild.names())
        self.assertIn("spelschema-div1-s1", self.guild.names())
        self.assertIn("Säsong 1 - Division 1 - Klubbhus", self.guild.names())
        self.assertIn("Säsong 1 - Division 1 - Röstkanaler", self.guild.names())
        self.assertIn("Lag A", self.guild.names())
        self.assertEqual(len(self.stored_ids()), 14)
        self.assertEqual(self.stored_ids(), set(self.guild.objects) - self.persistent_ids)

    async def test_team_roles_are_created_before_anything_else(self):
        await self.setup_season()
        self.assertEqual(self.guild.creation_log[:2], ["role:Lag A", "role:Lag B"])
        first_non_role = next(
            i
            for i, entry in enumerate(self.guild.creation_log)
            if not entry.startswith("role:")
        )
        self.assertEqual(first_non_role, 2)

    async def test_permissions_are_set_for_all_categories_and_channels(self):
        await self.setup_season()
        default = self.guild.default_role
        admin = self.guild.get_role(ADMIN_ROLE)
        captain = self.guild.get_role(CAPTAIN_ROLE)
        observer = self.guild.get_role(OBSERVER_ROLE)
        team_a = self.role_by_name("Lag A")
        team_b = self.role_by_name("Lag B")

        info_category = self.guild.by_name_and_kind("Säsong 1 - Division 1", "category")
        self.assertFalse(info_category.overwrites[default].view_channel)
        for role in (observer, team_a, team_b):
            self.assertTrue(info_category.overwrites[role].view_channel)

        read_only = self.guild.by_name_and_kind("spelschema-div1-s1", "text_channel")
        self.assertFalse(read_only.overwrites[default].view_channel)
        for role in (observer, team_a, team_b):
            self.assertTrue(read_only.overwrites[role].view_channel)
            self.assertFalse(bool(read_only.overwrites[role].send_messages))

        report_bans = self.guild.by_name_and_kind(
            "rapportera-bans-div1-s1", "text_channel"
        )
        self.assertTrue(report_bans.overwrites[captain].send_messages)
        self.assertTrue(report_bans.overwrites[team_a].view_channel)
        self.assertFalse(bool(report_bans.overwrites[team_a].send_messages))
        self.assertFalse(bool(report_bans.overwrites[observer].send_messages))

        clubhouse_category = self.guild.by_name_and_kind(
            "Säsong 1 - Division 1 - Klubbhus", "category"
        )
        self.assertFalse(clubhouse_category.overwrites[default].view_channel)
        self.assertTrue(clubhouse_category.overwrites[team_a].view_channel)
        self.assertNotIn(observer, clubhouse_category.overwrites)

        clubhouse_a = self.guild.by_name_and_kind("lag-a", "text_channel")
        self.assertFalse(clubhouse_a.overwrites[default].view_channel)
        self.assertTrue(clubhouse_a.overwrites[team_a].view_channel)
        self.assertTrue(clubhouse_a.overwrites[team_a].send_messages)
        self.assertFalse(clubhouse_a.overwrites[team_b].view_channel)
        self.assertFalse(clubhouse_a.overwrites[team_b].send_messages)
        self.assertNotIn(observer, clubhouse_a.overwrites)

        voice_category = self.guild.by_name_and_kind(
            "Säsong 1 - Division 1 - Röstkanaler", "category"
        )
        self.assertFalse(voice_category.overwrites[default].view_channel)
        self.assertTrue(voice_category.overwrites[team_a].view_channel)
        self.assertNotIn(observer, voice_category.overwrites)

        voice_a = self.guild.by_name_and_kind("Lag A", "voice_channel")
        self.assertFalse(voice_a.overwrites[default].view_channel)
        self.assertTrue(voice_a.overwrites[team_a].view_channel)
        self.assertTrue(voice_a.overwrites[team_a].connect)
        self.assertTrue(voice_a.overwrites[team_a].speak)
        self.assertFalse(voice_a.overwrites[team_b].view_channel)
        self.assertFalse(voice_a.overwrites[team_b].connect)
        self.assertNotIn(observer, voice_a.overwrites)
        self.assertEqual(voice_a.user_limit, 5)

        for obj in self.guild.objects.values():
            if obj.kind in ("category", "text_channel", "voice_channel"):
                self.assertNotIn(admin, obj.overwrites)
                self.assertIn(self.guild.me, obj.overwrites)
                self.assertTrue(obj.overwrites[self.guild.me].view_channel)
                self.assertTrue(obj.overwrites[self.guild.me].manage_channels)

    async def test_team_roles_are_stored_for_checkin_lookup(self):
        await self.setup_season()
        role_objects = [
            obj
            for obj in self.backend.database.fetch_all_created_objects()
            if obj.type == DiscordObjectType.ROLE
        ]
        self.assertEqual(
            {(obj.season_id, obj.division_id, obj.team_id) for obj in role_objects},
            {(SEASON_ID, "div-1", "a"), (SEASON_ID, "div-1", "b")},
        )
        self.assertEqual(
            self.backend._created_objects.get_team_role_ids(SEASON_ID, ["a", "b"]),
            {
                "a": self.role_by_name("Lag A").id,
                "b": self.role_by_name("Lag B").id,
            },
        )

    async def test_multiple_divisions(self):
        self.set_divisions([
            make_division("div-1", "Division 1", "1", teams=[("a", "Lag A"), ("b", "Lag B")]),
            make_division("div-2", "Division 2", "2", teams=[("c", "Lag C"), ("d", "Lag D")]),
        ])
        await self.setup_season()
        self.assertEqual(
            self.guild.creation_log[:4],
            ["role:Lag A", "role:Lag B", "role:Lag C", "role:Lag D"],
        )
        self.assertIn("spelschema-div1-s1", self.guild.names())
        self.assertIn("spelschema-div2-s1", self.guild.names())
        self.assertEqual(
            len([o for o in self.guild.objects.values() if o.kind == "category"]), 6
        )

    async def test_missing_roles_does_not_delete_anything(self):
        settings = SimpleNamespace(
            current_season_id=SEASON_ID,
            admin_role_id=ADMIN_ROLE,
            captain_role_id=None,
            observer_role_id=OBSERVER_ROLE,
        )
        with patch.object(self.backend, "settings", settings):
            interaction = await self.setup_season()
        self.assertEqual(interaction.messages[-1], messages.SETUP_MISSING_ROLES)
        self.assertEqual(self.stored_ids(), {20, 21})
        self.assertEqual(len(self.guild.objects), 6)

    async def test_division_api_failure_leaves_server_untouched(self):
        self.website.divisions = {}
        interaction = await self.setup_season()
        self.assertEqual(interaction.messages[-1], messages.UNREACHABLE_API)
        self.assertEqual(self.stored_ids(), {20, 21})

    async def test_nothing_happens_without_confirmation(self):
        async def time_out(view):
            view.stop()

        for action in (cancel, time_out):
            interaction = await self.setup_season(action)
            self.assertIn("Inget har ändrats", interaction.messages[-1])
            self.assertEqual(self.stored_ids(), {20, 21})
            self.assertEqual(len(self.guild.objects), 6)

    async def test_only_admins(self):
        interaction = await self.setup_season(member=make_member())
        self.assertIn("Endast admins", interaction.messages[-1])
        self.assertEqual(self.stored_ids(), {20, 21})
        interaction = await self.setup_season(cancel, make_member(role_ids=(ADMIN_ROLE,)))
        self.assertIn("Setup avbröts", interaction.messages[-1])

    async def test_hidden_channel_is_given_bot_access_before_deleting(self):
        channel = self.guild.get_channel(20)
        working_delete = channel.delete.side_effect
        attempts = 0

        async def delete():
            nonlocal attempts
            attempts += 1
            if attempts == 1:
                raise forbidden()
            await working_delete()

        channel.set_permissions = AsyncMock()
        channel.delete.side_effect = delete
        interaction = await self.setup_season()
        self.assertEqual(interaction.messages[-1], messages.SETUP_DONE)
        channel.set_permissions.assert_awaited_once()
        self.assertNotIn(20, self.stored_ids())

    async def test_failed_delete_keeps_record_and_can_be_repeated(self):
        role = self.guild.get_role(21)
        working_delete = role.delete.side_effect
        role.delete.side_effect = forbidden()
        interaction = await self.setup_season()
        self.assertIn("innan den blev klar", interaction.messages[-1])
        self.assertEqual(self.stored_ids(), {21})
        role.delete.side_effect = working_delete
        interaction = await self.setup_season()
        self.assertEqual(interaction.messages[-1], messages.SETUP_DONE)
        self.assertNotIn(21, self.stored_ids())

    async def test_failed_creation_can_be_cleaned_up(self):
        with patch.object(edit_guild, "create_text_channel", AsyncMock(side_effect=forbidden())):
            await self.setup_season()
        self.assertEqual(self.stored_ids(), set(self.guild.objects) - self.persistent_ids)
        await self.setup_season()
        self.assertEqual(self.stored_ids(), set(self.guild.objects) - self.persistent_ids)
        self.assertEqual(len(self.stored_ids()), 14)

    async def test_already_deleted_objects_are_skipped(self):
        del self.guild.objects[20]
        self.guild.get_role(21).delete.side_effect = not_found()
        interaction = await self.setup_season()
        self.assertEqual(interaction.messages[-1], messages.SETUP_DONE)

    async def test_api_problems_leave_server_untouched(self):
        self.website.forced_status = 500
        self.assertEqual((await self.setup_season()).messages[-1], messages.UNREACHABLE_API)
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
            self.assertEqual(interaction.messages, [messages.SETUP_ALREADY_RUNNING])
            await cancel(view)

        await self.setup_season(second_setup)

    async def test_confirmation_only_shows_counts(self):
        for id in range(100, 400):
            self.guild.add(id, f"a-rather-long-channel-name-{id}")
            self.backend.store_created_object(id, DiscordObjectType.TEXT_CHANNEL, "old", "d", None)
        message = (await self.setup_season(cancel)).messages[0]
        self.assertIn("Textkanaler: 301", message)
        self.assertIn("Roller: 1", message)
        self.assertNotIn("a-rather-long", message)


if __name__ == "__main__":
    unittest.main()
