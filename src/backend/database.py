import enum
import sqlite3

import backend.sqlite_database as sqlite_database
from backend.database_models import Checkin, CreatedObject


class Settings(enum.Enum):
    CURRENT_SEASON_ID = "current_season_id"
    ADMIN_ROLE_ID = "admin_role_id"
    CAPTAIN_ROLE_ID = "captain_role_id"
    OBSERVER_ROLE_ID = "observer_role_id"


class CreatedObjects(enum.Enum):
    ROLE = "role"
    TEXT_CHANNEL = "text_channel"
    VOICE_CHANNEL = "voice_channel"
    CATEGORY = "category"


class DatabaseAbstraction:
    def __init__(self, db_path: str):
        self.connection = sqlite_database.Connection(db_path)
        self.types = {}
        self.types[CreatedObjects.ROLE] = self.connection.fetch_discord_object(type=CreatedObjects.ROLE.value)
        self.types[CreatedObjects.TEXT_CHANNEL] = self.connection.fetch_discord_object(type=CreatedObjects.TEXT_CHANNEL.value)
        self.types[CreatedObjects.VOICE_CHANNEL] = self.connection.fetch_discord_object(type=CreatedObjects.VOICE_CHANNEL.value)
        self.types[CreatedObjects.CATEGORY] = self.connection.fetch_discord_object(type=CreatedObjects.CATEGORY.value)

    def get_team_role_ids(self, season_id: str, team_ids: list[str]) -> dict[str, int]:
        """Returns the role id for each team id. Teams without a stored role are left out."""
        role_ids: dict[str, int] = {}
        for team_id in team_ids:
            try:
                role = self.connection.fetch_created_object(self.types[CreatedObjects.ROLE].id, season_id, team_id=team_id)
                role_ids[team_id] = role.id
            except sqlite3.DatabaseError as e:
                print(f"Couldn't find role with season_id {season_id} and team_id {team_id}: {e}")
        return role_ids

    def get_created_objects(self) -> list[CreatedObject]:
        return self.connection.fetch_all_created_objects()

    def delete_created_object(self, id: int) -> None:
        self.connection.delete_created_object(id)

    def store_checkin(self, checkin: Checkin) -> None:
        self.connection.upsert_checkin(checkin)

    def get_setting(self, setting: Settings) -> str | None:
        return self.connection.fetch_setting(setting.value)

    def store_setting(self, setting: Settings, value: str) -> None:
        self.connection.upsert_setting(setting.value, value)

    def store_role_id(self, role_id: int, season_id: str, division_id: str, team_id: str | None) -> None:
        self.connection.insert_created_object(CreatedObject(
            role_id,
            self.types[CreatedObjects.ROLE],
            season_id,
            division_id,
            team_id  
        ))

    def store_text_channel_id(self, channel_id: int, season_id: str, division_id: str, team_id: str | None) -> None:
        self.connection.insert_created_object(CreatedObject(
            channel_id,
            self.types[CreatedObjects.TEXT_CHANNEL],
            season_id,
            division_id,
            team_id  
        ))

    def store_voice_channel_id(self, channel_id: int, season_id: str, division_id: str, team_id: str | None) -> None:
        self.connection.insert_created_object(CreatedObject(
            channel_id,
            self.types[CreatedObjects.VOICE_CHANNEL],
            season_id,
            division_id,
            team_id  
        ))

    def store_category_id(self, category_id: int, season_id: str, division_id: str) -> None:
        self.connection.insert_created_object(CreatedObject(
            category_id,
            self.types[CreatedObjects.CATEGORY],
            season_id,
            division_id,
            None  
        ))