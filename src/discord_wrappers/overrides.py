from discord import Guild, PermissionOverwrite, Role

READ_WRITE_PERMS: PermissionOverwrite = PermissionOverwrite(
    view_channel=True, connect=True, send_messages=True, read_message_history=True
)
READ_PERMS: PermissionOverwrite = PermissionOverwrite(
    view_channel=True, connect=True, send_messages=False, read_message_history=True
)
NO_PERMS: PermissionOverwrite = PermissionOverwrite(
    view_channel=False, connect=False, send_messages=False, read_message_history=False
)
# For when a role needs to write in a specific channel, but only sees the channel
# together with another role (for example their team role).
WRITE_PERMS: PermissionOverwrite = PermissionOverwrite(
    connect=True, send_messages=True, read_message_history=True
)


def get_overwrites(
    role: Role, can_read: bool = True, can_write: bool = True
) -> dict[Role, PermissionOverwrite]:
    """Returns a channel overwrite giving role read access and optionally write access."""
    return {
        role: PermissionOverwrite(
            view_channel=can_read,
            connect=can_read,
            send_messages=can_read and can_write,
            read_message_history=can_read,
        )
    }


class OverrideManager:
    """Builds the common sets of channel overwrites for a guild."""

    def __init__(self, guild: Guild):
        self.guild = guild

    def get_team_override(self, team_role: Role) -> dict[Role, PermissionOverwrite]:
        """A team channel hidden from @everyone, where the team can write."""
        return {team_role: WRITE_PERMS, self.guild.default_role: NO_PERMS}

    def get_read_override(self, role: Role) -> dict[Role, PermissionOverwrite]:
        """A read-only channel hidden from @everyone."""
        return {role: READ_PERMS, self.guild.default_role: NO_PERMS}

    def get_private_override(self, role: Role) -> dict[Role, PermissionOverwrite]:
        """A readable and writable channel hidden from @everyone."""
        return {role: READ_WRITE_PERMS, self.guild.default_role: NO_PERMS}
