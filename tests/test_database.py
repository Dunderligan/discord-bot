import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from support import BotTestCase

from backend.database import Database
from backend.database_models import DiscordObjectType
from discord_wrappers.object_registry import DiscordObjectRegistry
from models import Player


class DatabaseTest(BotTestCase):
    def test_lookup_returns_none_instead_of_raising(self):
        self.assertIsNone(
            self.backend.database.fetch_created_object(
                DiscordObjectType.ROLE, "missing", team_id="team"
            )
        )
        self.assertEqual(
            self.backend.get_player_role_ids("missing", Player("p", "Tag#1234", [])), {}
        )

    def test_migrates_old_created_object_schema(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "old.db"
            connection = sqlite3.connect(path)
            connection.executescript(
                """
                CREATE TABLE discord_object (id INTEGER PRIMARY KEY, type TEXT NOT NULL);
                INSERT INTO discord_object (id, type) VALUES (0, 'role'), (1, 'category'), (2, 'text_channel'), (3, 'voice_channel');
                CREATE TABLE created_object (
                    id INTEGER PRIMARY KEY,
                    type_id INTEGER NOT NULL,
                    season_id TEXT NOT NULL,
                    division_id TEXT,
                    team_id TEXT
                );
                INSERT INTO created_object (id, type_id, season_id, division_id, team_id)
                    VALUES (10, 0, 's1', 'd1', 't1'), (11, 1, 's1', 'd1', NULL), (12, 2, 's1', 'd1', NULL);
                """
            )
            connection.commit()
            connection.close()

            database = Database(str(path))
            self.addCleanup(database.connection.close)
            objects = {obj.id: obj for obj in database.fetch_all_created_objects()}
            self.assertEqual(objects[10].type, DiscordObjectType.ROLE)
            self.assertEqual(objects[11].type, DiscordObjectType.CATEGORY)
            self.assertEqual(objects[12].type, DiscordObjectType.TEXT_CHANNEL)
            tables = {
                row[0]
                for row in database.connection.execute(
                    "SELECT name FROM sqlite_master WHERE type = 'table'"
                ).fetchall()
            }
            self.assertNotIn("discord_object", tables)


class ObjectRegistryTest(BotTestCase):
    async def test_recording_failure_deletes_created_object(self):
        registry = DiscordObjectRegistry(self.backend, self.guild)
        with patch.object(self.backend, "store_created_object", side_effect=RuntimeError("db down")):
            with self.assertRaises(RuntimeError):
                await registry.create_category("category", {}, "season")
        self.assertEqual(self.guild.names(), [])


if __name__ == "__main__":
    unittest.main()
