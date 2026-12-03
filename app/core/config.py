from pathlib import Path

from dotenv import load_dotenv
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy.engine import URL


PROJECT_ROOT = Path(__file__).resolve().parents[2]
ROOT_ENV_FILE = PROJECT_ROOT / ".env"

# Load root .env into the process environment.
# Existing environment variables take precedence.
load_dotenv(ROOT_ENV_FILE, override=False)


class Settings(BaseSettings):
    app_name: str = "DataForge Backend"
    frontend_url: str = "http://localhost:5173"

    pg_user: str
    pg_password: str
    pg_host: str = "localhost"
    pg_port: int = 5432
    pg_database: str

    # Login / sessions
    session_secret_key: str
    google_client_id: str = ""
    google_client_secret: str = ""
    google_redirect_uri: str = "http://localhost:5000/api/v1/auth/google/callback"
    post_login_redirect: str = "http://localhost:5000/docs"

    # Optional Gmail SMTP configuration for user feedback delivery.
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_username: str = ""
    smtp_password: str = ""
    smtp_from_email: str = ""
    feedback_to_email: str = ""

    model_config = SettingsConfigDict(
        env_file=ROOT_ENV_FILE,
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def database_url(self) -> URL:
        return URL.create(
            "postgresql+psycopg2",
            username=self.pg_user,
            password=self.pg_password,
            host=self.pg_host,
            port=self.pg_port,
            database=self.pg_database,
        )


settings = Settings()
