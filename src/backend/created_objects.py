from backend.database import Database
from backend.database_models import CreatedObject, DiscordObjectType


class CreatedObjectStore:
    """Keeps track of the Discord objects created by the bot."""

    def __init__(self, database: Database):
        self.database = database

    def store(
        self,
        object_id: int,
        object_type: DiscordObjectType,
        season_id: str,
        division_id: str | None = None,
        team_id: str | None = None,
    ) -> None:
        self.database.store_created_object(
            CreatedObject(object_id, object_type, season_id, division_id, team_id)
        )

    def get_team_role_ids(self, season_id: str, team_ids: list[str]) -> dict[str, int]:
        """Returns the role id for each team id. Teams without a stored role are left out."""
        role_ids: dict[str, int] = {}
        for team_id in team_ids:
            role = self.database.fetch_created_object(
                DiscordObjectType.ROLE, season_id, team_id=team_id
            )
            if role is not None:
                role_ids[team_id] = role.id
        return role_ids

    def get_all(self) -> list[CreatedObject]:
        return self.database.fetch_all_created_objects()

    def get_ids(self) -> list[int]:
        return [obj.id for obj in self.get_all()]

    def forget(self, object_id: int) -> None:
        self.database.delete_created_object(object_id)
