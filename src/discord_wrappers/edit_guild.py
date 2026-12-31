from asyncio import sleep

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


class MissingPermissions(Exception):
    """Raised when the bot lacks the Discord permissions needed for an action."""


async def give_member_roles(member: Member, roles: list[Role]) -> None:
    """Gives member roles in list, assuming bot has sufficient permissions."""
    try:
        await sleep(0.2)
        await member.add_roles(*roles)
    except Forbidden as e:
        raise MissingPermissions(f"Bot lacking permissions to give user {member.name} roles.") from e


async def rename_member(member: Member, nickname: str | None = None) -> None:
    """Renames member to given nickname, assuming bot has sufficient permissions.
    If nickname is None, then the nickname will be cleared."""
    if nickname is not None:
        # trims nickname so it doesn't exceed 32 character limit
        nickname = nickname[:32]
    try:
        await sleep(0.2)
        await member.edit(nick=nickname)
    except Forbidden as e:
        raise MissingPermissions(f"Bot lacking permissions to rename user {member.name}") from e


async def create_text_channel(category: CategoryChannel, name: str, overwrites: dict[Role, PermissionOverwrite]) -> TextChannel:
    """Creates a text channel within the given category."""
    try:
        await sleep(0.2)
        return await category.create_text_channel(name=name, overwrites=overwrites)
    except Forbidden as e:
        raise MissingPermissions("Bot lacking permissions to create text channel") from e
    except TypeError:
        raise TypeError(f"Recieved overwrites in invalid format: {overwrites}")


async def create_voice_channel(category: CategoryChannel, name: str, overwrites: dict[Role, PermissionOverwrite], user_limit: int = 0) -> VoiceChannel:
    """Creates a voice channel within the given category."""
    try:
        await sleep(0.2)
        return await category.create_voice_channel(name=name, overwrites=overwrites, user_limit=user_limit)
    except Forbidden as e:
        raise MissingPermissions("Bot lacking permissions to create voice channel") from e
    except TypeError:
        raise TypeError(f"Recieved overwrites in invalid format: {overwrites}")


async def create_category_channel(guild: Guild, name: str, overwrites: dict[Role, PermissionOverwrite]) -> CategoryChannel:
    """Creates a category channel in the given guild."""
    try:
        await sleep(0.2)
        return await guild.create_category(name=name, overwrites=overwrites)
    except Forbidden as e:
        raise MissingPermissions("Bot lacking permissions to create category") from e
    except TypeError:
        raise TypeError(f"Recieved overwrites in invalid format: {overwrites}")


async def create_role(guild: Guild, name: str) -> Role:
    """Creates a role in the given guild."""
    try:
        await sleep(0.2)
        return await guild.create_role(name=name, hoist=True, mentionable=True)
    except Forbidden as e:
        raise MissingPermissions("Bot lacking permissions to create role") from e


async def delete_from_id(guild: Guild, id: int) -> None:
    """Deletes a role, channel, or category from the guild. Does nothing if it's already gone."""
    obj = guild.get_channel(id) or guild.get_role(id)
    if obj is None:
        print(f"Object with id {id} is already deleted.")
        return
    try:
        await sleep(0.2)
        await obj.delete()
    except NotFound:
        print(f"Object with id {id} is already deleted.")
    except Forbidden as e:
        raise MissingPermissions(f"Bot lacking permissions to delete {obj.name}") from e
