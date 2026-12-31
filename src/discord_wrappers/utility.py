import discord


def get_role(guild: discord.Guild, role_id: int) -> discord.Role:
    potential_roles = list(filter(lambda r: r.id == role_id, guild.roles))
    if len(potential_roles) != 1:
        raise KeyError(f"No role found with id {role_id}")
    return potential_roles[0]