from backend.checkins import CheckinService
from backend.created_objects import CreatedObjectStore
from backend.database import Database
from backend.database_models import CreatedObject, DiscordObjectType
from backend.dunderligan_api import CheckinResponse, DunderliganAPI
from backend.settings import SettingsStore
from config import Config
from models import Division, Player, Season


class Backend:
    """Facade for all access to the website API and the database."""

    def __init__(self, config: Config):
        self.database = Database(config.database_path)
        self.api = DunderliganAPI(
            config.dunderligan_api_endpoint, config.dunderligan_api_key
        )
        self.settings = SettingsStore(self.database)
        self._checkins = CheckinService(self.api, self.database)
        self._created_objects = CreatedObjectStore(self.database)

    def checkin_player(self, season_id: str, discord_id: int, battletag: str) -> CheckinResponse:
        return self._checkins.checkin_player(season_id, discord_id, battletag)

    def store_checkin(self, season_id: str, discord_id: int, checkin: CheckinResponse) -> None:
        self._checkins.store_checkin(season_id, discord_id, checkin)

    def get_tasks(self):
        return []

    def get_player_role_ids(self, season_id: str, player: Player) -> dict[str, int]:
        return self._created_objects.get_team_role_ids(
            season_id, [membership.roster.id for membership in player.memberships]
        )

    def get_seasons(self) -> list[Season]:
        return self.api.get_seasons()

    def get_season(self, season_id: str) -> Season | None:
        return next((s for s in self.api.get_seasons() if s.id == season_id), None)

    def get_division(self, division_id: str) -> Division:
        return self.api.get_division(division_id)

    def store_created_object(
        self,
        object_id: int,
        object_type: DiscordObjectType,
        season_id: str,
        division_id: str | None = None,
        team_id: str | None = None,
    ) -> None:
        self._created_objects.store(object_id, object_type, season_id, division_id, team_id)

    def get_created_objects(self) -> list[CreatedObject]:
        return self._created_objects.get_all()

    def get_old_object_ids(self) -> list[int]:
        return self._created_objects.get_ids()

    def forget_created_object(self, id: int) -> None:
        self._created_objects.forget(id)
