from os import getenv

from dotenv import load_dotenv


class Config:
    discord_token: str
    discord_server_id: int
    dunderligan_api_endpoint: str
    dunderligan_api_key: str
    youtube_api_key: str | None
    database_path: str
    log_level: str
    log_file: str | None

    def __init__(self):
        load_dotenv()

        self.discord_token = self._required("DISCORD_TOKEN")
        server_id = self._required("DISCORD_SERVER_ID")
        try:
            self.discord_server_id = int(server_id)
        except ValueError as e:
            raise ValueError("DISCORD_SERVER_ID must be an integer") from e
        self.dunderligan_api_endpoint = self._required("DUNDERLIGAN_API_ENDPOINT")
        self.dunderligan_api_key = self._required("DUNDERLIGAN_API_KEY")
        self.youtube_api_key = getenv("YOUTUBE_API_KEY")
        self.database_path = self._required("DATABASE_PATH")
        self.log_level = getenv("LOG_LEVEL", "INFO")
        self.log_file = getenv("LOG_FILE") or None

    @staticmethod
    def _required(name: str) -> str:
        value = getenv(name)
        if not value:
            raise ValueError(f"Missing required environment variable {name}")
        return value
