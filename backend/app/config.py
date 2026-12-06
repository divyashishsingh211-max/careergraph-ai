"""
CareerGraph AI — Backend Configuration
Reads all settings from environment variables.
Secrets must NEVER be hardcoded here.
"""

from functools import lru_cache
from pathlib import Path

from pydantic import field_validator, model_validator
from pydantic_settings import BaseSettings

# Environment files are resolved from the repository, not the process working
# directory. `neon deploy` writes the pulled service values to `.env.local` at
# the project root; `backend/.env` remains the highest-priority local override.
_BACKEND_DIR = Path(__file__).resolve().parents[1]
_PROJECT_ROOT = _BACKEND_DIR.parent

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
MAX_RATE_LIMIT_WINDOW_SECONDS = 60 * 60 * 24  # 24 hours
MAX_RATE_LIMIT_REQUESTS = 100_000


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
    # Neon writes a direct (non-pooled) URL alongside the pooled application
    # URL. Migrations use it only when it matches the application database.
    DATABASE_URL_UNPOOLED: str = ""

    @field_validator("DATABASE_URL", "DATABASE_URL_UNPOOLED", mode="before")
    @classmethod
    def normalize_postgres_scheme(cls, value: str) -> str:
        """Normalize legacy `postgres://` provider URLs for SQLAlchemy 2."""
        if isinstance(value, str):
            stripped = value.strip()
            if stripped.startswith("postgres://"):
                return "postgresql://" + stripped[len("postgres://"):]
            return stripped
        return value

    # ─── JWT ────────────────────────────────────────────────────────────────
    SECRET_KEY: str = "change-this-before-any-deployment"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24   # 24 hours

    # ─── CORS ───────────────────────────────────────────────────────────────
    CORS_ORIGINS: list[str] = ["http://localhost:5173", "http://127.0.0.1:5173"]

    # ─── Rate limiting ───────────────────────────────────────────────────────
    # In-process sliding-window limits. This protects a single API process; a
    # multi-worker or multi-instance deployment should also enforce limits at
    # the proxy. See docs/SECURITY.md.
    RATE_LIMIT_ENABLED: bool = True
    RATE_LIMIT_AUTH_LIMIT: int = 20
    RATE_LIMIT_AUTH_WINDOW_SECONDS: int = 300
    RATE_LIMIT_WRITE_LIMIT: int = 60
    RATE_LIMIT_WRITE_WINDOW_SECONDS: int = 60
    RATE_LIMIT_API_LIMIT: int = 300
    RATE_LIMIT_API_WINDOW_SECONDS: int = 60
    RATE_LIMIT_UPLOAD_LIMIT: int = 10
    RATE_LIMIT_UPLOAD_WINDOW_SECONDS: int = 300
    RATE_LIMIT_ADVISOR_LIMIT: int = 20
    RATE_LIMIT_ADVISOR_WINDOW_SECONDS: int = 300

    # Only trust X-Forwarded-For when the direct peer is a configured proxy.
    # Keep this false when the API is directly reachable from the internet.
    TRUST_PROXY_HEADERS: bool = False
    TRUSTED_PROXY_IPS: list[str] = ["127.0.0.1", "::1"]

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

        rate_limit_pairs = {
            "AUTH": (self.RATE_LIMIT_AUTH_LIMIT, self.RATE_LIMIT_AUTH_WINDOW_SECONDS),
            "WRITE": (self.RATE_LIMIT_WRITE_LIMIT, self.RATE_LIMIT_WRITE_WINDOW_SECONDS),
            "API": (self.RATE_LIMIT_API_LIMIT, self.RATE_LIMIT_API_WINDOW_SECONDS),
            "UPLOAD": (self.RATE_LIMIT_UPLOAD_LIMIT, self.RATE_LIMIT_UPLOAD_WINDOW_SECONDS),
            "ADVISOR": (self.RATE_LIMIT_ADVISOR_LIMIT, self.RATE_LIMIT_ADVISOR_WINDOW_SECONDS),
        }
        for name, (limit, window) in rate_limit_pairs.items():
            if not (0 < limit <= MAX_RATE_LIMIT_REQUESTS):
                raise ValueError(
                    f"RATE_LIMIT_{name}_LIMIT must be between 1 and "
                    f"{MAX_RATE_LIMIT_REQUESTS}."
                )
            if not (0 < window <= MAX_RATE_LIMIT_WINDOW_SECONDS):
                raise ValueError(
                    f"RATE_LIMIT_{name}_WINDOW_SECONDS must be between 1 and "
                    f"{MAX_RATE_LIMIT_WINDOW_SECONDS}."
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

    model_config = {
        # Later files take priority. The project-root `.env.local` is written by
        # `neon deploy`; a developer's `backend/.env` can override it locally.
        "env_file": (
            str(_PROJECT_ROOT / ".env"),
            str(_PROJECT_ROOT / ".env.local"),
            str(_BACKEND_DIR / ".env"),
        ),
        "env_file_encoding": "utf-8",
        "case_sensitive": True,
        # `neon deploy` also writes branch/function metadata into the env file.
        # The application consumes the variables it declares and ignores the rest.
        "extra": "ignore",
    }


@lru_cache
def get_settings() -> Settings:
    """
    Returns a cached Settings instance.
    lru_cache means this is computed only once per process — fast and safe.
    """
    return Settings()
