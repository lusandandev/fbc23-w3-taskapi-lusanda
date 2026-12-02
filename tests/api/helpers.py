"""Reusable PostgreSQL API-test data helpers."""

from datetime import datetime

from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.task import Task
from app.models.user import User


def add_task_record(
    db_session: Session,
    email: str,
    title: str,
    due_date: datetime,
    status: str = "todo",
):
    """Seed an existing task directly; overdue tasks cannot be created through the API."""
    user = db_session.scalar(select(User).where(User.email == email))
    task = Task(user_id=user.id, title=title, due_date=due_date, status=status)
    db_session.add(task)
    db_session.commit()
    db_session.refresh(task)
    return task


def task_payload(title: str, *, due_date: str | None = None, status: str = "todo"):
    """Build a task-create JSON payload with optional due date and status."""
    payload = {"title": title, "status": status}
    if due_date is not None:
        payload["due_date"] = due_date
    return payload


def create_task(client: TestClient, headers: dict[str, str], title: str, **kwargs):
    """Create one task through the API and return its response JSON."""
    response = client.post("/tasks", headers=headers, json=task_payload(title, **kwargs))
    assert response.status_code == 201, response.text
    return response.json()
