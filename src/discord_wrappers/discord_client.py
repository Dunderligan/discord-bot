import traceback
from asyncio import Lock, to_thread

from discord import (
    CategoryChannel,
    Guild,
    HTTPException,
    Interaction,
    Member,
    Role,
    TextChannel,
)

from backend.backend_client import Backend
from backend.network import RejectedRequest, UnreachableAPI
from battletag import get_battletag_name, is_valid_battletag
from config import Config
from discord_wrappers import edit_guild, send_modal
from discord_wrappers.edit_guild import MissingPermissions
from discord_wrappers.views import ConfirmView, SeasonSelectView
from models import Division, Player, Season

CHECKIN_ERRORS = {
    400: "FEL: Battletag är ogiltig eller matchar flera spelare. Dubbelkolla att du skrev full battletag.",
    401: "FEL: API-nyckel är ogiltig. Kontakta admin.",
    403: "FEL: API-nyckel saknar behörighet. Kontakta admin.",
    404: "FEL: Battletag hittades inte. Dubbelkolla att du skrev full battletag.",
    409: "FEL: Denna battletag är redan incheckad av ett annat Discord-konto. Om det är ett misstag, kontakta admin.",
}
UNREACHABLE_API_ERROR = "FEL: Kunde inte nå dunderligan.se. Försök igen om en stund, och kontakta admin om felet kvarstår."
NO_SEASON_ERROR = "FEL: Ingen säsong är vald. En admin behöver köra /set_season."

# leaves room for the rest of the message within the 2000 character limit
MAX_LISTED_NAMES_LENGTH = 1500


class DiscordHandler:
    def __init__(self, config: Config, backend: Backend):
        self.backend = backend
        self._setup_lock = Lock()

    async def checkin_user(self, interaction: Interaction) -> None:
        season_id = self.backend.get_current_season_id()
        if season_id is None:
            await interaction.response.send_message(NO_SEASON_ERROR, ephemeral=True)
            return

        answer = await send_modal.ask_for_battletag(interaction)
        if answer is None:
            return
        submit_interaction, battletag = answer

        if not is_valid_battletag(battletag):
            await submit_interaction.edit_original_response(
                content="FEL: Ogiltig battletag. Den ska skrivas på formatet Spelare#00000."
            )
            return

        user = interaction.user
        try:
            checkin = await to_thread(self.backend.checkin_player, season_id, user.id, battletag)
        except RejectedRequest as e:
            print(f"Checkin for {user} with battletag {battletag} was rejected: {e}")
            await submit_interaction.edit_original_response(
                content=CHECKIN_ERRORS.get(e.error_code, "FEL: Något gick fel. Kontakta admin.")
            )
            return
        except UnreachableAPI as e:
            print(f"Checkin for {user} with battletag {battletag} failed: {e}")
            await submit_interaction.edit_original_response(content=UNREACHABLE_API_ERROR)
            return

        self.backend.store_checkin(season_id, user.id, checkin)
        print(f"Checked in {user} as {checkin.player.battletag}")

        problems = await self._apply_player_to_member(interaction.guild, user, season_id, checkin.player)
        message = f"Du är incheckad som {checkin.player.battletag}, välkommen till Dunderligan!"
        if problems:
            print(f"Problems when checking in {user}: {problems}")
            problem_list = "\n".join(f"- {p}" for p in problems)
            message += (
                f"\n\nAllt gick dock inte som det skulle:\n{problem_list}"
                "\nKontakta admin. När felet är åtgärdat kan du köra /checkin igen för att få dina roller."
            )
        await submit_interaction.edit_original_response(content=message)

    async def setup(self, interaction: Interaction) -> None:
        if not await self._require_admin(interaction):
            return
        if self._setup_lock.locked():
            await interaction.response.send_message("FEL: Setup körs redan.", ephemeral=True)
            return
        async with self._setup_lock:
            await self._run_setup(interaction)

    async def set_season(self, interaction: Interaction) -> None:
        if not await self._require_admin(interaction):
            return
        await interaction.response.defer(ephemeral=True)
        try:
            seasons: list[Season] = await to_thread(self.backend.get_seasons)
        except (RejectedRequest, UnreachableAPI) as e:
            print(f"Failed to fetch seasons: {e}")
            await interaction.edit_original_response(content=UNREACHABLE_API_ERROR)
            return
        if not seasons:
            await interaction.edit_original_response(content="FEL: Inga säsonger hittades.")
            return

        view = SeasonSelectView(seasons)
        await interaction.edit_original_response(content="Välj nuvarande säsong:", view=view)
        await view.wait()
        if view.season_id is None:
            await interaction.edit_original_response(content="Ingen säsong valdes.", view=None)
            return

        self.backend.set_current_season_id(view.season_id)
        season = next(s for s in seasons if s.id == view.season_id)
        print(f"{interaction.user} set current season to {season.name} ({season.id})")
        await interaction.edit_original_response(content=f"Nuvarande säsong är nu {season.name}.", view=None)

    async def set_admin_role(self, interaction: Interaction, role: Role) -> None:
        if not interaction.user.guild_permissions.administrator:
            await interaction.response.send_message(
                "FEL: Endast medlemmar med administratörsbehörighet kan välja adminroll.", ephemeral=True
            )
            return
        if role.is_default():
            await interaction.response.send_message("FEL: @everyone kan inte vara adminroll.", ephemeral=True)
            return
        self.backend.set_admin_role_id(role.id)
        print(f"{interaction.user} set admin role to {role.name} ({role.id})")
        await interaction.response.send_message(f"Adminrollen är nu {role.mention}.", ephemeral=True)

    async def set_captain_role(self, interaction: Interaction, role: Role) -> None:
        if not await self._require_admin(interaction):
            return
        if not role.is_assignable():
            await interaction.response.send_message(
                "FEL: Botten kan inte dela ut den rollen. Bottens roll måste ligga högre upp i rollistan.",
                ephemeral=True,
            )
            return
        self.backend.set_captain_role_id(role.id)
        print(f"{interaction.user} set captain role to {role.name} ({role.id})")
        await interaction.response.send_message(f"Kaptensrollen är nu {role.mention}.", ephemeral=True)

    async def set_observer_role(self, interaction: Interaction, role: Role) -> None:
        if not await self._require_admin(interaction):
            return
        if role.is_default():
            await interaction.response.send_message("FEL: @everyone kan inte vara observatörsroll.", ephemeral=True)
            return
        self.backend.set_observer_role_id(role.id)
        print(f"{interaction.user} set observer role to {role.name} ({role.id})")
        await interaction.response.send_message(f"Observatörsrollen är nu {role.mention}.", ephemeral=True)

    def get_tasks(self):
        return []

    async def _require_admin(self, interaction: Interaction) -> bool:
        """Returns whether the user is an admin, and tells the user if they aren't."""
        member: Member = interaction.user
        admin_role_id = self.backend.get_admin_role_id()
        has_admin_role = admin_role_id is not None and member.get_role(admin_role_id) is not None
        if member.guild_permissions.administrator or has_admin_role:
            return True
        print(f"Denied {member} access to an admin command")
        await interaction.response.send_message("FEL: Endast admins kan använda detta kommando.", ephemeral=True)
        return False

    async def _apply_player_to_member(
        self, guild: Guild, member: Member, season_id: str, player: Player
    ) -> list[str]:
        """Gives the member their roles, and renames them if they are a captain.
        Returns a description of each problem, so that one failure doesn't stop the rest."""
        problems: list[str] = []
        roles: list[Role] = []

        if not player.memberships:
            problems.append("Du är inte med i något lag denna säsong.")

        role_ids = self.backend.get_player_role_ids(season_id, player)
        for membership in player.memberships:
            role_id = role_ids.get(membership.roster.id)
            role = guild.get_role(role_id) if role_id is not None else None
            if role is None:
                problems.append(f"Rollen för laget {membership.roster.name} hittades inte.")
            else:
                roles.append(role)

        is_captain = any(m.is_captain for m in player.memberships)
        if is_captain:
            captain_role_id = self.backend.get_captain_role_id()
            captain_role = guild.get_role(captain_role_id) if captain_role_id is not None else None
            if captain_role is None:
                problems.append("Kaptensrollen hittades inte.")
            else:
                roles.append(captain_role)

        if roles:
            try:
                await edit_guild.give_member_roles(member, roles)
            except (MissingPermissions, HTTPException) as e:
                print(e)
                problems.append("Botten kunde inte ge dig dina roller.")

        if is_captain:
            try:
                await edit_guild.rename_member(member, get_battletag_name(player.battletag))
            except (MissingPermissions, HTTPException) as e:
                print(e)
                problems.append("Botten kunde inte byta ditt smeknamn.")

        return problems

    async def _run_setup(self, interaction: Interaction) -> None:
        await interaction.response.defer(ephemeral=True)

        season_id = self.backend.get_current_season_id()
        if season_id is None:
            await interaction.edit_original_response(content=NO_SEASON_ERROR)
            return

        # fetched before anything is deleted, so that an API error leaves the server untouched
        try:
            season: Season | None = await to_thread(self.backend.get_season, season_id)
        except (RejectedRequest, UnreachableAPI) as e:
            print(f"Failed to fetch season {season_id}: {e}")
            await interaction.edit_original_response(content=UNREACHABLE_API_ERROR)
            return
        if season is None or not season.divisions:
            await interaction.edit_original_response(content="FEL: Säsongen hittades inte, eller saknar divisioner.")
            return

        old_ids = self.backend.get_old_object_ids()
        if interaction.channel_id in old_ids:
            await interaction.edit_original_response(
                content="FEL: Den här kanalen kommer att raderas. Kör kommandot i en annan kanal."
            )
            return

        view = ConfirmView()
        await interaction.edit_original_response(
            content=self._describe_setup(interaction.guild, season, old_ids), view=view
        )
        await view.wait()
        if not view.confirmed:
            await interaction.edit_original_response(content="Setup avbröts. Inget har ändrats.", view=None)
            return

        print(f"{interaction.user} confirmed setup of {season.name}, deleting {len(old_ids)} objects")
        try:
            await interaction.edit_original_response(content="Raderar gamla kanaler och roller...", view=None)
            await self._clear_old_objects(interaction.guild, old_ids)
            await interaction.edit_original_response(content="Skapar kanaler...")
            await self._create_category(interaction.guild, season, season.divisions[0])
        except Exception as e:
            traceback.print_exc()
            await interaction.edit_original_response(
                content=f"FEL: Setup avbröts innan den blev klar: {str(e)[:500]}\nDet går att köra /setup igen."
            )
            return
        print(f"Completed setup of {season.name}")
        await interaction.edit_original_response(content="Alla kanaler har skapats.")

    def _describe_setup(self, guild: Guild, season: Season, old_ids: list[int]) -> str:
        objects = [guild.get_channel(id) or guild.get_role(id) for id in old_ids]
        names = [o.name for o in objects if o is not None]
        if not names:
            return f"Skapar kanaler för **{season.name}**. Inget kommer att raderas. Vill du fortsätta?"

        name_list = ""
        for i, name in enumerate(names):
            line = f"- {name}\n"
            if len(name_list) + len(line) > MAX_LISTED_NAMES_LENGTH:
                name_list += f"... och {len(names) - i} till\n"
                break
            name_list += line
        return (
            f"Skapar kanaler för **{season.name}**. Följande {len(names)} kanaler, kategorier och roller "
            f"**raderas permanent**, inklusive chatthistorik:\n{name_list}Vill du fortsätta?"
        )

    async def _clear_old_objects(self, guild: Guild, old_ids: list[int]) -> None:
        for id in old_ids:
            await edit_guild.delete_from_id(guild, id)
            self.backend.forget_created_object(id)

    async def _create_category(self, guild: Guild, season: Season, division: Division):
        div_short_name = (
            "div" + division.slug
            if division.slug.isdigit()
            else "ds"
            if division.slug == "dunderserien"
            else "???"
        )
        suffix = f"{div_short_name}-s{season.slug[-1]}"

        category: CategoryChannel = await edit_guild.create_category_channel(guild, f"{season.name} - {division.name}", {})
        self.backend.store_category_id(category.id, season.id, division.id)

        channels = [
            "spelschema",
            "tabell",
            "information",
            "spelartrupper",
            "rapportera-bans",
        ]

        for c in channels:
            channel: TextChannel = await edit_guild.create_text_channel(category, f"{c}-{suffix}", {})
            self.backend.store_text_channel_id(channel.id, season.id, division.id, None)
