"""
Domain models used by the Dunderligan API and the Discord bot.
All models are dataclasses with a from_json classmethod that maps the
API's JSON fields to snake_case Python attributes.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class Roster:
    id: str
    name: str
    slug: str

    @classmethod
    def from_json(cls, json: dict) -> Roster:
        return cls(json["id"], json["name"], json["slug"])


@dataclass
class Membership:
    rank: str | None
    tier: int | None
    sr: int | None
    is_captain: bool
    registered_name: str | None
    roster: Roster
    role: str

    @classmethod
    def from_json(cls, json: dict) -> Membership:
        return cls(
            json.get("rank"),
            json.get("tier"),
            json.get("sr"),
            json["isCaptain"],
            json.get("registeredName"),
            Roster.from_json(json["roster"]),
            json["role"],
        )


@dataclass
class Player:
    id: str
    battletag: str
    memberships: list[Membership]

    @classmethod
    def from_json(cls, json: dict) -> Player:
        return cls(
            json["id"],
            json["battletag"],
            [Membership.from_json(m) for m in json.get("memberships", [])],
        )


@dataclass
class Bracket:
    id: str
    name: str

    @classmethod
    def from_json(cls, json: dict) -> Bracket:
        return cls(json["id"], json["name"])


@dataclass
class Group:
    id: str
    name: str
    slug: str
    rosters: list[Roster]  # rosters may be an empty list, some requests return groups without rosters

    @classmethod
    def from_json(cls, json: dict) -> Group:
        rosters = json.get("rosters") or []
        return cls(
            json["id"],
            json["name"],
            json["slug"],
            [Roster.from_json(r) for r in rosters],
        )


@dataclass
class Division:
    id: str
    name: str
    slug: str
    groups: list[Group]
    brackets: list[Bracket]

    @classmethod
    def from_json(cls, json: dict) -> Division:
        return cls(
            json["id"],
            json["name"],
            json["slug"],
            [Group.from_json(g) for g in json.get("groups", [])],
            [Bracket.from_json(b) for b in json.get("brackets", [])],
        )


@dataclass
class Season:
    id: str
    name: str
    slug: str
    legacy_ranks: bool
    hidden: bool
    started_at: str
    ended_at: str | None
    divisions: list[Division]

    @classmethod
    def from_json(cls, json: dict) -> Season:
        return cls(
            json["id"],
            json["name"],
            json["slug"],
            json["legacyRanks"],
            json["hidden"],
            json["startedAt"],
            json.get("endedAt"),
            [Division.from_json(d) for d in json.get("divisions", [])],
        )
