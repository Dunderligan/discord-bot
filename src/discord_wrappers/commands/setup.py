import logging

import discord
from discord.ext import commands

logger = logging.getLogger(__name__)


def register(bot: commands.Bot, guild: discord.Object, handler) -> None:
    @bot.tree.command(
        description="Setup up discord channels for current season of Dunderligan.",
        guild=guild,
    )
    async def setup(interaction: discord.Interaction):
        """Creates categories, channels, and roles for current season."""
        logger.info("Received setup command from %s", interaction.user)
        await handler.setup(interaction)
