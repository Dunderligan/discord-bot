from discord import Guild

from backend.backend_client import Backend
from discord_wrappers import edit_guild
from discord_wrappers.object_registry import DiscordObjectRegistry
from models import Division, Season

INFO_CHANNELS = [
    "spelschema",
    "tabell",
    "information",
    "spelartrupper",
    "rapportera-bans",
]


class SeasonSetup:
    """Operations that delete old season objects and create new ones."""

    def __init__(self, backend: Backend):
        self.backend = backend

    async def clear_old_objects(self, guild: Guild, old_ids: list[int]) -> None:
        for id in old_ids:
            await edit_guild.delete_from_id(guild, id)
            self.backend.forget_created_object(id)

    async def create_division_info_category(
        self, guild: Guild, season: Season, division: Division
    ) -> None:
        div_short_name = (
            "div" + division.slug
            if division.slug.isdigit()
            else "ds"
            if division.slug == "dunderserien"
            else "???"
        )
        suffix = f"{div_short_name}-s{season.slug[-1]}"
        registry = DiscordObjectRegistry(self.backend, guild)

        category = await registry.create_category(
            f"{season.name} - {division.name}", {}, season.id, division.id
        )
        for channel_name in INFO_CHANNELS:
            await registry.create_text_channel(
                category,
                f"{channel_name}-{suffix}",
                {},
                season.id,
                division.id,
            )
