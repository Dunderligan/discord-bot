import logging

import discord
from discord.ext import commands

from discord_wrappers.commands import register_commands
from discord_wrappers.discord_handler import DiscordHandler

logger = logging.getLogger(__name__)


class Bot:
    def __init__(self, discord_token: str, discord_server_id: int, interface: DiscordHandler):
        self.discord_token = discord_token
        self.guild: discord.Guild = discord.Object(discord_server_id)
        self.interface = interface

        intents = discord.Intents.default()
        intents.message_content = True
        intents.members = True
        self.bot: commands.Bot = commands.Bot(command_prefix=None, intents=intents)
        self.bot.setup_hook = self._setup_hook
        register_commands(self.bot, self.guild, self.interface)

    async def _setup_hook(self) -> None:
        """Called once when the bot is ready."""
        await self.bot.tree.sync(guild=self.guild)
        logger.info("Logged in as %s", self.bot.user)

    async def _start_bot(self) -> None:
        await self.bot.start(self.discord_token)

    def get_tasks(self):
        return [self._start_bot()]
