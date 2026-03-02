from __future__ import annotations

from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    database_url: str = "sqlite:///apartmentfinder.db"
    input_dir: Path = Path("./data/inbox")
    stations_csv: Path = Path("./data/nyc_subway_entrances.csv")
    digest_output: Path = Path("./data/digest.md")

    target_neighborhoods: str = Field(
        default="bed-stuy,bushwick,crown heights,fort greene,prospect lefferts gardens,plg,astoria"
    )
    max_walk_miles: float = 0.5
    min_bedrooms: int = 2
    min_score_for_digest: int = 55
    poll_interval_minutes: int = 5

    imap_host: str = ""
    imap_port: int = 993
    imap_username: str = ""
    imap_password: str = ""
    imap_folder: str = "Listings"

    @property
    def neighborhoods(self) -> list[str]:
        return [n.strip().lower() for n in self.target_neighborhoods.split(",") if n.strip()]


settings = Settings()
