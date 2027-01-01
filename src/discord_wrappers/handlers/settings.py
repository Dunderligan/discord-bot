from asyncio import to_thread

from discord import Interaction, Role

import messages
from backend.backend_client import Backend
from backend.network import RejectedRequest, UnreachableAPI
from discord_wrappers.admin_guard import require_admin
from discord_wrappers.views import SeasonSelectView
from models import Season


class SettingsHandler:
    def __init__(self, backend: Backend):
        self.backend = backend

    async def set_season(self, interaction: Interaction) -> None:
        if not await require_admin(interaction, self.backend):
            return
        await interaction.response.defer(ephemeral=True)
        try:
            seasons: list[Season] = await to_thread(self.backend.get_seasons)
        except (RejectedRequest, UnreachableAPI) as e:
            print(f"Failed to fetch seasons: {e}")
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
        print(f"{interaction.user} set current season to {season.name} ({season.id})")
        await interaction.edit_original_response(
            content=messages.season_selected(season), view=None
        )

    async def set_admin_role(self, interaction: Interaction, role: Role) -> None:
        if not interaction.user.guild_permissions.administrator:
            await interaction.response.send_message(
                messages.ADMIN_ROLE_ADMIN_ONLY, ephemeral=True
            )
            return
        if role.is_default():
            await interaction.response.send_message(
                messages.ADMIN_ROLE_EVERYONE, ephemeral=True
            )
            return
        self.backend.settings.admin_role_id = role.id
        print(f"{interaction.user} set admin role to {role.name} ({role.id})")
        await interaction.response.send_message(
            messages.admin_role_set(role.mention), ephemeral=True
        )

    async def set_captain_role(self, interaction: Interaction, role: Role) -> None:
        if not await require_admin(interaction, self.backend):
            return
        if not role.is_assignable():
            await interaction.response.send_message(
                messages.CAPTAIN_ROLE_NOT_ASSIGNABLE, ephemeral=True
            )
            return
        self.backend.settings.captain_role_id = role.id
        print(f"{interaction.user} set captain role to {role.name} ({role.id})")
        await interaction.response.send_message(
            messages.captain_role_set(role.mention), ephemeral=True
        )

    async def set_observer_role(self, interaction: Interaction, role: Role) -> None:
        if not await require_admin(interaction, self.backend):
            return
        if role.is_default():
            await interaction.response.send_message(
                messages.OBSERVER_ROLE_EVERYONE, ephemeral=True
            )
            return
        self.backend.settings.observer_role_id = role.id
        print(f"{interaction.user} set observer role to {role.name} ({role.id})")
        await interaction.response.send_message(
            messages.observer_role_set(role.mention), ephemeral=True
        )
