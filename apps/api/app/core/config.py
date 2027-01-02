from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from pydantic_settings import BaseSettings, SettingsConfigDict


def _to_asyncpg_url(raw_url: str) -> tuple[str, bool]:
    if raw_url.startswith("sqlite"):
        return raw_url, False

    url = raw_url.replace("postgresql+psycopg://", "postgresql://")
    url = url.replace("postgres://", "postgresql://")
    parts = urlsplit(url)
    params = dict(parse_qsl(parts.query))
    use_ssl = params.pop("sslmode", None) in {"require", "verify-ca", "verify-full"}
    params.pop("channel_binding", None)
    clean_url = urlunsplit(
        ("postgresql+asyncpg", parts.netloc, parts.path, urlencode(params), parts.fragment)
    )
    return clean_url, use_ssl


def _to_sync_psycopg_url(raw_url: str) -> str:
    if raw_url.startswith("sqlite"):
        return raw_url
    url = raw_url.replace("postgresql+asyncpg://", "postgresql://")
    url = url.replace("postgres://", "postgresql://")
    if url.startswith("postgresql://"):
        return url.replace("postgresql://", "postgresql+psycopg://", 1)
    return url


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_env: str = "local"
    app_version: str = "0.1.0"
    secret_key: str = "dev-insecure-secret-change-in-prod"
    frontend_origin: str = "http://localhost:5173"
    database_url: str = "sqlite+aiosqlite:///:memory:"
    direct_database_url: str = ""

    @property
    def async_database_url(self) -> str:
        url, _ = _to_asyncpg_url(self.database_url)
        return url

    @property
    def async_database_ssl(self) -> bool:
        _, use_ssl = _to_asyncpg_url(self.database_url)
        return use_ssl

    @property
    def migration_database_url(self) -> str:
        source = self.direct_database_url or self.database_url
        return _to_sync_psycopg_url(source)


settings = Settings()
