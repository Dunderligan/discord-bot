import os
import unittest
from unittest.mock import patch

import discord

from support import BotTestCase, FakeInteraction

import config
from config import Config
from discord_wrappers import overrides
from discord_wrappers.modals import ask_for_selection, ask_for_text


class ModalTest(BotTestCase):
    async def test_text_and_selection_modals(self):
        interaction = FakeInteraction(self.guild, None)
        interaction.modal_answers = ["hello"]
        result = await ask_for_text(
            interaction,
            title="Title",
            label="Label",
            description="Description",
            placeholder="Placeholder",
            submitting_message="Wait",
        )
        self.assertEqual(result[1], "hello")

        interaction = FakeInteraction(self.guild, None)
        interaction.modal_answers = ["a"]
        result = await ask_for_selection(
            interaction,
            title="Title",
            label="Label",
            description="Description",
            placeholder="Placeholder",
            options=[discord.SelectOption(label="A", value="a")],
        )
        self.assertEqual(result[1], "a")


class ConfigTest(unittest.TestCase):
    def required_env(self):
        return {
            "DISCORD_TOKEN": "token",
            "DISCORD_SERVER_ID": "123",
            "DUNDERLIGAN_API_ENDPOINT": "https://example.test/api",
            "DUNDERLIGAN_API_KEY": "key",
            "DATABASE_PATH": "test.db",
        }

    def test_loads_and_converts_server_id(self):
        with patch.object(config, "load_dotenv"), patch.dict(os.environ, self.required_env(), clear=True):
            loaded = Config()
        self.assertEqual(loaded.discord_server_id, 123)
        self.assertIsNone(loaded.youtube_api_key)
        self.assertEqual(loaded.log_level, "INFO")
        self.assertIsNone(loaded.log_file)

    def test_rejects_missing_and_invalid_values(self):
        missing = self.required_env()
        del missing["DATABASE_PATH"]
        with patch.object(config, "load_dotenv"), patch.dict(os.environ, missing, clear=True):
            with self.assertRaises(ValueError):
                Config()
        invalid = self.required_env()
        invalid["DISCORD_SERVER_ID"] = "not-a-number"
        with patch.object(config, "load_dotenv"), patch.dict(os.environ, invalid, clear=True):
            with self.assertRaises(ValueError):
                Config()


class OverridesTest(unittest.TestCase):
    def test_get_overwrites(self):
        role = object()
        overwrite = overrides.get_overwrites(role, can_read=True, can_write=False)[role]
        self.assertTrue(overwrite.view_channel)
        self.assertFalse(overwrite.send_messages)


if __name__ == "__main__":
    unittest.main()
