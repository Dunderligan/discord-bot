import enum

from backend.database import Database


class Settings(enum.Enum):
    CURRENT_SEASON_ID = "current_season_id"
    ADMIN_ROLE_ID = "admin_role_id"
    CAPTAIN_ROLE_ID = "captain_role_id"
    OBSERVER_ROLE_ID = "observer_role_id"


class SettingsStore:
    """Typed access to values stored in the setting table."""

    def __init__(self, database: Database):
        self.database = database

    def _get_id(self, setting: Settings) -> int | None:
        value = self.database.get_setting(setting.value)
        return int(value) if value is not None else None

    def _set_id(self, setting: Settings, value: int) -> None:
        self.database.store_setting(setting.value, str(value))

    @property
    def current_season_id(self) -> str | None:
        return self.database.get_setting(Settings.CURRENT_SEASON_ID.value)

    @current_season_id.setter
    def current_season_id(self, value: str) -> None:
        self.database.store_setting(Settings.CURRENT_SEASON_ID.value, value)

    @property
    def admin_role_id(self) -> int | None:
        return self._get_id(Settings.ADMIN_ROLE_ID)

    @admin_role_id.setter
    def admin_role_id(self, value: int) -> None:
        self._set_id(Settings.ADMIN_ROLE_ID, value)

    @property
    def captain_role_id(self) -> int | None:
        return self._get_id(Settings.CAPTAIN_ROLE_ID)

    @captain_role_id.setter
    def captain_role_id(self, value: int) -> None:
        self._set_id(Settings.CAPTAIN_ROLE_ID, value)

    @property
    def observer_role_id(self) -> int | None:
        return self._get_id(Settings.OBSERVER_ROLE_ID)

    @observer_role_id.setter
    def observer_role_id(self, value: int) -> None:
        self._set_id(Settings.OBSERVER_ROLE_ID, value)
