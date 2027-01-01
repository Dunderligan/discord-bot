import logging

import discord
from discord.ext import commands

import messages

logger = logging.getLogger(__name__)


def register(bot: commands.Bot, guild: discord.Object) -> None:
    @bot.tree.command(description="Replies with Pong!", guild=guild)
    async def ping(interaction: discord.Interaction):
        """A simple command that replies with Pong! when the user types /ping."""
        logger.info("Received ping command from %s", interaction.user)
        latency_ms = round(bot.latency * 1000)
        await interaction.response.send_message(messages.pong(latency_ms))
