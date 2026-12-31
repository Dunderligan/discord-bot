import sqlite3

from backend.database_models import Checkin, CreatedObject, DiscordObject

# The preset list of existing discord objects
DISCORD_OBJECTS = [
    DiscordObject(0, "role"),
    DiscordObject(1, "category"),
    DiscordObject(2, "text_channel"),
    DiscordObject(3, "voice_channel"),
]


class Connection:
    connection: sqlite3.Connection

    def __init__(self, path: str):
        self.connection = sqlite3.connect(path)
        self.create_tables()

    def create_cursor(self) -> sqlite3.Cursor:
        return self.connection.cursor()

    def create_tables(self):
        cursor = self.connection.cursor()
        cursor.executescript("""
            BEGIN;
            CREATE table IF NOT EXISTS discord_object (
                id INTEGER PRIMARY KEY,
                type TEXT NOT NULL
            );
                
            CREATE table IF NOT EXISTS created_object (
                id INTEGER PRIMARY KEY,
                type_id INTEGER NOT NULL,
                season_id TEXT NOT NULL,
                division_id TEXT,
                team_id TEXT
            );

            CREATE table IF NOT EXISTS checkin (
                season_id TEXT NOT NULL,
                discord_id INTEGER NOT NULL,
                player_id TEXT NOT NULL,
                battletag TEXT NOT NULL,
                checked_in_at TEXT NOT NULL,
                PRIMARY KEY (season_id, discord_id)
            );

            CREATE table IF NOT EXISTS setting (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL
            );
            COMMIT;
            """)
        self.insert_discord_objects(DISCORD_OBJECTS)

    def insert_discord_objects(self, obj_list: list[DiscordObject]) -> None:
        cursor = self.create_cursor()
        cursor.executemany(
            "INSERT OR IGNORE INTO discord_object (id, type) VALUES (?, ?)",
            [(obj.id, obj.type) for obj in obj_list],
        )
        self.connection.commit()

    def insert_created_object(self, obj: CreatedObject) -> None:
        cursor = self.create_cursor()
        cursor.execute(
            "INSERT INTO created_object (id, type_id, season_id, division_id, team_id) VALUES (?, ?, ?, ?, ?)",
            (obj.id, obj.type.id, obj.season_id, obj.division_id, obj.team_id),
        )
        self.connection.commit()

    def upsert_checkin(self, checkin: Checkin) -> None:
        cursor = self.create_cursor()
        cursor.execute(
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

    def upsert_setting(self, key: str, value: str) -> None:
        cursor = self.create_cursor()
        cursor.execute("INSERT OR REPLACE INTO setting (key, value) VALUES (?, ?)", (key, value))
        self.connection.commit()

    def fetch_setting(self, key: str) -> str | None:
        cursor = self.create_cursor()
        cursor.execute("SELECT value FROM setting WHERE key = ?", (key,))
        row = cursor.fetchone()
        return row[0] if row else None

    def fetch_discord_object(self, type: str | None = None, type_id: int | None = None) -> DiscordObject:
        cursor = self.create_cursor()
        if not type is None:
            cursor.execute("SELECT id FROM discord_object WHERE type = ?", (type,))
        if not type_id is None:
            cursor.execute("SELECT id FROM discord_object WHERE id = ?", (type_id,))
        discord_obj = cursor.fetchone()
        if not discord_obj:
            raise sqlite3.DatabaseError(f"Couldn't find discord_object of type {type}")
        return DISCORD_OBJECTS[discord_obj[0]]

    def fetch_created_object(self, type_id: int, season_id: str, division_id: str | None = None, team_id: str | None = None):
        cursor = self.create_cursor()
        sql_query = "SELECT * FROM created_object WHERE type_id = ? AND season_id = ?"
        parameters = [type_id, season_id]
        if division_id:
            sql_query += " AND division_id = ?"
            parameters.append(division_id)
        if team_id:
            sql_query += " AND team_id = ?"
            parameters.append(team_id)
        cursor.execute(sql_query, parameters)
        obj = cursor.fetchall()
        if not obj:
            raise sqlite3.DatabaseError(f"Couldn't find created object with sql {sql_query}")
        elif len(obj) > 1:
            raise sqlite3.DatabaseError(f"Found too many created objects with sql {sql_query}")
        obj = obj[0]
        type = self.fetch_discord_object(type_id=obj[1])
        return CreatedObject(obj[0], type, obj[2], obj[3], obj[4])

    def fetch_all_created_objects(self) -> list[CreatedObject]:
        cursor = self.create_cursor()
        sql_query = "SELECT * FROM created_object"
        cursor.execute(sql_query)
        objs = cursor.fetchall()
        return [CreatedObject(o[0], DISCORD_OBJECTS[o[1]], o[2], o[3], o[4]) for o in objs]

    def delete_created_object(self, id: int) -> None:
        cursor = self.create_cursor()
        cursor.execute("DELETE FROM created_object WHERE id = ?", (id,))
        self.connection.commit()