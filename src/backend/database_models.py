from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum


class DiscordObjectType(StrEnum):
    ROLE = "role"
    CATEGORY = "category"
    TEXT_CHANNEL = "text_channel"
    VOICE_CHANNEL = "voice_channel"


@dataclass
class CreatedObject:
    """A Discord object created by the bot, and the season/division/team it belongs to.

    division_id and team_id are optional: not every object belongs to a division or team.
    """

    id: int
    type: DiscordObjectType
    season_id: str
    division_id: str | None
    team_id: str | None


@dataclass
class Checkin:
    """Links a Discord user to a player for a specific season."""

    season_id: str
    discord_id: int
    player_id: str
    battletag: str
    checked_in_at: datetime
