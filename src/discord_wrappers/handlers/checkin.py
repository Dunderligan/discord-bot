import logging
from asyncio import to_thread

from discord import Interaction

import messages
from backend.backend_client import Backend
from checkin_workflow import CheckinError, check_in
from discord_wrappers import modals
from discord_wrappers.member_roles import MemberRoleAssigner

logger = logging.getLogger(__name__)


class CheckinHandler:
    def __init__(self, backend: Backend):
        self.backend = backend
        self.member_roles = MemberRoleAssigner(backend)

    async def handle(self, interaction: Interaction) -> None:
        season_id = self.backend.settings.current_season_id
        if season_id is None:
            await interaction.response.send_message(messages.NO_SEASON, ephemeral=True)
            return

        answer = await modals.ask_for_battletag(interaction)
        if answer is None:
            return
        submit_interaction, battletag = answer
        user = interaction.user

        outcome = await to_thread(check_in, self.backend, season_id, user.id, battletag)
        if outcome.error is CheckinError.INVALID_BATTLETAG:
            await submit_interaction.edit_original_response(content=messages.INVALID_BATTLETAG)
            return
        if outcome.error is CheckinError.REJECTED:
            logger.warning(
                "Checkin for %s with battletag %s was rejected: %s",
                user,
                battletag,
                outcome.detail,
            )
            await submit_interaction.edit_original_response(
                content=messages.CHECKIN_ERRORS.get(
                    outcome.status_code, messages.GENERIC_CHECKIN_ERROR
                )
            )
            return
        if outcome.error is CheckinError.UNREACHABLE:
            logger.error(
                "Checkin for %s with battletag %s failed: %s",
                user,
                battletag,
                outcome.detail,
            )
            await submit_interaction.edit_original_response(content=messages.UNREACHABLE_API)
            return
        if outcome.checkin is None:
            logger.error("Checkin for %s returned neither a checkin nor an error", user)
            await submit_interaction.edit_original_response(
                content=messages.GENERIC_CHECKIN_ERROR
            )
            return

        checkin = outcome.checkin
        self.backend.store_checkin(season_id, user.id, checkin)
        logger.info("Checked in %s as %s", user, checkin.player.battletag)

        problems = await self.member_roles.apply(
            interaction.guild, user, season_id, checkin.player
        )
        message = messages.checkin_success(checkin.player.battletag)
        if problems:
            logger.warning("Problems when checking in %s: %s", user, problems)
            message = messages.checkin_problems(message, problems)
        await submit_interaction.edit_original_response(content=message)
