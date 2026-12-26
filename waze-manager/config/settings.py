# config/settings.py
"""Настройки приложения из .env."""
from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Конфигурация бота ВК."""
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    vk_token: str
    group_ids: str = ""
    database_url: str = "sqlite+aiosqlite:///./data/vk_chat.db"
    log_level: str = "INFO"
    log_file: str = "logs/bot.log"
    downloads_dir: str = "downloads"
    command_prefixes: str = "/,!"
    owner_id: int = 0

    @property
    def group_id_list(self) -> list[int]:
        """Список ID групп."""
        return [int(x.strip()) for x in self.group_ids.split(",") if x.strip()]

    @property
    def prefix_list(self) -> list[str]:
        """Список префиксов команд."""
        return [x.strip() for x in self.command_prefixes.split(",") if x.strip()]

    @property
    def downloads_path(self) -> Path:
        """Путь к папке загрузок."""
        return Path(self.downloads_dir)


settings = Settings()