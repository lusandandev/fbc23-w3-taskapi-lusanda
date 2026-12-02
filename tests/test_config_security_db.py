"""Test configuration validation, clock conversion, tokens, and database session cleanup."""

from datetime import date, datetime, timedelta, timezone

import jwt
import pytest
from sqlalchemy import text

from app.config import Settings, get_settings
from app.infrastructure.security import (
    create_access_token,
    get_user_id_from_token,
    hash_password,
    verify_password,
)
from app.services.task_service import due_date_as_utc_date, normalize_due_date, utc_today


def configure_settings(monkeypatch):
    """Set valid environment values and clear the settings cache for the test."""
    monkeypatch.setenv("DATABASE_URL", "postgresql+psycopg://user:password@localhost:5432/taskdb")
    monkeypatch.setenv("JWT_SECRET", "a-test-secret-that-is-long-enough-for-the-app")
    monkeypatch.setenv("JWT_ALGORITHM", "HS256")
    monkeypatch.setenv("ACCESS_TOKEN_EXPIRE_MINUTES", "30")
    get_settings.cache_clear()


def test_settings_load_and_cache_valid_environment(monkeypatch):
    configure_settings(monkeypatch)

    first = get_settings()
    second = get_settings()

    assert first.database_url.startswith("postgresql+psycopg://")
    assert first.access_token_expire_minutes == 30
    assert first is second
    get_settings.cache_clear()


@pytest.mark.parametrize(
    ("variable", "value", "message"),
    [
        ("DATABASE_URL", "", "DATABASE_URL"),
        ("DATABASE_URL", "sqlite:///not-postgres.db", "PostgreSQL"),
        ("JWT_SECRET", "short", "32 characters"),
        ("ACCESS_TOKEN_EXPIRE_MINUTES", "invalid", "integer"),
        ("ACCESS_TOKEN_EXPIRE_MINUTES", "0", "greater than zero"),
    ],
)
def test_settings_reject_invalid_environment(monkeypatch, variable, value, message):
    configure_settings(monkeypatch)
    monkeypatch.setenv(variable, value)
    get_settings.cache_clear()

    with pytest.raises(RuntimeError, match=message):
        get_settings()
    get_settings.cache_clear()


def test_settings_reject_missing_required_environment(monkeypatch):
    configure_settings(monkeypatch)
    monkeypatch.delenv("JWT_ALGORITHM")
    get_settings.cache_clear()

    with pytest.raises(RuntimeError, match="JWT_ALGORITHM"):
        get_settings()
    get_settings.cache_clear()


def test_password_hash_and_access_token_round_trip(monkeypatch):
    configure_settings(monkeypatch)
    hashed = hash_password("safe-test-password")
    token, lifetime = create_access_token(42)

    assert hashed != "safe-test-password"
    assert verify_password("safe-test-password", hashed)
    assert not verify_password("wrong-password", hashed)
    assert not verify_password("any-password", "not-a-valid-hash")
    assert get_user_id_from_token(token) == 42
    assert lifetime == 1800
    assert get_user_id_from_token("not-a-token") is None
    get_settings.cache_clear()


def test_expired_access_token_is_rejected(monkeypatch):
    configure_settings(monkeypatch)
    settings = get_settings()
    expired = jwt.encode(
        {"sub": "42", "exp": datetime.now(timezone.utc) - timedelta(minutes=1)},
        settings.jwt_secret,
        algorithm=settings.jwt_algorithm,
    )

    assert get_user_id_from_token(expired) is None
    get_settings.cache_clear()


def test_due_date_conversion_uses_utc_and_naive_values_use_their_date():
    aware = datetime(2026, 12, 1, 23, 30, tzinfo=timezone(timedelta(hours=-2)))
    naive = datetime(2026, 12, 1, 23, 30)

    assert due_date_as_utc_date(aware) == date(2026, 12, 2)
    assert due_date_as_utc_date(naive) == date(2026, 12, 1)
    assert normalize_due_date(naive).tzinfo == timezone.utc
    assert normalize_due_date(aware).tzinfo == timezone.utc
    assert normalize_due_date(None) is None
    assert isinstance(utc_today(), date)


def test_database_session_factory_and_generator_cleanup(monkeypatch):
    import app.db.session as db_session_module

    monkeypatch.setattr(
        db_session_module,
        "get_settings",
        lambda: Settings(
            database_url="sqlite+pysqlite:///:memory:",
            jwt_secret="unused-secret-value-that-is-long-enough",
            jwt_algorithm="HS256",
            access_token_expire_minutes=30,
        ),
    )
    db_session_module._get_session_factory.cache_clear()
    database_session = db_session_module.SessionLocal()
    try:
        assert database_session.execute(text("SELECT 1")).scalar_one() == 1
    finally:
        database_session.close()

    class FakeSession:
        closed = False

        def close(self):
            self.closed = True

    fake_session = FakeSession()
    monkeypatch.setattr(db_session_module, "SessionLocal", lambda: fake_session)
    generator = db_session_module.get_db()
    assert next(generator) is fake_session
    with pytest.raises(StopIteration):
        next(generator)
    assert fake_session.closed
    db_session_module._get_session_factory.cache_clear()
