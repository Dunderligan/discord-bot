import re
from dataclasses import dataclass

from discord import Guild, Role

from backend.backend_client import Backend
from discord_wrappers import edit_guild
from discord_wrappers.object_registry import DiscordObjectRegistry
from discord_wrappers.overrides import OverrideManager
from models import Division, Roster, Season

INFO_CHANNELS = [
    "spelschema",
    "tabell",
    "information",
    "spelartrupper",
    "rapportera-bans",
]
CAPTAIN_WRITE_CHANNEL = "rapportera-bans"
TEAM_VOICE_USER_LIMIT = 5
CHANNEL_NAME_MAX_LENGTH = 100
ROLE_NAME_MAX_LENGTH = 100


@dataclass(frozen=True)
class SetupRoles:
    captain: Role
    observer: Role


def channel_name(name: str) -> str:
    """Converts a team name into a valid Discord channel name."""
    normalized = re.sub(r"\s+", "-", name.strip().lower())
    normalized = re.sub(r"[^\w-]", "", normalized)
    normalized = re.sub(r"-+", "-", normalized).strip("-")
    return normalized[:CHANNEL_NAME_MAX_LENGTH] or "lag"


def voice_channel_name(name: str) -> str:
    """Voice channels keep their full team name, including spaces and capitalization."""
    return name.strip()[:CHANNEL_NAME_MAX_LENGTH] or "Lag"


def division_slug_name(division: Division) -> str:
    if division.slug.isdigit():
        return f"div{division.slug}"
    if division.slug == "dunderserien":
        return "ds"
    return division.slug


def short_season_slug(slug: str) -> str:
    if len(slug) <= 1:
        return slug
    return f"{slug[0]}{slug[-1]}"


def role_name(name: str) -> str:
    return name.strip()[:ROLE_NAME_MAX_LENGTH] or "Lag"


def division_rosters(division: Division) -> list[Roster]:
    """Returns the unique rosters in a division, in API order."""
    rosters: list[Roster] = []
    seen: set[str] = set()
    for group in division.groups:
        for roster in group.rosters:
            if roster.id in seen:
                continue
            seen.add(roster.id)
            rosters.append(roster)
    return rosters


class SeasonSetup:
    """Operations that delete old season objects and create new ones."""

    def __init__(self, backend: Backend):
        self.backend = backend

    def get_roles(self, guild: Guild) -> SetupRoles | None:
        """Returns the configured captain/observer roles, or None if any is missing."""
        role_ids = (
            self.backend.settings.captain_role_id,
            self.backend.settings.observer_role_id,
        )
        roles = [guild.get_role(role_id) if role_id is not None else None for role_id in role_ids]
        if any(role is None for role in roles):
            return None
        return SetupRoles(*roles)

    async def clear_old_objects(self, guild: Guild, old_ids: list[int]) -> None:
        for id in old_ids:
            await edit_guild.delete_from_id(guild, id)
            self.backend.forget_created_object(id)

    async def create_season(
        self,
        guild: Guild,
        season: Season,
        divisions: list[Division],
        roles: SetupRoles,
    ) -> None:
        team_roles = await self.create_team_roles(guild, season, divisions)
        for division in divisions:
            await self.create_division_info_category(guild, season, division, team_roles, roles)
            await self.create_division_team_text_channels(
                guild, season, division, team_roles, roles
            )
            await self.create_division_team_voice_channels(
                guild, season, division, team_roles, roles
            )

    async def create_team_roles(
        self, guild: Guild, season: Season, divisions: list[Division]
    ) -> dict[str, Role]:
        """Creates one role per team before any channels or categories are created."""
        registry = DiscordObjectRegistry(self.backend, guild)
        team_roles: dict[str, Role] = {}
        for division in divisions:
            for roster in division_rosters(division):
                if roster.id in team_roles:
                    continue
                team_roles[roster.id] = await registry.create_role(
                    role_name(roster.name),
                    season.id,
                    division.id,
                    roster.id,
                )
        return team_roles

    async def create_division_info_category(
        self,
        guild: Guild,
        season: Season,
        division: Division,
        team_roles: dict[str, Role],
        roles: SetupRoles,
    ) -> None:
        suffix = f"{division_slug_name(division)}-{short_season_slug(season.slug)}"
        registry = DiscordObjectRegistry(self.backend, guild)
        overwrites = OverrideManager(guild)
        teams = [team_roles[roster.id] for roster in division_rosters(division)]

        category = await registry.create_category(
            f"{season.name} - {division.name}",
            overwrites.build(view=[roles.observer, *teams]),
            season.id,
            division.id,
        )
        for name in INFO_CHANNELS:
            if name == CAPTAIN_WRITE_CHANNEL:
                channel_overwrites = overwrites.build(
                    read=[roles.observer, *teams],
                    write=[roles.captain],
                )
            else:
                channel_overwrites = overwrites.build(
                    read=[roles.observer, *teams],
                )
            await registry.create_text_channel(
                category,
                f"{name}-{suffix}",
                channel_overwrites,
                season.id,
                division.id,
            )

    async def create_division_team_text_channels(
        self,
        guild: Guild,
        season: Season,
        division: Division,
        team_roles: dict[str, Role],
        roles: SetupRoles,
    ) -> None:
        registry = DiscordObjectRegistry(self.backend, guild)
        overwrites = OverrideManager(guild)
        teams = [team_roles[roster.id] for roster in division_rosters(division)]

        category = await registry.create_category(
            f"{season.name} - {division.name} - Klubbhus",
            overwrites.build(view=teams),
            season.id,
            division.id,
        )
        for roster in division_rosters(division):
            team_role = team_roles[roster.id]
            other_teams = [role for role in teams if role.id != team_role.id]
            await registry.create_text_channel(
                category,
                channel_name(roster.name),
                overwrites.build(
                    deny=other_teams,
                    write=[team_role],
                ),
                season.id,
                division.id,
                roster.id,
            )

    async def create_division_team_voice_channels(
        self,
        guild: Guild,
        season: Season,
        division: Division,
        team_roles: dict[str, Role],
        roles: SetupRoles,
    ) -> None:
        registry = DiscordObjectRegistry(self.backend, guild)
        overwrites = OverrideManager(guild)
        teams = [team_roles[roster.id] for roster in division_rosters(division)]

        category = await registry.create_category(
            f"{season.name} - {division.name} - Röstkanaler",
            overwrites.build(view=teams),
            season.id,
            division.id,
        )
        for roster in division_rosters(division):
            team_role = team_roles[roster.id]
            other_teams = [role for role in teams if role.id != team_role.id]
            await registry.create_voice_channel(
                category,
                voice_channel_name(roster.name),
                overwrites.build(
                    deny=other_teams,
                    voice=[team_role],
                ),
                season.id,
                division.id,
                roster.id,
                TEAM_VOICE_USER_LIMIT,
            )
