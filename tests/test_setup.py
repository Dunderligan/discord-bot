import unittest
from unittest.mock import AsyncMock, patch

from fakes import FakeInteraction, forbidden, make_member, not_found
from support import ADMIN_ROLE, BotTestCase, cancel, confirm

import messages
from backend.database_models import DiscordObjectType
from discord_wrappers import edit_guild


class SetupTest(BotTestCase):
    def setUp(self):
        super().setUp()
        self.guild.add(1, "persistent")
        self.guild.add(20, "old-channel")
        self.guild.add(21, "old-role", is_role=True)
        self.backend.store_created_object(20, DiscordObjectType.TEXT_CHANNEL, "old", "d", None)
        self.backend.store_created_object(21, DiscordObjectType.ROLE, "old", "d", "t")

    async def setup_season(self, action=confirm, member=None, channel_id: int = 1) -> FakeInteraction:
        interaction = FakeInteraction(self.guild, member or make_member(administrator=True), channel_id)
        interaction.on_view = action
        await self.handler.setup(interaction)
        return interaction

    def stored_ids(self) -> set[int]:
        return set(self.backend.get_old_object_ids())

    async def test_replaces_only_own_objects(self):
        interaction = await self.setup_season()
        self.assertEqual(interaction.messages[-1], messages.SETUP_DONE)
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
        self.backend.settings.admin_role_id = ADMIN_ROLE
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
        self.assertEqual(interaction.messages[-1], messages.SETUP_DONE)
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

    async def test_long_list_fits_in_message(self):
        for id in range(100, 400):
            self.guild.add(id, f"a-rather-long-channel-name-{id}")
            self.backend.store_created_object(id, DiscordObjectType.TEXT_CHANNEL, "old", "d", None)
        self.assertIn("till", (await self.setup_season(cancel)).messages[0])


if __name__ == "__main__":
    unittest.main()
