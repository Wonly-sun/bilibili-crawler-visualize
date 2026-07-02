"""应用配置：通过 .env 加载，支持 Pydantic Settings 校验。"""
from __future__ import annotations

from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


BASE_DIR = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    # 凭证（空表示匿名模式）
    sessdata: str = ""
    buvid3: str = ""
    dedeuserid: str = ""

    # 路径
    db_path: str = "./data/bili.db"
    cover_dir: str = "./data/covers"

    # 轮询间隔（秒）
    stats_interval: int = 10
    online_interval: int = 15
    comment_interval: int = 30
    danmaku_interval: int = 30
    popular_ttl: int = 600

    # WBI key 缓存（小时）
    wbi_refresh_hours: int = 12

    # 日志
    log_level: str = "INFO"

    model_config = SettingsConfigDict(
        env_file=str(BASE_DIR / ".env"),
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    @property
    def is_logged_in(self) -> bool:
        return bool(self.sessdata.strip())

    @property
    def resolved_db_path(self) -> Path:
        p = Path(self.db_path)
        if not p.is_absolute():
            p = BASE_DIR / p
        p.parent.mkdir(parents=True, exist_ok=True)
        return p

    @property
    def resolved_cover_dir(self) -> Path:
        p = Path(self.cover_dir)
        if not p.is_absolute():
            p = BASE_DIR / p
        p.mkdir(parents=True, exist_ok=True)
        return p

    @property
    def db_url(self) -> str:
        return f"sqlite+aiosqlite:///{self.resolved_db_path}"


settings = Settings()