import logging

import discord
from discord.ext import commands

import messages

logger = logging.getLogger(__name__)


def register(bot: commands.Bot) -> None:
    @bot.tree.error
    async def on_command_error(
        interaction: discord.Interaction, error: discord.app_commands.AppCommandError
    ):
        """Makes sure that the user gets an answer even when something unexpected happens."""
        logger.error("Unexpected error in command", exc_info=error)
        try:
            if interaction.response.is_done():
                await interaction.followup.send(messages.UNEXPECTED_ERROR, ephemeral=True)
            else:
                await interaction.response.send_message(
                    messages.UNEXPECTED_ERROR, ephemeral=True
                )
        except discord.HTTPException as e:
            logger.warning(
                "Couldn't tell %s about the error: %s", interaction.user, e, exc_info=e
            )
