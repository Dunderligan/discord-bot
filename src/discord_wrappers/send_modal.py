from discord import Interaction
from discord.ui import Label, Modal, TextInput


class TextInputModal(Modal, title="Placeholder"):
    def __init__(self, label: str, description: str, placeholder: str):
        super().__init__(timeout=600)
        self.input = Label(
            text=label,
            description=description,
            component=TextInput(placeholder=placeholder, required=True),
        )
        self.add_item(self.input)
        self.value: str | None = None
        self.submit_interaction: Interaction | None = None

    async def on_submit(self, interaction: Interaction):
        self.value = self.input.component.value
        self.submit_interaction = interaction
        await interaction.response.send_message("Försöker checka in...", ephemeral=True)
        self.stop()

    async def on_error(self, interaction: Interaction, error: Exception):
        print(error)
        await interaction.response.send_message("Något gick fel. Kontakta admin.")
        return await super().on_error(interaction, error)


async def ask_for_battletag(interaction: Interaction) -> tuple[Interaction, str] | None:
    """Returns the interaction from the submitted modal alongside the battletag,
    or None if the modal was never submitted."""
    modal = TextInputModal(
                "Battletag",
                "Mata in din battletag på formatet Spelare#00000",
                "Spelare#00000",
            )
    await interaction.response.send_modal(modal)
    await modal.wait()
    if modal.submit_interaction is None or modal.value is None:
        return None
    return modal.submit_interaction, modal.value.strip()
