import discord
from discord.ext import commands


def register(bot: commands.Bot, guild: discord.Object, handler) -> None:
    @bot.tree.command(
        description="Setup up discord channels for current season of Dunderligan.",
        guild=guild,
    )
    async def setup(interaction: discord.Interaction):
        """Creates categories, channels, and roles for current season."""
        print(f"Received setup command from user {interaction.user}")
        await handler.setup(interaction)
