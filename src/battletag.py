import re

BATTLETAG_PATTERN = re.compile(r"[^#\s]+#\d{3,6}")


def is_valid_battletag(battletag: str) -> bool:
    """Returns True if string is on the form Name#0000, with 3 to 6 digits."""
    return BATTLETAG_PATTERN.fullmatch(battletag) is not None


def get_battletag_name(battletag: str) -> str:
    """Returns the battletag without the trailing # and digits."""
    return battletag.split("#")[0]
