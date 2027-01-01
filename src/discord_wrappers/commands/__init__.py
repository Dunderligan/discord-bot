from __future__ import annotations

from discord.ext import commands
import discord

from discord_wrappers.commands import checkin, errors, ping, settings, setup


def register_commands(
    bot: commands.Bot, guild: discord.Object, handler
) -> None:
    """Registers all slash commands. Each feature registers its own commands."""
    ping.register(bot, guild)
    checkin.register(bot, guild, handler)
    setup.register(bot, guild, handler)
    settings.register(bot, guild, handler)
    errors.register(bot)
