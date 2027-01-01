from backend.database import Database
from backend.database_models import Checkin
from backend.dunderligan_api import CheckinResponse, DunderliganAPI
from backend.network import RejectedRequest


class CheckinService:
    def __init__(self, api: DunderliganAPI, database: Database):
        self.api = api
        self.database = database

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
