from __future__ import annotations

import logging

from discord import Interaction, SelectOption
from discord.ui import Label, Modal, Select, TextInput

import messages

logger = logging.getLogger(__name__)


class _BaseModal(Modal):
    def __init__(self, *, title: str, submitting_message: str | None):
        super().__init__(timeout=600, title=title)
        self.submitting_message = submitting_message
        self.value: str | None = None
        self.submit_interaction: Interaction | None = None

    async def _acknowledge(self, interaction: Interaction) -> None:
        self.submit_interaction = interaction
        if self.submitting_message is not None:
            await interaction.response.send_message(self.submitting_message, ephemeral=True)
        else:
            await interaction.response.defer()
        self.stop()

    async def on_error(self, interaction: Interaction, error: Exception) -> None:
        logger.error("Modal submission failed", exc_info=error)
        if interaction.response.is_done():
            await interaction.followup.send(messages.UNEXPECTED_ERROR, ephemeral=True)
        else:
            await interaction.response.send_message(messages.UNEXPECTED_ERROR, ephemeral=True)


class TextInputModal(_BaseModal):
    def __init__(
        self,
        *,
        title: str,
        label: str,
        description: str,
        placeholder: str,
        submitting_message: str | None = None,
    ):
        super().__init__(title=title, submitting_message=submitting_message)
        self.input = Label(
            text=label,
            description=description,
            component=TextInput(placeholder=placeholder, required=True),
        )
        self.add_item(self.input)

    async def on_submit(self, interaction: Interaction) -> None:
        self.value = self.input.component.value
        await self._acknowledge(interaction)


class SelectionModal(_BaseModal):
    def __init__(
        self,
        *,
        title: str,
        label: str,
        description: str,
        placeholder: str,
        options: list[SelectOption],
        submitting_message: str | None = None,
    ):
        super().__init__(title=title, submitting_message=submitting_message)
        self.select = Select(placeholder=placeholder, options=options, required=True)
        self.input = Label(text=label, description=description, component=self.select)
        self.add_item(self.input)

    async def on_submit(self, interaction: Interaction) -> None:
        self.value = self.select.values[0]
        await self._acknowledge(interaction)


async def _ask(interaction: Interaction, modal: _BaseModal) -> tuple[Interaction, str] | None:
    await interaction.response.send_modal(modal)
    await modal.wait()
    if modal.submit_interaction is None or modal.value is None:
        return None
    return modal.submit_interaction, modal.value.strip()


async def ask_for_text(
    interaction: Interaction,
    *,
    title: str,
    label: str,
    description: str,
    placeholder: str,
    submitting_message: str | None = None,
) -> tuple[Interaction, str] | None:
    """Asks the user for text and returns the submitted interaction and value,
    or None if the modal was never submitted."""
    return await _ask(
        interaction,
        TextInputModal(
            title=title,
            label=label,
            description=description,
            placeholder=placeholder,
            submitting_message=submitting_message,
        ),
    )


async def ask_for_selection(
    interaction: Interaction,
    *,
    title: str,
    label: str,
    description: str,
    placeholder: str,
    options: list[SelectOption],
    submitting_message: str | None = None,
) -> tuple[Interaction, str] | None:
    """Asks the user to select an option and returns the submitted interaction and value,
    or None if the modal was never submitted."""
    return await _ask(
        interaction,
        SelectionModal(
            title=title,
            label=label,
            description=description,
            placeholder=placeholder,
            options=options,
            submitting_message=submitting_message,
        ),
    )


async def ask_for_battletag(interaction: Interaction) -> tuple[Interaction, str] | None:
    return await ask_for_text(
        interaction,
        title=messages.BATTLETAG_TITLE,
        label=messages.BATTLETAG_LABEL,
        description=messages.BATTLETAG_DESCRIPTION,
        placeholder=messages.BATTLETAG_PLACEHOLDER,
        submitting_message=messages.CHECKIN_SUBMITTING,
    )
