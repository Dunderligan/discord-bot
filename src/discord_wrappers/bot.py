import traceback
from datetime import datetime, timedelta

import discord
from discord.ext import commands

from discord_wrappers.discord_client import DiscordHandler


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
        self._add_commands()

    async def _setup_hook(self) -> None:
        """Called once when the bot is ready."""
        await self.bot.tree.sync(guild=self.guild)
        print(f"We have logged in as {self.bot.user}")

    async def _start_bot(self) -> None:
        await self.bot.start(self.discord_token)

    def _add_commands(self):
        @self.bot.tree.command(description="Replies with Pong!", guild=self.guild)
        async def ping(interaction: discord.Interaction):
            """A simple command that replies with Pong! when the user types /ping."""
            print(f"Received ping command from {interaction.user}")
            response_time: timedelta = datetime.now().astimezone() - interaction.created_at
            await interaction.response.send_message(f"Ponged 🏓 in {round(response_time.total_seconds(), 2)} seconds")

        @self.bot.tree.command(description="Check in to the current season of Dunderligan.", guild=self.guild)
        async def checkin(interaction: discord.Interaction):
            """Asks the user for their battletag, and then tries to check them in."""
            print(f"Recieved checkin command from {interaction.user}")
            await self.interface.checkin_user(interaction)

        @self.bot.tree.command(description="Setup up discord channels for current season of Dunderligan.", guild=self.guild)
        async def setup(interaction: discord.Interaction):
            """Creates categories, channels, and roles for current season."""
            print(f"Recieved setup command from user {interaction.user}")
            await self.interface.setup(interaction)

        @self.bot.tree.command(description="Choose the current season of Dunderligan.", guild=self.guild)
        async def set_season(interaction: discord.Interaction):
            """Lets an admin choose which season checkin and setup should use."""
            print(f"Recieved set_season command from user {interaction.user}")
            await self.interface.set_season(interaction)

        @self.bot.tree.command(description="Choose which role can use the bot's admin commands.", guild=self.guild)
        async def set_admin_role(interaction: discord.Interaction, role: discord.Role):
            """Lets a server administrator choose the admin role."""
            print(f"Recieved set_admin_role command from user {interaction.user}")
            await self.interface.set_admin_role(interaction, role)

        @self.bot.tree.command(description="Choose which role captains receive at checkin.", guild=self.guild)
        async def set_captain_role(interaction: discord.Interaction, role: discord.Role):
            """Lets an admin choose the captain role."""
            print(f"Recieved set_captain_role command from user {interaction.user}")
            await self.interface.set_captain_role(interaction, role)

        @self.bot.tree.command(description="Choose which role observers have.", guild=self.guild)
        async def set_observer_role(interaction: discord.Interaction, role: discord.Role):
            """Lets an admin choose the observer role."""
            print(f"Recieved set_observer_role command from user {interaction.user}")
            await self.interface.set_observer_role(interaction, role)

        @self.bot.tree.error
        async def on_command_error(interaction: discord.Interaction, error: discord.app_commands.AppCommandError):
            """Makes sure that the user gets an answer even when something unexpected happens."""
            traceback.print_exception(error)
            message = "FEL: Något oväntat gick fel. Kontakta admin."
            try:
                if interaction.response.is_done():
                    await interaction.followup.send(message, ephemeral=True)
                else:
                    await interaction.response.send_message(message, ephemeral=True)
            except discord.HTTPException as e:
                print(f"Couldn't tell {interaction.user} about the error: {e}")

    def get_tasks(self):
        return [self._start_bot()]