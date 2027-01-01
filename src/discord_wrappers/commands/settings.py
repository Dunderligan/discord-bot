import logging

import discord
from discord.ext import commands

logger = logging.getLogger(__name__)


def register(bot: commands.Bot, guild: discord.Object, handler) -> None:
    @bot.tree.command(
        description="Choose the current season of Dunderligan.", guild=guild
    )
    async def set_season(interaction: discord.Interaction):
        """Lets an admin choose which season checkin and setup should use."""
        logger.info("Received set_season command from %s", interaction.user)
        await handler.set_season(interaction)

    @bot.tree.command(
        description="Choose which role can use the bot's admin commands.", guild=guild
    )
    async def set_admin_role(interaction: discord.Interaction, role: discord.Role):
        """Lets a server administrator choose the admin role."""
        logger.info("Received set_admin_role command from %s", interaction.user)
        await handler.set_admin_role(interaction, role)

    @bot.tree.command(
        description="Choose which role captains receive at checkin.", guild=guild
    )
    async def set_captain_role(interaction: discord.Interaction, role: discord.Role):
        """Lets an admin choose the captain role."""
        logger.info("Received set_captain_role command from %s", interaction.user)
        await handler.set_captain_role(interaction, role)

    @bot.tree.command(
        description="Choose which role observers have.", guild=guild
    )
    async def set_observer_role(interaction: discord.Interaction, role: discord.Role):
        """Lets an admin choose the observer role."""
        logger.info("Received set_observer_role command from %s", interaction.user)
        await handler.set_observer_role(interaction, role)
