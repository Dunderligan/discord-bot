import logging
from asyncio import Lock, to_thread
from collections import Counter

from discord import Interaction

import messages
from backend.backend_client import Backend
from backend.database_models import CreatedObject
from backend.network import RejectedRequest, UnreachableAPI
from discord_wrappers.admin_guard import require_admin
from discord_wrappers.season_setup import SeasonSetup
from discord_wrappers.views import ConfirmView
from models import Division, Season

logger = logging.getLogger(__name__)


class SetupHandler:
    def __init__(self, backend: Backend):
        self.backend = backend
        self.season_setup = SeasonSetup(backend)
        self._lock = Lock()

    async def handle(self, interaction: Interaction) -> None:
        await interaction.response.defer(ephemeral=True)
        if not await require_admin(interaction, self.backend):
            return
        if self._lock.locked():
            await interaction.edit_original_response(content=messages.SETUP_ALREADY_RUNNING)
            return
        async with self._lock:
            await self._run_setup(interaction)

    async def _run_setup(self, interaction: Interaction) -> None:
        season_id = self.backend.settings.current_season_id
        if season_id is None:
            await interaction.edit_original_response(content=messages.NO_SEASON)
            return

        # fetched before anything is deleted, so that an API error leaves the server untouched
        try:
            season: Season | None = await to_thread(self.backend.get_season, season_id)
        except (RejectedRequest, UnreachableAPI) as e:
            logger.error("Failed to fetch season %s: %s", season_id, e, exc_info=e)
            await interaction.edit_original_response(content=messages.UNREACHABLE_API)
            return
        if season is None or not season.divisions:
            await interaction.edit_original_response(content=messages.SETUP_UNKNOWN_SEASON)
            return

        # GET /season doesn't include rosters, so fetch every division before deleting anything
        try:
            divisions: list[Division] = [
                await to_thread(self.backend.get_division, division.id)
                for division in season.divisions
            ]
        except (RejectedRequest, UnreachableAPI) as e:
            logger.error(
                "Failed to fetch divisions for season %s: %s", season_id, e, exc_info=e
            )
            await interaction.edit_original_response(content=messages.UNREACHABLE_API)
            return

        roles = self.season_setup.get_roles(interaction.guild)
        if roles is None:
            await interaction.edit_original_response(content=messages.SETUP_MISSING_ROLES)
            return

        old_objects = self.backend.get_created_objects()
        old_ids = [obj.id for obj in old_objects]
        if interaction.channel_id in old_ids:
            await interaction.edit_original_response(
                content=messages.SETUP_RUN_IN_OTHER_CHANNEL
            )
            return

        view = ConfirmView()
        await interaction.edit_original_response(
            content=self._describe_setup(season, old_objects), view=view
        )
        await view.wait()
        if not view.confirmed:
            await interaction.edit_original_response(
                content=messages.SETUP_CANCELLED, view=None
            )
            return

        logger.info(
            "%s confirmed setup of %s, deleting %s objects",
            interaction.user,
            season.name,
            len(old_ids),
        )
        try:
            await interaction.edit_original_response(content=messages.SETUP_DELETING, view=None)
            await self.season_setup.clear_old_objects(interaction.guild, old_ids)
            await interaction.edit_original_response(content=messages.SETUP_CREATING)
            await self.season_setup.create_season(
                interaction.guild, season, divisions, roles
            )
        except Exception as e:
            logger.exception("Setup of %s failed", season.name)
            await interaction.edit_original_response(content=messages.setup_failed(e))
            return
        logger.info("Completed setup of %s", season.name)
        await interaction.edit_original_response(content=messages.SETUP_DONE)

    def _describe_setup(self, season: Season, old_objects: list[CreatedObject]) -> str:
        if not old_objects:
            return messages.setup_confirm_no_deletions(season)
        counts = Counter(obj.type.value for obj in old_objects)
        return messages.setup_confirm_with_deletions(season, counts)
