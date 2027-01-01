"""
Script defining an interface towards the Dunderligan API. 
Currently keeps track of both Response-types and the specific
requests the bot will make towards the API, might be separated in the
future if there are many added response types.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from backend.network import Network
from models import Division, Player, Season


@dataclass
class CheckinResponse:
    discord_id: str
    checked_in_at: datetime
    player: Player

    @classmethod
    def from_json(cls, json: dict) -> CheckinResponse:
        return cls(
            json["discordId"],
            datetime.fromisoformat(json["checkedInAt"]),
            Player.from_json(json["player"]),
        )


@dataclass
class SeasonResponse:
    seasons: list[Season]

    @classmethod
    def from_json(cls, json: dict) -> SeasonResponse:
        return cls([Season.from_json(s) for s in json["seasons"]])


@dataclass
class DivisionResponse:
    division: Division

    @classmethod
    def from_json(cls, json: dict) -> DivisionResponse:
        return cls(Division.from_json(json))


class DunderliganAPI:
    def __init__(self, api_endpoint: str, api_key: str):
        self.network: Network = Network(
            api_endpoint, api_key
        )

    def checkin_player(
        self, season_id: str, discord_id: int, battletag: str
    ) -> CheckinResponse:
        return self.network.post(
            f"checkin/{season_id}/{discord_id}",
            {"battletag": battletag},
            CheckinResponse,
        )

    def get_checkin(self, season_id: str, discord_id: int) -> CheckinResponse:
        return self.network.get(f"checkin/{season_id}/{discord_id}", CheckinResponse)

    def get_seasons(self) -> list[Season]:
        response: SeasonResponse = self.network.get("season", SeasonResponse)
        return response.seasons

    def get_division(self, division_id: str) -> Division:
        response: DivisionResponse = self.network.get(
            f"division/{division_id}", DivisionResponse
        )
        return response.division
