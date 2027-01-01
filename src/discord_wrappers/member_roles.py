import logging

from discord import Guild, HTTPException, Member, Role

import messages
from backend.backend_client import Backend
from battletag import get_battletag_name
from discord_wrappers import edit_guild
from discord_wrappers.edit_guild import MissingPermissions
from models import Player

logger = logging.getLogger(__name__)


class MemberRoleAssigner:
    """Gives a checked-in player their team/captain roles and captain nickname."""

    def __init__(self, backend: Backend):
        self.backend = backend

    async def apply(self, guild: Guild, member: Member, season_id: str, player: Player) -> list[str]:
        """Gives the member their roles, and renames them if they are a captain.
        Returns a description of each problem, so that one failure doesn't stop the rest."""
        problems: list[str] = []
        roles: list[Role] = []

        if not player.memberships:
            problems.append(messages.CHECKIN_NO_TEAM)

        role_ids = self.backend.get_player_role_ids(season_id, player)
        for membership in player.memberships:
            role_id = role_ids.get(membership.roster.id)
            role = guild.get_role(role_id) if role_id is not None else None
            if role is None:
                problems.append(
                    messages.CHECKIN_MISSING_TEAM_ROLE.format(team_name=membership.roster.name)
                )
            else:
                roles.append(role)

        is_captain = any(m.is_captain for m in player.memberships)
        if is_captain:
            captain_role_id = self.backend.settings.captain_role_id
            captain_role = guild.get_role(captain_role_id) if captain_role_id is not None else None
            if captain_role is None:
                problems.append(messages.CHECKIN_MISSING_CAPTAIN_ROLE)
            else:
                roles.append(captain_role)

        if roles:
            try:
                await edit_guild.give_member_roles(member, roles)
            except (MissingPermissions, HTTPException) as e:
                logger.warning("Couldn't give %s roles: %s", member, e, exc_info=e)
                problems.append(messages.CHECKIN_MISSING_ROLES_PERMISSION)

        if is_captain:
            try:
                await edit_guild.rename_member(member, get_battletag_name(player.battletag))
            except (MissingPermissions, HTTPException) as e:
                logger.warning("Couldn't rename %s: %s", member, e, exc_info=e)
                problems.append(messages.CHECKIN_MISSING_RENAME_PERMISSION)

        return problems
