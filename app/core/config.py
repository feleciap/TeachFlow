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




# from pydantic_settings import BaseSettings, SettingsConfigDict

# class Settings(BaseSettings):
#     APP_Name: str = "TeachFlow"
#     DEBUG: bool = True

#     DB_HOST: str = "localhost"
#     DB_PORT: int = 5432
#     DB_NAME: str = "teachflow_db"
#     DB_USER: str = "postgres"
#     DB_PASSWORD: str = "postgres"

#     SECRET_KEY: str
#     ALGORITHM: str = "HS256"
#     ACCESS_TOKEN_EXPIRE_MINUTES: int = 60
#     REFRESH_TOKEN_EXPIRE_DAYS: int = 7

#     REDIS_HOST: str
#     REDIS_PORT: int

#     BOT_TOKEN: str
#     BACKEND_URL: str

#     @property
#     def DATABASE_URL(self) -> str:
#         return(
#             f"postgresql+asyncpg://"
#             f"{self.DB_USER}:{self.DB_PASSWORD}"
#             f"@{self.DB_HOST}:{self.DB_PORT}"
#             f"/{self.DB_NAME}"
#         )
    
#     model_config = SettingsConfigDict(
#         env_file=".env",
#         case_sensitive=True,
#         extra="ignore"
#     )

# settings = Settings()
