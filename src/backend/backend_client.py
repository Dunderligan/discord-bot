from backend.database import DatabaseAbstraction, Settings
from backend.database_models import Checkin
from backend.dunderligan_api import CheckinResponse, DunderliganAPI
from backend.network import RejectedRequest
from config import Config
from models import Player, Season


class Backend:
    def __init__(self, config: Config):
        self.database = DatabaseAbstraction(config.database_path)
        self.api = DunderliganAPI(
            config.dunderligan_api_endpoint, config.dunderligan_api_key
        )

    def checkin_player(self, season_id: str, discord_id: int, battletag: str) -> CheckinResponse:
        """Checks in the player, or returns the existing checkin if this discord user already has one.
        A remaining 409 means that the battletag was checked in by another discord user."""
        try:
            return self.api.checkin_player(season_id, discord_id, battletag)
        except RejectedRequest as e:
            if e.error_code != 409:
                raise
        try:
            return self.api.get_checkin(season_id, discord_id)
        except RejectedRequest as e:
            if e.error_code == 404:
                raise RejectedRequest(409) from e
            raise

    def store_checkin(self, season_id: str, discord_id: int, checkin: CheckinResponse) -> None:
        self.database.store_checkin(
            Checkin(
                season_id,
                discord_id,
                checkin.player.id,
                checkin.player.battletag,
                checkin.checked_in_at,
            )
        )

    def get_tasks(self):
        return []

    def get_current_season_id(self) -> str | None:
        return self.database.get_setting(Settings.CURRENT_SEASON_ID)

    def set_current_season_id(self, season_id: str) -> None:
        self.database.store_setting(Settings.CURRENT_SEASON_ID, season_id)

    def get_admin_role_id(self) -> int | None:
        return self._get_id_setting(Settings.ADMIN_ROLE_ID)

    def set_admin_role_id(self, role_id: int) -> None:
        self.database.store_setting(Settings.ADMIN_ROLE_ID, str(role_id))

    def get_captain_role_id(self) -> int | None:
        return self._get_id_setting(Settings.CAPTAIN_ROLE_ID)

    def set_captain_role_id(self, role_id: int) -> None:
        self.database.store_setting(Settings.CAPTAIN_ROLE_ID, str(role_id))

    def get_observer_role_id(self) -> int | None:
        return self._get_id_setting(Settings.OBSERVER_ROLE_ID)

    def set_observer_role_id(self, role_id: int) -> None:
        self.database.store_setting(Settings.OBSERVER_ROLE_ID, str(role_id))

    def _get_id_setting(self, setting: Settings) -> int | None:
        value = self.database.get_setting(setting)
        return int(value) if value is not None else None

    def get_player_role_ids(self, season_id: str, player: Player) -> dict[str, int]:
        print(
            f"Searching for role for roster ids: {[t.roster.id for t in player.memberships]}"
        )
        return self.database.get_team_role_ids(
            season_id, [t.roster.id for t in player.memberships]
        )

    def get_seasons(self) -> list[Season]:
        return self.api.get_seasons()

    def get_season(self, season_id: str) -> Season | None:
        return next((s for s in self.api.get_seasons() if s.id == season_id), None)

    def store_created_channels(self, channels: list) -> None:
        self.database.store_created_channels(channels)

    def store_role_id(
        self, role_id: int, season_id: str, division_id: str, team_id: str | None
    ) -> None:
        self.database.store_role_id(role_id, season_id, division_id, team_id)

    def store_text_channel_id(
        self, channel_id: int, season_id: str, division_id: str, team_id: str | None
    ) -> None:
        self.database.store_text_channel_id(channel_id, season_id, division_id, team_id)

    def store_voice_channel_id(
        self, channel_id: int, season_id: str, division_id: str, team_id: str | None
    ) -> None:
        self.database.store_voice_channel_id(
            channel_id, season_id, division_id, team_id
        )

    def store_category_id(
        self, category_id: int, season_id: str, division_id: str
    ) -> None:
        self.database.store_category_id(category_id, season_id, division_id)

    def get_old_object_ids(self) -> list[int]:
        return [s.id for s in self.database.get_created_objects()]

    def forget_created_object(self, id: int) -> None:
        self.database.delete_created_object(id)