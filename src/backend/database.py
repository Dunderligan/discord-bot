import sqlite3

from backend.database_models import Checkin, CreatedObject, DiscordObjectType

CREATE_CREATED_OBJECT_TABLE = """
    CREATE TABLE created_object (
        id INTEGER PRIMARY KEY,
        type TEXT NOT NULL,
        season_id TEXT NOT NULL,
        division_id TEXT,
        team_id TEXT
    )
"""

# Type ids used by the old discord_object lookup table.
LEGACY_OBJECT_TYPES = {
    0: DiscordObjectType.ROLE.value,
    1: DiscordObjectType.CATEGORY.value,
    2: DiscordObjectType.TEXT_CHANNEL.value,
    3: DiscordObjectType.VOICE_CHANNEL.value,
}


class Database:
    """SQLite storage for everything Discord-related."""

    def __init__(self, path: str):
        self.connection = sqlite3.connect(path)
        self._create_tables()

    def _create_tables(self) -> None:
        self._migrate_created_objects()
        cursor = self.connection.cursor()
        cursor.executescript(
            f"""
            BEGIN;
            CREATE TABLE IF NOT EXISTS created_object (
                id INTEGER PRIMARY KEY,
                type TEXT NOT NULL,
                season_id TEXT NOT NULL,
                division_id TEXT,
                team_id TEXT
            );

            CREATE TABLE IF NOT EXISTS checkin (
                season_id TEXT NOT NULL,
                discord_id INTEGER NOT NULL,
                player_id TEXT NOT NULL,
                battletag TEXT NOT NULL,
                checked_in_at TEXT NOT NULL,
                PRIMARY KEY (season_id, discord_id)
            );

            CREATE TABLE IF NOT EXISTS setting (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL
            );
            COMMIT;
            """
        )

    def _migrate_created_objects(self) -> None:
        """Converts the old created_object(type_id -> discord_object) schema to a type column."""
        cursor = self.connection.cursor()
        table = cursor.execute(
            "SELECT name FROM sqlite_master WHERE type = 'table' AND name = 'created_object'"
        ).fetchone()
        if table is None:
            return
        columns = [row[1] for row in cursor.execute("PRAGMA table_info(created_object)").fetchall()]
        if "type_id" not in columns:
            return

        legacy_types = dict(LEGACY_OBJECT_TYPES)
        has_legacy_table = cursor.execute(
            "SELECT name FROM sqlite_master WHERE type = 'table' AND name = 'discord_object'"
        ).fetchone()
        if has_legacy_table is not None:
            legacy_types.update(
                {row[0]: row[1] for row in cursor.execute("SELECT id, type FROM discord_object").fetchall()}
            )

        rows = cursor.execute(
            "SELECT id, type_id, season_id, division_id, team_id FROM created_object"
        ).fetchall()
        cursor.execute("ALTER TABLE created_object RENAME TO created_object_legacy")
        cursor.execute(CREATE_CREATED_OBJECT_TABLE)
        for object_id, type_id, season_id, division_id, team_id in rows:
            cursor.execute(
                "INSERT INTO created_object (id, type, season_id, division_id, team_id) VALUES (?, ?, ?, ?, ?)",
                (object_id, legacy_types[type_id], season_id, division_id, team_id),
            )
        cursor.execute("DROP TABLE created_object_legacy")
        cursor.execute("DROP TABLE IF EXISTS discord_object")
        self.connection.commit()

    def store_created_object(self, obj: CreatedObject) -> None:
        cursor = self.connection.cursor()
        cursor.execute(
            "INSERT INTO created_object (id, type, season_id, division_id, team_id) VALUES (?, ?, ?, ?, ?)",
            (obj.id, obj.type.value, obj.season_id, obj.division_id, obj.team_id),
        )
        self.connection.commit()

    def fetch_created_object(
        self,
        object_type: DiscordObjectType,
        season_id: str,
        division_id: str | None = None,
        team_id: str | None = None,
    ) -> CreatedObject | None:
        query = "SELECT id, type, season_id, division_id, team_id FROM created_object WHERE type = ? AND season_id = ?"
        parameters: list = [object_type.value, season_id]
        if division_id is not None:
            query += " AND division_id = ?"
            parameters.append(division_id)
        if team_id is not None:
            query += " AND team_id = ?"
            parameters.append(team_id)
        row = self.connection.execute(query + " LIMIT 1", parameters).fetchone()
        if row is None:
            return None
        return self._row_to_created_object(row)

    def fetch_all_created_objects(self) -> list[CreatedObject]:
        rows = self.connection.execute(
            "SELECT id, type, season_id, division_id, team_id FROM created_object"
        ).fetchall()
        return [self._row_to_created_object(row) for row in rows]

    def delete_created_object(self, id: int) -> None:
        self.connection.execute("DELETE FROM created_object WHERE id = ?", (id,))
        self.connection.commit()

    @staticmethod
    def _row_to_created_object(row) -> CreatedObject:
        return CreatedObject(row[0], DiscordObjectType(row[1]), row[2], row[3], row[4])

    def store_checkin(self, checkin: Checkin) -> None:
        self.connection.execute(
            "INSERT OR REPLACE INTO checkin (season_id, discord_id, player_id, battletag, checked_in_at) VALUES (?, ?, ?, ?, ?)",
            (
                checkin.season_id,
                checkin.discord_id,
                checkin.player_id,
                checkin.battletag,
                checkin.checked_in_at.isoformat(),
            ),
        )
        self.connection.commit()

    def get_setting(self, key: str) -> str | None:
        row = self.connection.execute("SELECT value FROM setting WHERE key = ?", (key,)).fetchone()
        return row[0] if row else None

    def store_setting(self, key: str, value: str) -> None:
        self.connection.execute(
            "INSERT OR REPLACE INTO setting (key, value) VALUES (?, ?)", (key, value)
        )
        self.connection.commit()
