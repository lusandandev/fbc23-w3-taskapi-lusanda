"""Implement task use cases and enforce task ownership, dates, and status transitions."""

from datetime import date, datetime, timezone
from typing import Callable, Protocol

from app.schemas.task import TaskCreate, TaskUpdate

VALID_STATUSES = {"todo", "in_progress", "done"}


def utc_today() -> date:
    """Return today's calendar date in UTC, the project's documented date standard."""
    return datetime.now(timezone.utc).date()


def normalize_due_date(value: datetime | None) -> datetime | None:
    """Store naive timestamps as UTC and convert offset-aware timestamps to UTC."""
    if value is None:
        return None
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)


def due_date_as_utc_date(value: datetime) -> date:
    """Interpret offset-aware due dates in UTC and naive values as UTC calendar dates."""
    return normalize_due_date(value).date()


class TaskRepositoryPort(Protocol):
    """Describe the repository operations required by the task service."""

    def create(self, user_id: int, data: dict): ...
    def list_by_user(
        self, user_id: int, status_filter: str | None = None, limit: int = 10, offset: int = 0
    ): ...
    def list_overdue_by_user(self, user_id: int, today: date): ...
    def summary_by_user(self, user_id: int, today: date): ...
    def get_by_id_and_user(self, task_id: int, user_id: int): ...
    def save(self, task): ...
    def delete(self, task) -> None: ...


class TaskNotFoundError(Exception):
    """Signal that a task does not exist for the requested user."""


class InvalidStatusTransitionError(Exception):
    """Signal that a requested task status change violates a business rule."""


class InvalidTaskStatusError(Exception):
    """Signal that a task status filter is not supported."""


class InvalidDueDateError(Exception):
    """Signal that a new or changed task due date is earlier than today."""


class TaskService:
    """Apply task-management business rules without depending on HTTP or database details."""

    def __init__(
        self,
        repo: TaskRepositoryPort,
        today_provider: Callable[[], date] = utc_today,
    ) -> None:
        """Store the repository and injectable current-date provider."""
        self.repo = repo
        self.today_provider = today_provider

    def _validate_due_date(self, due_date: datetime | None) -> None:
        """Reject a due date before the injected UTC calendar date."""
        if due_date is not None and due_date_as_utc_date(due_date) < self.today_provider():
            raise InvalidDueDateError("due_date cannot be earlier than today")

    def create_task(self, user_id: int, payload: TaskCreate):
        """Create a task after validating its due date."""
        self._validate_due_date(payload.due_date)
        data = payload.model_dump()
        data["due_date"] = normalize_due_date(data["due_date"])
        return self.repo.create(user_id=user_id, data=data)

    def list_tasks(
        self,
        user_id: int,
        status_filter: str | None = None,
        limit: int = 10,
        offset: int = 0,
    ):
        """Validate filters and return a page plus its filtered total."""
        if status_filter is not None and status_filter not in VALID_STATUSES:
            raise InvalidTaskStatusError("Unknown status. Use todo, in_progress or done")
        return self.repo.list_by_user(
            user_id=user_id, status_filter=status_filter, limit=limit, offset=offset
        )

    def list_overdue_tasks(self, user_id: int):
        """Return the authenticated user's unfinished tasks with a due date before today."""
        return self.repo.list_overdue_by_user(user_id=user_id, today=self.today_provider())

    def task_summary(self, user_id: int) -> dict[str, int]:
        """Return consistent status, overdue, and total counts for the authenticated user."""
        return self.repo.summary_by_user(user_id=user_id, today=self.today_provider())

    def get_task(self, user_id: int, task_id: int):
        """Retrieve a task for its owner or raise a not-found domain error."""
        task = self.repo.get_by_id_and_user(task_id=task_id, user_id=user_id)
        if task is None:
            raise TaskNotFoundError("Task not found")
        return task

    def update_task(self, user_id: int, task_id: int, payload: TaskUpdate):
        """Apply supplied fields after checking due-date and status-transition rules."""
        task = self.get_task(user_id=user_id, task_id=task_id)
        # exclude_unset keeps omitted PATCH fields unchanged instead of overwriting them with defaults.
        updates = payload.model_dump(exclude_unset=True)

        # Validate only a genuinely changed due date. An old due date may remain while
        # unrelated fields (such as title or status) are edited.
        if "due_date" in updates:
            new_due_date = normalize_due_date(updates["due_date"])
            current_due_date = normalize_due_date(task.due_date)
            if new_due_date != current_due_date:
                self._validate_due_date(new_due_date)
            updates["due_date"] = new_due_date

        # FR-8: a completed task cannot be moved back to todo.
        if task.status == "done" and updates.get("status") == "todo":
            raise InvalidStatusTransitionError("A task marked as done cannot be moved back to todo")

        for field, value in updates.items():
            setattr(task, field, value)
        return self.repo.save(task)

    def delete_task(self, user_id: int, task_id: int) -> None:
        """Delete a task only after confirming that it belongs to the user."""
        task = self.get_task(user_id=user_id, task_id=task_id)
        self.repo.delete(task)
