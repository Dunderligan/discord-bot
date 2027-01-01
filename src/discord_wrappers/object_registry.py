import logging
from typing import TypeVar

from discord import (
    CategoryChannel,
    Guild,
    PermissionOverwrite,
    Role,
    TextChannel,
    VoiceChannel,
)

from backend.backend_client import Backend
from backend.database_models import DiscordObjectType
from discord_wrappers import edit_guild

T = TypeVar("T")

logger = logging.getLogger(__name__)


class DiscordObjectRegistry:
    """Creates Discord objects and records them immediately, removing them if recording fails."""

    def __init__(self, backend: Backend, guild: Guild):
        self.backend = backend
        self.guild = guild

    async def create_category(
        self,
        name: str,
        overwrites: dict[Role, PermissionOverwrite],
        season_id: str,
        division_id: str | None = None,
    ) -> CategoryChannel:
        obj = await edit_guild.create_category_channel(self.guild, name, overwrites)
        await self._record(obj, DiscordObjectType.CATEGORY, season_id, division_id, None)
        return obj

    async def create_text_channel(
        self,
        category: CategoryChannel,
        name: str,
        overwrites: dict[Role, PermissionOverwrite],
        season_id: str,
        division_id: str | None = None,
        team_id: str | None = None,
    ) -> TextChannel:
        obj = await edit_guild.create_text_channel(category, name, overwrites)
        await self._record(obj, DiscordObjectType.TEXT_CHANNEL, season_id, division_id, team_id)
        return obj

    async def create_voice_channel(
        self,
        category: CategoryChannel,
        name: str,
        overwrites: dict[Role, PermissionOverwrite],
        season_id: str,
        division_id: str | None = None,
        team_id: str | None = None,
        user_limit: int = 0,
    ) -> VoiceChannel:
        obj = await edit_guild.create_voice_channel(category, name, overwrites, user_limit)
        await self._record(obj, DiscordObjectType.VOICE_CHANNEL, season_id, division_id, team_id)
        return obj

    async def create_role(
        self,
        name: str,
        season_id: str,
        division_id: str | None = None,
        team_id: str | None = None,
    ) -> Role:
        obj = await edit_guild.create_role(self.guild, name)
        await self._record(obj, DiscordObjectType.ROLE, season_id, division_id, team_id)
        return obj

    async def _record(
        self,
        obj: T,
        object_type: DiscordObjectType,
        season_id: str,
        division_id: str | None,
        team_id: str | None,
    ) -> None:
        try:
            self.backend.store_created_object(
                obj.id, object_type, season_id, division_id, team_id
            )
        except Exception:
            logger.exception(
                "Failed to record %s %s, deleting it", object_type.value, obj.id
            )
            try:
                await edit_guild.delete_object(obj, self.guild)
            except Exception:
                logger.exception(
                    "Failed to delete %s %s after recording failure",
                    object_type.value,
                    obj.id,
                )
            raise
