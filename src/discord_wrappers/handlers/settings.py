import logging
from asyncio import to_thread

from discord import Interaction, Role

import messages
from backend.backend_client import Backend
from backend.network import RejectedRequest, UnreachableAPI
from discord_wrappers.admin_guard import require_admin
from discord_wrappers.views import SeasonSelectView
from models import Season

logger = logging.getLogger(__name__)


class SettingsHandler:
    def __init__(self, backend: Backend):
        self.backend = backend

    async def set_season(self, interaction: Interaction) -> None:
        await interaction.response.defer(ephemeral=True)
        if not await require_admin(interaction, self.backend):
            return
        try:
            seasons: list[Season] = await to_thread(self.backend.get_seasons)
        except (RejectedRequest, UnreachableAPI) as e:
            logger.error("Failed to fetch seasons: %s", e, exc_info=e)
            await interaction.edit_original_response(content=messages.UNREACHABLE_API)
            return
        if not seasons:
            await interaction.edit_original_response(content=messages.NO_SEASONS_FOUND)
            return

        view = SeasonSelectView(seasons)
        await interaction.edit_original_response(
            content=messages.SEASON_SELECT_PROMPT, view=view
        )
        await view.wait()
        if view.season_id is None:
            await interaction.edit_original_response(
                content=messages.NO_SEASON_SELECTED, view=None
            )
            return

        self.backend.settings.current_season_id = view.season_id
        season = next(s for s in seasons if s.id == view.season_id)
        logger.info(
            "%s set current season to %s (%s)",
            interaction.user,
            season.name,
            season.id,
        )
        await interaction.edit_original_response(
            content=messages.season_selected(season), view=None
        )

    async def set_admin_role(self, interaction: Interaction, role: Role) -> None:
        await interaction.response.defer(ephemeral=True)
        if not interaction.user.guild_permissions.administrator:
            await interaction.edit_original_response(content=messages.ADMIN_ROLE_ADMIN_ONLY)
            return
        if role.is_default():
            await interaction.edit_original_response(content=messages.ADMIN_ROLE_EVERYONE)
            return
        self.backend.settings.admin_role_id = role.id
        logger.info("%s set admin role to %s (%s)", interaction.user, role.name, role.id)
        await interaction.edit_original_response(
            content=messages.admin_role_set(role.mention)
        )

    async def set_captain_role(self, interaction: Interaction, role: Role) -> None:
        await interaction.response.defer(ephemeral=True)
        if not await require_admin(interaction, self.backend):
            return
        if not role.is_assignable():
            await interaction.edit_original_response(
                content=messages.CAPTAIN_ROLE_NOT_ASSIGNABLE
            )
            return
        self.backend.settings.captain_role_id = role.id
        logger.info("%s set captain role to %s (%s)", interaction.user, role.name, role.id)
        await interaction.edit_original_response(
            content=messages.captain_role_set(role.mention)
        )

    async def set_observer_role(self, interaction: Interaction, role: Role) -> None:
        await interaction.response.defer(ephemeral=True)
        if not await require_admin(interaction, self.backend):
            return
        if role.is_default():
            await interaction.edit_original_response(
                content=messages.OBSERVER_ROLE_EVERYONE
            )
            return
        self.backend.settings.observer_role_id = role.id
        logger.info("%s set observer role to %s (%s)", interaction.user, role.name, role.id)
        await interaction.edit_original_response(
            content=messages.observer_role_set(role.mention)
        )
