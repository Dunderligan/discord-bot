import traceback

import discord
from discord.ext import commands

import messages


def register(bot: commands.Bot) -> None:
    @bot.tree.error
    async def on_command_error(
        interaction: discord.Interaction, error: discord.app_commands.AppCommandError
    ):
        """Makes sure that the user gets an answer even when something unexpected happens."""
        traceback.print_exception(error)
        try:
            if interaction.response.is_done():
                await interaction.followup.send(messages.UNEXPECTED_ERROR, ephemeral=True)
            else:
                await interaction.response.send_message(
                    messages.UNEXPECTED_ERROR, ephemeral=True
                )
        except discord.HTTPException as e:
            print(f"Couldn't tell {interaction.user} about the error: {e}")
