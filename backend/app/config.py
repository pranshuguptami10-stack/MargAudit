from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file="../.env", extra="ignore")
    database_url: str = "postgresql+psycopg://margaudit:margaudit-local@localhost:5432/margaudit"
    jwt_secret: str = ""
    jwt_expire_minutes: int = 1440
    cors_origins: str = "http://localhost:3000"
    upload_dir: str = "./uploads"
    max_upload_mb: int = 10
    admin_email: str = "admin@example.local"
    admin_password: str = ""

settings = Settings()
