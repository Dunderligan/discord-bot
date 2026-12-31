from discord import Guild, PermissionOverwrite, Role

from discord_wrappers.utility import get_role

READ_WRITE_PERMS: PermissionOverwrite = PermissionOverwrite(
    view_channel=True, connect=True, send_messages=True, read_message_history=True
)
READ_PERMS: PermissionOverwrite = PermissionOverwrite(
    view_channel=True, connect=True, send_messages=False, read_message_history=True
)
NO_PERMS: PermissionOverwrite = PermissionOverwrite(
    view_channel=False, connect=False, send_messages=False, read_message_history=False
)
# for use when someone needs this role to write in a specific channel, but they only
# see the channel if they have another role in combination.
WRITE_PERMS: PermissionOverwrite = PermissionOverwrite(
    connect=True, send_messages=True, read_message_history=True
)


class OverrideManager:
    def __init__(self, guild: Guild):
        self.guild: Guild = guild

    def get_team_override(self, team_role: Role):
        return {
            team_role: WRITE_PERMS,
            self.guild.default_role: NO_PERMS
        }


def get_write_overwrite(role: Role):
    return {
        role: PermissionOverwrite.send_messages
    }


def get_overwrites(role: Role, can_read: bool = True, can_write: bool = True) -> None:
    pass