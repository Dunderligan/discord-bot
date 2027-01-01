from datetime import datetime, timedelta

import discord
from discord.ext import commands

import messages


def register(bot: commands.Bot, guild: discord.Object) -> None:
    @bot.tree.command(description="Replies with Pong!", guild=guild)
    async def ping(interaction: discord.Interaction):
        """A simple command that replies with Pong! when the user types /ping."""
        print(f"Received ping command from {interaction.user}")
        response_time: timedelta = datetime.now().astimezone() - interaction.created_at
        await interaction.response.send_message(
            messages.pong(round(response_time.total_seconds(), 2))
        )
