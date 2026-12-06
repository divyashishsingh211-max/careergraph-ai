"""
CareerGraph AI — Backend Configuration
Reads all settings from environment variables.
Secrets must NEVER be hardcoded here.
"""

from functools import lru_cache

from pydantic import model_validator
from pydantic_settings import BaseSettings

# Placeholder values that must never be accepted for a shared deployment.
INSECURE_SECRET_KEYS = frozenset(
    {
        "change-this-before-any-deployment",
        "change-me",
        "changeme",
        "secret",
        "secret-key",
        "your-secret-key",
        "dev-secret",
        "development-secret",
        "test-secret",
        "replace-with-a-64-character-random-secret-key",
    }
)
MIN_SECRET_KEY_LENGTH = 32
ALLOWED_JWT_ALGORITHMS = frozenset({"HS256", "HS384", "HS512"})
MAX_TOKEN_LIFETIME_MINUTES = 60 * 24 * 30  # 30 days


class Settings(BaseSettings):
    # ─── App ────────────────────────────────────────────────────────────────
    APP_NAME: str = "CareerGraph AI"
    APP_VERSION: str = "0.1.0"
    DEBUG: bool = False
    ENVIRONMENT: str = "development"   # development | staging | production

    # ─── Database ───────────────────────────────────────────────────────────
    # For local dev without Docker, use SQLite.
    # Switch to postgresql+psycopg2://... once PostgreSQL is available.
    DATABASE_URL: str = "sqlite:///./careergraph_dev.db"

    # ─── JWT ────────────────────────────────────────────────────────────────
    SECRET_KEY: str = "change-this-before-any-deployment"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24   # 24 hours

    # ─── CORS ───────────────────────────────────────────────────────────────
    CORS_ORIGINS: list[str] = ["http://localhost:5173", "http://127.0.0.1:5173"]

    # ─── Neo4j (Phase 5 skill graph) ────────────────────────────────────────
    # GRAPH_BACKEND: "memory" (default, always available) or "neo4j".
    # With "neo4j", the app uses Neo4j only if the server is reachable and the
    # neo4j driver is installed; otherwise it falls back to the in-memory graph.
    GRAPH_BACKEND: str = "memory"
    NEO4J_URI: str = "bolt://localhost:7687"
    NEO4J_USER: str = "neo4j"
    NEO4J_PASSWORD: str = "change-this-too"

    # ─── Phase 7: grounded career intelligence ───────────────────────────────
    # Retrieval is always local and lexical. The configured LLM is optional:
    # without a key the API returns a deterministic, source-attributed answer.
    OPENROUTER_API_KEY: str = ""
    OPENROUTER_BASE_URL: str = "https://openrouter.ai/api/v1"
    LLM_MODEL: str = "openai/gpt-4o-mini"
    LLM_TIMEOUT_SECONDS: float = 20.0
    LLM_MAX_TOKENS: int = 600
    LLM_TEMPERATURE: float = 0.2
    RAG_TOP_K: int = 6
    RAG_MIN_SCORE: float = 1.0

    @model_validator(mode="after")
    def validate_security_settings(self):
        """
        Fail fast on unsafe configuration.

        Local development keeps the documented placeholder for convenience,
        but production must provide a unique high-entropy SECRET_KEY, explicit
        HTTPS CORS origins, a non-SQLite database and DEBUG disabled.
        """
        if self.ALGORITHM not in ALLOWED_JWT_ALGORITHMS:
            raise ValueError(
                "ALGORITHM must be one of "
                f"{sorted(ALLOWED_JWT_ALGORITHMS)}; unsigned or unknown JWT "
                "algorithms are rejected."
            )
        if not (0 < self.ACCESS_TOKEN_EXPIRE_MINUTES <= MAX_TOKEN_LIFETIME_MINUTES):
            raise ValueError(
                "ACCESS_TOKEN_EXPIRE_MINUTES must be greater than zero and at "
                f"most {MAX_TOKEN_LIFETIME_MINUTES} (30 days)."
            )

        if self.ENVIRONMENT.strip().lower() not in {"production", "prod"}:
            return self

        secret = self.SECRET_KEY.strip()
        weak = (
            len(secret) < MIN_SECRET_KEY_LENGTH
            or secret.lower() in INSECURE_SECRET_KEYS
            or len(set(secret)) < 8
        )
        if weak:
            raise ValueError(
                "SECRET_KEY must be set to a unique value of at least "
                f"{MIN_SECRET_KEY_LENGTH} characters in production; the "
                "development placeholder and known weak values are rejected."
            )

        if self.DEBUG:
            raise ValueError("DEBUG must be False in production.")

        if self.DATABASE_URL.strip().lower().startswith("sqlite"):
            raise ValueError(
                "Production requires a non-SQLite DATABASE_URL "
                "(for example PostgreSQL); SQLite is local-development only."
            )

        if not self.CORS_ORIGINS:
            raise ValueError(
                "Production requires at least one explicit HTTPS origin in "
                "CORS_ORIGINS."
            )
        for origin in self.CORS_ORIGINS:
            normalized = str(origin).strip().rstrip("/")
            if normalized == "*":
                raise ValueError(
                    "CORS_ORIGINS may not contain '*' when credentials are enabled."
                )
            if not normalized.startswith("https://"):
                raise ValueError(
                    "Production CORS_ORIGINS must use explicit https:// origins "
                    f"(received {origin!r})."
                )
        return self

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8", "case_sensitive": True}


@lru_cache
def get_settings() -> Settings:
    """
    Returns a cached Settings instance.
    lru_cache means this is computed only once per process — fast and safe.
    """
    return Settings()
