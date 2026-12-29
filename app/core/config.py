from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    APP_Name: str = "TeachFlow"
    DEBUG: bool = True

    DB_HOST: str = "localhost"
    DB_PORT: int = 5432
    DB_NAME: str = "teachflow_db"
    DB_USER: str = "postgres"
    DB_PASSWORD: str = "postgres"

    SECRET_KEY: str
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    REDIS_HOST: str
    REDIS_PORT: int

    BOT_TOKEN: str
    BACKEND_URL: str

    # Публичный HTTPS-адрес frontend, который открывает кнопка в боте.
    WEBAPP_URL: str = ""

    # Через запятую. "*" подходит только для разработки.
    CORS_ORIGINS: str = "*"

    # Сколько дней длится пробный период нового учителя.
    TRIAL_DAYS: int = 14

    # Имя бота без @: нужно для ссылок-приглашений вида https://t.me/<бот>?start=inv_...
    BOT_USERNAME: str = ""

    # Отправка писем. "console": письмо печатается в лог (для разработки). "smtp": настоящая отправка.
    EMAIL_BACKEND: str = "console"
    SMTP_HOST: str = ""
    SMTP_PORT: int = 587
    SMTP_USER: str = ""
    SMTP_PASSWORD: str = ""
    SMTP_FROM: str = ""
    # True: сразу TLS (порт 465). False: STARTTLS (порт 587).
    SMTP_SSL: bool = False

    INVITE_TTL_DAYS: int = 7

    # Расписание. Время везде местное (учителя): смещение от UTC в минутах, Москва = 180.
    LOCAL_UTC_OFFSET_MINUTES: int = 180
    # На сколько дней вперёд можно записаться.
    BOOKING_HORIZON_DAYS: int = 60

    # Куда сохраняются загруженные материалы (в Docker это отдельный том), лимиты размера.
    MATERIALS_DIR: str = "/data/materials"
    MATERIAL_MAX_FILE_MB: int = 20
    MATERIAL_MAX_TOTAL_MB: int = 500

    # Как долго подпись Telegram initData считается свежей.
    TELEGRAM_AUTH_MAX_AGE_SECONDS: int = 86400

    @property
    def cors_origins_list(self) -> list[str]:
        return [
            origin.strip()
            for origin in self.CORS_ORIGINS.split(",")
            if origin.strip()
        ]

    @property
    def DATABASE_URL(self) -> str:
        return(
            f"postgresql+asyncpg://"
            f"{self.DB_USER}:{self.DB_PASSWORD}"
            f"@{self.DB_HOST}:{self.DB_PORT}"
            f"/{self.DB_NAME}"
        )
    
    model_config = SettingsConfigDict(
        env_file=".env",
        case_sensitive=True,
        extra="ignore"
    )

settings = Settings()

_WEAK_SECRETS = {"", "change-me", "secret", "changeme"}

if not settings.DEBUG:
    # На боевом сервере слабый ключ или пароль базы по умолчанию недопустимы.
    if settings.SECRET_KEY in _WEAK_SECRETS or len(settings.SECRET_KEY) < 32:
        raise RuntimeError("SECRET_KEY слишком простой: нужна случайная строка от 32 символов")

    if settings.DB_PASSWORD in {"postgres", ""}:
        raise RuntimeError("DB_PASSWORD по умолчанию нельзя использовать на сервере")
