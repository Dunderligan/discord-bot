import logging

import discord
from discord.ext import commands

logger = logging.getLogger(__name__)


def register(bot: commands.Bot, guild: discord.Object, handler) -> None:
    @bot.tree.command(
        description="Check in to the current season of Dunderligan.", guild=guild
    )
    async def checkin(interaction: discord.Interaction):
        """Asks the user for their battletag, and then tries to check them in."""
        logger.info("Received checkin command from %s", interaction.user)
        await handler.checkin_user(interaction)
