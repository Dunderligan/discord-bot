from asyncio import sleep
from collections.abc import Awaitable, Callable
from typing import TypeVar

from discord import (
    CategoryChannel,
    Forbidden,
    Guild,
    Member,
    NotFound,
    PermissionOverwrite,
    Role,
    TextChannel,
    VoiceChannel,
)

RATE_LIMIT_DELAY_SECONDS = 0.2

T = TypeVar("T")


class MissingPermissions(Exception):
    """Raised when the bot lacks the Discord permissions needed for an action."""


async def _call(action: Callable[[], Awaitable[T]], error_message: str) -> T:
    try:
        await sleep(RATE_LIMIT_DELAY_SECONDS)
        return await action()
    except Forbidden as e:
        raise MissingPermissions(error_message) from e


def _validate_overwrites(overwrites: dict[Role, PermissionOverwrite]) -> None:
    if not isinstance(overwrites, dict):
        raise TypeError(f"Received overwrites in invalid format: {overwrites}")


async def give_member_roles(member: Member, roles: list[Role]) -> None:
    """Gives member roles in list, assuming bot has sufficient permissions."""
    await _call(
        lambda: member.add_roles(*roles),
        f"Bot lacking permissions to give user {member.name} roles.",
    )


async def rename_member(member: Member, nickname: str | None = None) -> None:
    """Renames member to given nickname, assuming bot has sufficient permissions.
    If nickname is None, then the nickname will be cleared."""
    if nickname is not None:
        # trims nickname so it doesn't exceed 32 character limit
        nickname = nickname[:32]
    await _call(
        lambda: member.edit(nick=nickname),
        f"Bot lacking permissions to rename user {member.name}",
    )


async def create_text_channel(
    category: CategoryChannel,
    name: str,
    overwrites: dict[Role, PermissionOverwrite],
) -> TextChannel:
    """Creates a text channel within the given category."""
    _validate_overwrites(overwrites)
    return await _call(
        lambda: category.create_text_channel(name=name, overwrites=overwrites),
        "Bot lacking permissions to create text channel",
    )


async def create_voice_channel(
    category: CategoryChannel,
    name: str,
    overwrites: dict[Role, PermissionOverwrite],
    user_limit: int = 0,
) -> VoiceChannel:
    """Creates a voice channel within the given category."""
    _validate_overwrites(overwrites)
    return await _call(
        lambda: category.create_voice_channel(
            name=name, overwrites=overwrites, user_limit=user_limit
        ),
        "Bot lacking permissions to create voice channel",
    )


async def create_category_channel(
    guild: Guild,
    name: str,
    overwrites: dict[Role, PermissionOverwrite],
) -> CategoryChannel:
    """Creates a category channel in the given guild."""
    _validate_overwrites(overwrites)
    return await _call(
        lambda: guild.create_category(name=name, overwrites=overwrites),
        "Bot lacking permissions to create category",
    )


async def create_role(guild: Guild, name: str) -> Role:
    """Creates a role in the given guild."""
    return await _call(
        lambda: guild.create_role(name=name, hoist=True, mentionable=True),
        "Bot lacking permissions to create role",
    )


async def delete_object(obj) -> None:
    """Deletes a Discord object. Does nothing if it's already gone."""
    await sleep(RATE_LIMIT_DELAY_SECONDS)
    try:
        await obj.delete()
    except NotFound:
        print(f"Object with id {obj.id} is already deleted.")
    except Forbidden as e:
        raise MissingPermissions(f"Bot lacking permissions to delete {obj.name}") from e


async def delete_from_id(guild: Guild, id: int) -> None:
    """Deletes a role, channel, or category from the guild. Does nothing if it's already gone."""
    obj = guild.get_channel(id) or guild.get_role(id)
    if obj is None:
        print(f"Object with id {id} is already deleted.")
        return
    await delete_object(obj)
