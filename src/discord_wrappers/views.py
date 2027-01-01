from discord import ButtonStyle, Interaction, SelectOption
from discord.ui import Button, Select, View, button

import messages
from models import Season

MAX_SELECT_OPTIONS = 25


class ConfirmView(View):
    def __init__(self):
        super().__init__(timeout=60)
        self.confirmed: bool = False

    @button(label=messages.CONFIRM_DELETE, style=ButtonStyle.danger)
    async def confirm(self, interaction: Interaction, button: Button) -> None:
        self.confirmed = True
        await interaction.response.edit_message(view=None)
        self.stop()

    @button(label=messages.CONFIRM_CANCEL, style=ButtonStyle.secondary)
    async def cancel(self, interaction: Interaction, button: Button) -> None:
        await interaction.response.edit_message(view=None)
        self.stop()


class SeasonSelectView(View):
    def __init__(self, seasons: list[Season]):
        super().__init__(timeout=120)
        self.season_id: str | None = None
        # the API returns the oldest season first
        newest_seasons = list(reversed(seasons))[:MAX_SELECT_OPTIONS]
        self.select: Select = Select(
            placeholder=messages.SEASON_SELECT_PLACEHOLDER,
            options=[SelectOption(label=s.name[:100], value=s.id) for s in newest_seasons],
        )
        self.select.callback = self._on_select
        self.add_item(self.select)

    async def _on_select(self, interaction: Interaction) -> None:
        self.season_id = self.select.values[0]
        await interaction.response.edit_message(view=None)
        self.stop()
