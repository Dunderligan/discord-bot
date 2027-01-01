from discord import Interaction, Role

from backend.backend_client import Backend
from discord_wrappers.handlers.checkin import CheckinHandler
from discord_wrappers.handlers.settings import SettingsHandler
from discord_wrappers.handlers.setup import SetupHandler


class DiscordHandler:
    """Thin facade connecting slash commands to their feature handlers."""

    def __init__(self, backend: Backend):
        self._checkin = CheckinHandler(backend)
        self._setup = SetupHandler(backend)
        self._settings = SettingsHandler(backend)

    async def checkin_user(self, interaction: Interaction) -> None:
        await self._checkin.handle(interaction)

    async def setup(self, interaction: Interaction) -> None:
        await self._setup.handle(interaction)

    async def set_season(self, interaction: Interaction) -> None:
        await self._settings.set_season(interaction)

    async def set_admin_role(self, interaction: Interaction, role: Role) -> None:
        await self._settings.set_admin_role(interaction, role)

    async def set_captain_role(self, interaction: Interaction, role: Role) -> None:
        await self._settings.set_captain_role(interaction, role)

    async def set_observer_role(self, interaction: Interaction, role: Role) -> None:
        await self._settings.set_observer_role(interaction, role)

    def get_tasks(self):
        return []
