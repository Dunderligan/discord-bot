from collections.abc import Iterable

from discord import Guild, PermissionOverwrite, Role

# @everyone is always denied access to private channels.
NO_PERMS: PermissionOverwrite = PermissionOverwrite(
    view_channel=False,
    connect=False,
    speak=False,
    send_messages=False,
    read_message_history=False,
)
# Used on categories and other places where a role only needs to see the object.
VIEW_PERMS: PermissionOverwrite = PermissionOverwrite(view_channel=True)
# Read-only access. send_messages is left neutral so @everyone's deny still applies,
# while a different role (such as captain) can explicitly allow it.
READ_PERMS: PermissionOverwrite = PermissionOverwrite(
    view_channel=True, read_message_history=True
)
# Full read/write access for text channels, and admin access in voice channels.
READ_WRITE_PERMS: PermissionOverwrite = PermissionOverwrite(
    view_channel=True,
    connect=True,
    speak=True,
    send_messages=True,
    read_message_history=True,
)
# Voice channel access without text channel write permissions.
VOICE_READ_WRITE_PERMS: PermissionOverwrite = PermissionOverwrite(
    view_channel=True, connect=True, speak=True
)
# Keeps setup-created private channels visible and manageable for the bot itself,
# even when the bot role doesn't have Administrator permission.
BOT_PERMS: PermissionOverwrite = PermissionOverwrite(
    view_channel=True,
    manage_channels=True,
    send_messages=True,
    read_message_history=True,
    connect=True,
    speak=True,
)


def get_overwrites(
    role: Role, can_read: bool = True, can_write: bool = True
) -> dict[Role, PermissionOverwrite]:
    """Returns a channel overwrite giving role read access and optionally write access."""
    if not can_read:
        return {role: NO_PERMS}
    if can_write:
        return {role: READ_WRITE_PERMS}
    return {role: READ_PERMS}


class OverrideManager:
    """Builds channel overwrites where @everyone is denied unless a role is listed."""

    def __init__(self, guild: Guild):
        self.guild = guild

    def build(
        self,
        *,
        deny: Iterable[Role] = (),
        view: Iterable[Role] = (),
        read: Iterable[Role] = (),
        write: Iterable[Role] = (),
        voice: Iterable[Role] = (),
    ) -> dict[Role, PermissionOverwrite]:
        """Returns overwrites for the given roles, with @everyone hidden.

        Later parameters override earlier ones if the same role is listed more than once.
        """
        overwrites: dict[Role, PermissionOverwrite] = {self.guild.default_role: NO_PERMS}
        if self.guild.me is not None:
            overwrites[self.guild.me] = BOT_PERMS
        for role in deny:
            overwrites[role] = NO_PERMS
        for role in view:
            overwrites[role] = VIEW_PERMS
        for role in read:
            overwrites[role] = READ_PERMS
        for role in voice:
            overwrites[role] = VOICE_READ_WRITE_PERMS
        for role in write:
            overwrites[role] = READ_WRITE_PERMS
        return overwrites
