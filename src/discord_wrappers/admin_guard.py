from discord import Interaction, Member

import messages
from backend.backend_client import Backend


def is_admin(backend: Backend, member: Member) -> bool:
    admin_role_id = backend.settings.admin_role_id
    has_admin_role = admin_role_id is not None and member.get_role(admin_role_id) is not None
    return bool(member.guild_permissions.administrator or has_admin_role)


async def require_admin(interaction: Interaction, backend: Backend) -> bool:
    """Returns whether the user is an admin, and tells the user if they aren't."""
    member: Member = interaction.user
    if is_admin(backend, member):
        return True
    print(f"Denied {member} access to an admin command")
    await interaction.response.send_message(messages.ADMIN_ONLY, ephemeral=True)
    return False
