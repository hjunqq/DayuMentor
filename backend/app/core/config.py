from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    APP_NAME: str = "河海大学大禹学院本科生导师抽签系统"
    APP_ENV: str = "development"
    DATABASE_URL: str = "sqlite:///./dayumentor_dev.db"

    JWT_SECRET_KEY: str = "dayumentor-dev-jwt-secret-please-override-in-production-2026"
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRE_HOURS_ADMIN: int = 12
    JWT_EXPIRE_HOURS_STUDENT: int = 24

    # Fernet key (base64 urlsafe 32 bytes). Auto-derived fallback only for dev.
    CREDENTIAL_FERNET_KEY: str = ""

    PUBLIC_BASE_URL: str = "http://localhost:5173"
    CORS_ORIGINS: str = "*"

    # 登录频率限制配置（数据库共享表，多worker/重启依然生效）
    LOGIN_MAX_ATTEMPTS_PER_ACCOUNT: int = 5
    LOGIN_LOCK_MINUTES: int = 15
    LOGIN_IP_WINDOW_SECONDS: int = 60
    LOGIN_IP_MAX_ATTEMPTS: int = 300

    # 初始化管理员账号
    INITIAL_ADMIN_USERNAME: str = "admin"
    INITIAL_ADMIN_PASSWORD: str = "Dayu@2026Admin"
    INITIAL_ADMIN_DISPLAY_NAME: str = "大禹学院教务管理员"

    # 可选：真实导师 Excel 路径（严禁入库 Git）
    REAL_EXCEL_PATH: str = ""


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
