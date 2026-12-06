"""Security tests for production JWT configuration."""

import pytest
from pydantic import ValidationError

from app.config import Settings


def _settings(**overrides) -> Settings:
    """Build isolated settings without reading a developer's .env file."""
    return Settings(_env_file=None, **overrides)


def test_development_keeps_documented_secret_for_local_setup():
    settings = _settings(ENVIRONMENT="development")
    assert settings.SECRET_KEY


def test_production_rejects_missing_secret():
    with pytest.raises(ValidationError, match="SECRET_KEY"):
        _settings(ENVIRONMENT="production")


def test_production_rejects_known_placeholder_secret():
    with pytest.raises(ValidationError, match="SECRET_KEY"):
        _settings(
            ENVIRONMENT="production",
            SECRET_KEY="change-this-before-any-deployment",
        )
    with pytest.raises(ValidationError, match="SECRET_KEY"):
        _settings(
            ENVIRONMENT="production",
            SECRET_KEY="replace-with-a-64-character-random-secret-key",
        )


def test_production_rejects_short_secret():
    with pytest.raises(ValidationError, match="SECRET_KEY"):
        _settings(ENVIRONMENT="production", SECRET_KEY="short-secret")


def test_production_rejects_low_entropy_secret():
    with pytest.raises(ValidationError, match="SECRET_KEY"):
        _settings(ENVIRONMENT="production", SECRET_KEY="a" * 64)


def test_production_rejects_sqlite_database():
    with pytest.raises(ValidationError, match="DATABASE_URL"):
        _settings(
            ENVIRONMENT="production",
            SECRET_KEY="A7f3K9mQ2xR8tY4uP6wS1dF5gH0jL3nC",
            DATABASE_URL="sqlite:///./careergraph_dev.db",
        )


def test_production_rejects_debug_mode():
    with pytest.raises(ValidationError, match="DEBUG"):
        _settings(
            ENVIRONMENT="production",
            SECRET_KEY="A7f3K9mQ2xR8tY4uP6wS1dF5gH0jL3nC",
            DATABASE_URL="postgresql+psycopg2://user:pass@db.example.com/careergraph",
            DEBUG=True,
        )


def test_production_rejects_wildcard_cors():
    with pytest.raises(ValidationError, match="CORS_ORIGINS"):
        _settings(
            ENVIRONMENT="production",
            SECRET_KEY="A7f3K9mQ2xR8tY4uP6wS1dF5gH0jL3nC",
            DATABASE_URL="postgresql+psycopg2://user:pass@db.example.com/careergraph",
            CORS_ORIGINS=["*"],
        )


def test_production_rejects_http_cors_origin():
    with pytest.raises(ValidationError, match="CORS_ORIGINS"):
        _settings(
            ENVIRONMENT="production",
            SECRET_KEY="A7f3K9mQ2xR8tY4uP6wS1dF5gH0jL3nC",
            DATABASE_URL="postgresql+psycopg2://user:pass@db.example.com/careergraph",
            CORS_ORIGINS=["http://localhost:5173"],
        )


def test_production_rejects_empty_cors_origins():
    with pytest.raises(ValidationError, match="CORS_ORIGINS"):
        _settings(
            ENVIRONMENT="production",
            SECRET_KEY="A7f3K9mQ2xR8tY4uP6wS1dF5gH0jL3nC",
            DATABASE_URL="postgresql+psycopg2://user:pass@db.example.com/careergraph",
            CORS_ORIGINS=[],
        )


def test_unsupported_jwt_algorithm_is_rejected():
    with pytest.raises(ValidationError, match="ALGORITHM"):
        _settings(ENVIRONMENT="development", ALGORITHM="none")


@pytest.mark.parametrize("minutes", [0, -1, 43_201])
def test_invalid_token_lifetime_is_rejected(minutes):
    with pytest.raises(ValidationError, match="ACCESS_TOKEN_EXPIRE_MINUTES"):
        _settings(ENVIRONMENT="development", ACCESS_TOKEN_EXPIRE_MINUTES=minutes)


def test_production_accepts_strong_secret_postgres_and_https_origin():
    settings = _settings(
        ENVIRONMENT="production",
        SECRET_KEY="A7f3K9mQ2xR8tY4uP6wS1dF5gH0jL3nC",
        DATABASE_URL="postgresql+psycopg2://user:pass@db.example.com/careergraph",
        CORS_ORIGINS=["https://app.example.com"],
    )
    assert settings.ENVIRONMENT == "production"
    assert settings.DEBUG is False


def test_legacy_postgres_scheme_is_normalized():
    settings = _settings(
        ENVIRONMENT="production",
        SECRET_KEY="A7f3K9mQ2xR8tY4uP6wS1dF5gH0jL3nC",
        DATABASE_URL="postgres://user:pass@db.example.com/careergraph",
        DATABASE_URL_UNPOOLED="postgres://user:pass@db.example.com/careergraph",
        CORS_ORIGINS=["https://app.example.com"],
    )
    assert settings.DATABASE_URL.startswith("postgresql://")
    assert settings.DATABASE_URL_UNPOOLED.startswith("postgresql://")


def test_health_degraded_hides_database_error_details(client, monkeypatch):
    from sqlalchemy.orm import Session

    def failing_execute(*_args, **_kwargs):
        raise RuntimeError("secret-dsn-password-leak")

    monkeypatch.setattr(Session, "execute", failing_execute)
    response = client.get("/health")
    assert response.status_code == 503
    body = response.json()
    assert body["status"] == "degraded"
    assert body["database"] == "unavailable"
    assert "secret-dsn-password-leak" not in response.text
