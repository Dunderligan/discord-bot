"""All user-facing messages shown in Discord, kept in one place."""

from models import Season

# Shared
UNEXPECTED_ERROR = "FEL: Något oväntat gick fel. Kontakta admin."
ADMIN_ONLY = "FEL: Endast admins kan använda detta kommando."
UNREACHABLE_API = (
    "FEL: Kunde inte nå dunderligan.se. Försök igen om en stund, och kontakta admin om felet kvarstår."
)
NO_SEASON = "FEL: Ingen säsong är vald. En admin behöver köra /set_season."

# Ping
def pong(milliseconds: int) -> str:
    return f"Ponged 🏓 in {milliseconds} ms"


# Checkin
BATTLETAG_TITLE = "Checka in"
BATTLETAG_LABEL = "Battletag"
BATTLETAG_DESCRIPTION = "Mata in din battletag på formatet Spelare#00000"
BATTLETAG_PLACEHOLDER = "Spelare#00000"
CHECKIN_SUBMITTING = "Försöker checka in..."
INVALID_BATTLETAG = "FEL: Ogiltig battletag. Den ska skrivas på formatet Spelare#00000."
CHECKIN_ERRORS = {
    400: "FEL: Battletag är ogiltig eller matchar flera spelare. Dubbelkolla att du skrev full battletag.",
    401: "FEL: API-nyckel är ogiltig. Kontakta admin.",
    403: "FEL: API-nyckel saknar behörighet. Kontakta admin.",
    404: "FEL: Battletag hittades inte. Dubbelkolla att du skrev full battletag.",
    409: "FEL: Denna battletag är redan incheckad av ett annat Discord-konto. Om det är ett misstag, kontakta admin.",
}
GENERIC_CHECKIN_ERROR = "FEL: Något gick fel. Kontakta admin."
CHECKIN_NO_TEAM = "Du är inte med i något lag denna säsong."
CHECKIN_MISSING_TEAM_ROLE = "Rollen för laget {team_name} hittades inte."
CHECKIN_MISSING_CAPTAIN_ROLE = "Kaptensrollen hittades inte."
CHECKIN_MISSING_ROLES_PERMISSION = "Botten kunde inte ge dig dina roller."
CHECKIN_MISSING_RENAME_PERMISSION = "Botten kunde inte byta ditt smeknamn."


def checkin_success(battletag: str) -> str:
    return f"Du är incheckad som {battletag}, välkommen till Dunderligan!"


def checkin_problems(message: str, problems: list[str]) -> str:
    problem_list = "\n".join(f"- {problem}" for problem in problems)
    return (
        f"{message}\n\nAllt gick dock inte som det skulle:\n{problem_list}"
        "\nKontakta admin. När felet är åtgärdat kan du köra /checkin igen för att få dina roller."
    )


# Setup
SETUP_ALREADY_RUNNING = "FEL: Setup körs redan."
SETUP_UNKNOWN_SEASON = "FEL: Säsongen hittades inte, eller saknar divisioner."
SETUP_MISSING_ROLES = (
    "FEL: Kaptens- och observatörsrollerna måste vara valda och finnas i servern. "
    "Kör /set_captain_role och /set_observer_role först."
)
SETUP_RUN_IN_OTHER_CHANNEL = "FEL: Den här kanalen kommer att raderas. Kör kommandot i en annan kanal."
SETUP_CANCELLED = "Setup avbröts. Inget har ändrats."
SETUP_DELETING = "Raderar gamla kanaler och roller..."
SETUP_CREATING = "Skapar kanaler..."
SETUP_DONE = "Alla kanaler har skapats."


def setup_failed(error: Exception) -> str:
    return f"FEL: Setup avbröts innan den blev klar: {str(error)[:500]}\nDet går att köra /setup igen."


def setup_confirm_no_deletions(season: Season) -> str:
    return f"Skapar kanaler för **{season.name}**. Inget kommer att raderas. Vill du fortsätta?"


SETUP_OBJECT_LABELS = [
    ("role", "Roller"),
    ("category", "Kategorier"),
    ("text_channel", "Textkanaler"),
    ("voice_channel", "Röstkanaler"),
]


def setup_confirm_with_deletions(season: Season, counts: dict[str, int]) -> str:
    lines = "\n".join(
        f"- {label}: {counts[key]}"
        for key, label in SETUP_OBJECT_LABELS
        if counts.get(key, 0)
    )
    return (
        f"Skapar kanaler för **{season.name}**. Följande objekt **raderas permanent**, "
        f"inklusive chatthistorik:\n{lines}\nVill du fortsätta?"
    )


# Views
CONFIRM_DELETE = "Radera och skapa nytt"
CONFIRM_CANCEL = "Avbryt"
SEASON_SELECT_PLACEHOLDER = "Välj säsong"
SEASON_SELECT_PROMPT = "Välj nuvarande säsong:"
NO_SEASON_SELECTED = "Ingen säsong valdes."
NO_SEASONS_FOUND = "FEL: Inga säsonger hittades."


def season_selected(season: Season) -> str:
    return f"Nuvarande säsong är nu {season.name}."


# Settings
ADMIN_ROLE_ADMIN_ONLY = "FEL: Endast medlemmar med administratörsbehörighet kan välja adminroll."
ADMIN_ROLE_EVERYONE = "FEL: @everyone kan inte vara adminroll."
CAPTAIN_ROLE_NOT_ASSIGNABLE = (
    "FEL: Botten kan inte dela ut den rollen. Bottens roll måste ligga högre upp i rollistan."
)
OBSERVER_ROLE_EVERYONE = "FEL: @everyone kan inte vara observatörsroll."


def admin_role_set(role_mention: str) -> str:
    return f"Adminrollen är nu {role_mention}."


def captain_role_set(role_mention: str) -> str:
    return f"Kaptensrollen är nu {role_mention}."


def observer_role_set(role_mention: str) -> str:
    return f"Observatörsrollen är nu {role_mention}."
