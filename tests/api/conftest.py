"""Provide an isolated PostgreSQL database and authenticated FastAPI clients."""

from datetime import date
import os

import pytest
from fastapi import Depends
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session, sessionmaker

# Keep imports below environment defaults: token helpers validate these settings lazily.
os.environ.setdefault("DATABASE_URL", "postgresql+psycopg://taskuser:unused@localhost:5432/taskdb")
os.environ.setdefault("JWT_SECRET", "test-only-secret-value-that-is-at-least-32-characters")
os.environ.setdefault("JWT_ALGORITHM", "HS256")
os.environ.setdefault("ACCESS_TOKEN_EXPIRE_MINUTES", "30")

from app.controllers.task_controller import TaskController  # noqa: E402
from app.db.base import Base  # noqa: E402
from app.db.session import get_db  # noqa: E402
from app.infrastructure.security import create_access_token  # noqa: E402
from app.models.task import Task  # noqa: E402,F401
from app.models.user import User  # noqa: E402
from app.repositories.task_repository import TaskRepository  # noqa: E402
from app.routes.task_routes import get_task_controller  # noqa: E402
from app.services.task_service import TaskService  # noqa: E402

FIXED_TODAY = date(2026, 12, 2)


@pytest.fixture(scope="session")
def test_engine():
    """Connect only to the dedicated PostgreSQL test database and create its schema."""
    test_url = os.getenv("TEST_DATABASE_URL")
    if not test_url:
        pytest.skip("Set TEST_DATABASE_URL to run PostgreSQL-backed API tests")
    if test_url == os.getenv("DATABASE_URL"):
        pytest.fail("TEST_DATABASE_URL must not point at the development database")
    if not test_url.startswith("postgresql+psycopg://"):
        pytest.fail("TEST_DATABASE_URL must use PostgreSQL with the psycopg driver")

    engine = create_engine(test_url, pool_pre_ping=True)
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    yield engine
    Base.metadata.drop_all(engine)
    engine.dispose()


@pytest.fixture(autouse=True)
def clear_test_tables(test_engine):
    """Start every API test with empty user and task tables."""
    with test_engine.begin() as connection:
        connection.execute(text("TRUNCATE TABLE tasks, users RESTART IDENTITY CASCADE"))


@pytest.fixture
def db_session(test_engine):
    """Provide a direct session for creating test users and checking persisted results."""
    with Session(test_engine) as session:
        yield session


@pytest.fixture
def client(test_engine):
    """Provide a TestClient whose request-scoped sessions use the test database."""
    test_sessions = sessionmaker(bind=test_engine, autoflush=False, expire_on_commit=False)

    def override_get_db():
        with test_sessions() as session:
            yield session

    def fixed_date_controller(db=Depends(get_db)):
        return TaskController(
            TaskService(TaskRepository(db), today_provider=lambda: FIXED_TODAY)
        )

    from app.main import app

    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_task_controller] = fixed_date_controller
    with TestClient(app, raise_server_exceptions=False) as test_client:
        yield test_client
    app.dependency_overrides.clear()


@pytest.fixture
def make_headers(db_session):
    """Create a database user and return a valid bearer header for that user."""
    def create_user(email: str) -> dict[str, str]:
        user = User(email=email, hashed_password="not-used-by-task-endpoint-tests")
        db_session.add(user)
        db_session.commit()
        db_session.refresh(user)
        token, _ = create_access_token(user.id)
        return {"Authorization": f"Bearer {token}"}

    return create_user


