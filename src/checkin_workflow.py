"""The check-in use case, independent of Discord interaction handling."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum, auto

from backend.backend_client import Backend
from backend.dunderligan_api import CheckinResponse
from backend.network import RejectedRequest, UnreachableAPI
from battletag import is_valid_battletag


class CheckinError(Enum):
    INVALID_BATTLETAG = auto()
    REJECTED = auto()
    UNREACHABLE = auto()


@dataclass
class CheckinOutcome:
    checkin: CheckinResponse | None = None
    error: CheckinError | None = None
    status_code: int | None = None
    detail: str | None = None


def check_in(backend: Backend, season_id: str, discord_id: int, battletag: str) -> CheckinOutcome:
    """Validates the battletag and checks the player in through the website API."""
    battletag = battletag.strip()
    if not is_valid_battletag(battletag):
        return CheckinOutcome(error=CheckinError.INVALID_BATTLETAG)
    try:
        checkin = backend.checkin_player(season_id, discord_id, battletag)
    except RejectedRequest as e:
        return CheckinOutcome(
            error=CheckinError.REJECTED,
            status_code=e.error_code,
            detail=f"Checkin rejected with status {e.error_code}: {e}",
        )
    except UnreachableAPI as e:
        return CheckinOutcome(error=CheckinError.UNREACHABLE, detail=str(e))
    return CheckinOutcome(checkin=checkin)
