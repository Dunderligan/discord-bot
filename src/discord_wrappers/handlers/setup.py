import traceback
from asyncio import Lock, to_thread

from discord import Guild, Interaction

import messages
from backend.backend_client import Backend
from backend.network import RejectedRequest, UnreachableAPI
from discord_wrappers.admin_guard import require_admin
from discord_wrappers.season_setup import SeasonSetup
from discord_wrappers.views import ConfirmView
from models import Season

# leaves room for the rest of the message within the 2000 character limit
MAX_LISTED_NAMES_LENGTH = 1500


class SetupHandler:
    def __init__(self, backend: Backend):
        self.backend = backend
        self.season_setup = SeasonSetup(backend)
        self._lock = Lock()

    async def handle(self, interaction: Interaction) -> None:
        if not await require_admin(interaction, self.backend):
            return
        if self._lock.locked():
            await interaction.response.send_message(
                messages.SETUP_ALREADY_RUNNING, ephemeral=True
            )
            return
        async with self._lock:
            await self._run_setup(interaction)

    async def _run_setup(self, interaction: Interaction) -> None:
        await interaction.response.defer(ephemeral=True)

        season_id = self.backend.settings.current_season_id
        if season_id is None:
            await interaction.edit_original_response(content=messages.NO_SEASON)
            return

        # fetched before anything is deleted, so that an API error leaves the server untouched
        try:
            season: Season | None = await to_thread(self.backend.get_season, season_id)
        except (RejectedRequest, UnreachableAPI) as e:
            print(f"Failed to fetch season {season_id}: {e}")
            await interaction.edit_original_response(content=messages.UNREACHABLE_API)
            return
        if season is None or not season.divisions:
            await interaction.edit_original_response(content=messages.SETUP_UNKNOWN_SEASON)
            return

        old_ids = self.backend.get_old_object_ids()
        if interaction.channel_id in old_ids:
            await interaction.edit_original_response(
                content=messages.SETUP_RUN_IN_OTHER_CHANNEL
            )
            return

        view = ConfirmView()
        await interaction.edit_original_response(
            content=self._describe_setup(interaction.guild, season, old_ids), view=view
        )
        await view.wait()
        if not view.confirmed:
            await interaction.edit_original_response(
                content=messages.SETUP_CANCELLED, view=None
            )
            return

        print(f"{interaction.user} confirmed setup of {season.name}, deleting {len(old_ids)} objects")
        try:
            await interaction.edit_original_response(content=messages.SETUP_DELETING, view=None)
            await self.season_setup.clear_old_objects(interaction.guild, old_ids)
            await interaction.edit_original_response(content=messages.SETUP_CREATING)
            await self.season_setup.create_division_info_category(
                interaction.guild, season, season.divisions[0]
            )
        except Exception as e:
            traceback.print_exc()
            await interaction.edit_original_response(content=messages.setup_failed(e))
            return
        print(f"Completed setup of {season.name}")
        await interaction.edit_original_response(content=messages.SETUP_DONE)

    def _describe_setup(self, guild: Guild, season: Season, old_ids: list[int]) -> str:
        objects = [guild.get_channel(id) or guild.get_role(id) for id in old_ids]
        names = [obj.name for obj in objects if obj is not None]
        if not names:
            return messages.setup_confirm_no_deletions(season)
        return messages.setup_confirm_with_deletions(season, names, MAX_LISTED_NAMES_LENGTH)
