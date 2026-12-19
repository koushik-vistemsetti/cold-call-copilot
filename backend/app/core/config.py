from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_env: str = "development"
    api_prefix: str = "/api/v1"

    # Database — Postgres in prod/docker, SQLite allowed for tests
    database_url: str = "sqlite+aiosqlite:///./coldcall.db"

    # Auth: "supabase" verifies Supabase JWTs; "dev" issues local HS256 tokens
    auth_mode: str = "dev"
    jwt_secret: str = "dev-secret-change-me"
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 60 * 24 * 7
    supabase_url: str = ""
    supabase_anon_key: str = ""
    supabase_jwt_secret: str = ""

    # CORS
    cors_origins: str = "http://localhost:5173,http://localhost:3000"

    # AI
    ai_provider: str = "mock"  # mock | anthropic | openai
    anthropic_api_key: str = ""
    anthropic_model: str = "claude-sonnet-4-20250514"
    openai_api_key: str = ""
    openai_model: str = "gpt-4o-mini"
    ai_timeout_seconds: float = 30.0
    ai_max_retries: int = 3
    insight_context_segments: int = 12
    ai_rate_limit_per_minute: int = 30

    # Speech-to-text provider hint (frontend consumes this)
    stt_provider: str = "webspeech"  # webspeech | deepgram | whisper

    # Analytics cache TTL (seconds)
    analytics_cache_ttl: int = 60

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


settings = Settings()
