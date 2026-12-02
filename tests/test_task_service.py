"""Exercise task business rules with an in-memory repository and no database dependency."""

from datetime import date, datetime, timezone
from types import SimpleNamespace

import pytest

from app.schemas.task import TaskCreate, TaskUpdate
from app.services.task_service import (
    InvalidDueDateError,
    InvalidStatusTransitionError,
    InvalidTaskStatusError,
    TaskNotFoundError,
    TaskService,
)


class FakeTaskRepository:
    """Provide an in-memory repository so service tests do not require database access."""

    def __init__(self, tasks=None):
        """Initialize task data and record create and delete operations."""
        self.tasks = tasks or {}
        self.created = []
        self.deleted = []

    def create(self, user_id: int, data: dict):
        """Create and store a task-like object for a test case."""
        task = SimpleNamespace(id=max(self.tasks, default=0) + 1, user_id=user_id, **data)
        self.created.append(task)
        self.tasks[task.id] = task
        return task

    def list_by_user(self, user_id: int, status_filter=None, limit=10, offset=0):
        """Return the requested page of owned tasks and the filtered total."""
        matching = [
            task
            for task in sorted(self.tasks.values(), key=lambda item: (item.due_date is None, item.due_date or datetime.max.replace(tzinfo=timezone.utc), item.id))
            if task.user_id == user_id
            and (status_filter is None or task.status == status_filter)
        ]
        return matching[offset : offset + limit], len(matching)

    def list_overdue_by_user(self, user_id: int, today: date):
        """Return unfinished tasks with due dates before the supplied date."""
        return sorted(
            [
                task
                for task in self.tasks.values()
                if task.user_id == user_id
                and task.due_date is not None
                and task.due_date.date() < today
                and task.status != "done"
            ],
            key=lambda task: (task.due_date, task.id),
        )

    def summary_by_user(self, user_id: int, today: date):
        """Count only the requested user's statuses and overdue tasks."""
        owned = [task for task in self.tasks.values() if task.user_id == user_id]
        counts = {
            status: sum(task.status == status for task in owned)
            for status in ("todo", "in_progress", "done")
        }
        counts["overdue"] = sum(
            task.due_date is not None
            and task.due_date.date() < today
            and task.status != "done"
            for task in owned
        )
        counts["total"] = len(owned)
        return counts

    def get_by_id_and_user(self, task_id: int, user_id: int):
        """Return a task only when the requested user owns it."""
        task = self.tasks.get(task_id)
        return task if task is not None and task.user_id == user_id else None

    def save(self, task):
        """Replace the stored task with its updated in-memory representation."""
        self.tasks[task.id] = task
        return task

    def delete(self, task):
        """Record and remove a task from the in-memory collection."""
        self.deleted.append(task.id)
        del self.tasks[task.id]


def build_task(
    task_id=1,
    user_id=7,
    status="todo",
    due_date=None,
):
    """Build a task-like object with predictable default values for service tests."""
    return SimpleNamespace(
        id=task_id,
        user_id=user_id,
        title="Original title",
        description=None,
        due_date=due_date,
        status=status,
    )


FIXED_TODAY = date(2026, 12, 2)


def fixed_service(repo):
    """Create a service whose clock is fixed for deterministic date tests."""
    return TaskService(repo, today_provider=lambda: FIXED_TODAY)


def test_create_task_uses_authenticated_user_and_default_status():
    repo = FakeTaskRepository()
    created = fixed_service(repo).create_task(7, TaskCreate(title="Write tests"))

    assert created.user_id == 7
    assert created.title == "Write tests"
    assert created.status == "todo"


def test_list_tasks_can_filter_by_status():
    repo = FakeTaskRepository({1: build_task(1, 7, "todo"), 2: build_task(2, 7, "done")})

    results, total = fixed_service(repo).list_tasks(7, "done")

    assert [task.id for task in results] == [2]
    assert total == 1


def test_list_tasks_applies_limit_offset_and_keeps_filtered_total():
    repo = FakeTaskRepository({i: build_task(i, 7, "todo") for i in range(1, 8)})

    results, total = fixed_service(repo).list_tasks(7, limit=3, offset=3)

    assert [task.id for task in results] == [4, 5, 6]
    assert total == 7


def test_list_tasks_rejects_unknown_status():
    with pytest.raises(InvalidTaskStatusError):
        fixed_service(FakeTaskRepository()).list_tasks(7, "blocked")


def test_get_task_returns_only_task_owned_by_user():
    service = fixed_service(FakeTaskRepository({1: build_task()}))

    assert service.get_task(7, 1).id == 1
    with pytest.raises(TaskNotFoundError):
        service.get_task(8, 1)


def test_update_task_applies_only_supplied_fields():
    repo = FakeTaskRepository({1: build_task()})

    updated = fixed_service(repo).update_task(7, 1, TaskUpdate(title="New title"))

    assert updated.title == "New title"
    assert updated.status == "todo"


def test_done_task_cannot_move_back_to_todo():
    repo = FakeTaskRepository({1: build_task(status="done")})

    with pytest.raises(InvalidStatusTransitionError):
        fixed_service(repo).update_task(7, 1, TaskUpdate(status="todo"))


def test_delete_task_removes_owned_task():
    repo = FakeTaskRepository({1: build_task()})

    fixed_service(repo).delete_task(7, 1)

    assert repo.deleted == [1]
    assert 1 not in repo.tasks


def test_update_missing_task_returns_not_found():
    with pytest.raises(TaskNotFoundError):
        fixed_service(FakeTaskRepository()).update_task(7, 100, TaskUpdate(title="Nope"))


def test_create_task_rejects_due_date_yesterday():
    repo = FakeTaskRepository()
    yesterday = datetime(2026, 12, 1, tzinfo=timezone.utc)

    with pytest.raises(InvalidDueDateError):
        fixed_service(repo).create_task(7, TaskCreate(title="Late", due_date=yesterday))

    assert repo.created == []


def test_create_task_accepts_due_date_today():
    today = datetime(2026, 12, 2)

    created = fixed_service(FakeTaskRepository()).create_task(
        7, TaskCreate(title="Due today", due_date=today)
    )

    assert created.due_date == today.replace(tzinfo=timezone.utc)


def test_update_title_keeps_existing_overdue_due_date():
    yesterday = datetime(2026, 12, 1, tzinfo=timezone.utc)
    repo = FakeTaskRepository({1: build_task(due_date=yesterday)})

    updated = fixed_service(repo).update_task(7, 1, TaskUpdate(title="Still working"))

    assert updated.title == "Still working"
    assert updated.due_date == yesterday


def test_update_rejects_changing_due_date_to_yesterday():
    yesterday = datetime(2026, 12, 1, tzinfo=timezone.utc)
    old_due_date = datetime(2026, 12, 3, tzinfo=timezone.utc)
    repo = FakeTaskRepository({1: build_task(due_date=old_due_date)})

    with pytest.raises(InvalidDueDateError):
        fixed_service(repo).update_task(7, 1, TaskUpdate(due_date=yesterday))


def test_update_can_clear_an_overdue_due_date():
    yesterday = datetime(2026, 12, 1, tzinfo=timezone.utc)
    repo = FakeTaskRepository({1: build_task(due_date=yesterday)})

    updated = fixed_service(repo).update_task(7, 1, TaskUpdate(due_date=None))

    assert updated.due_date is None


def test_equivalent_naive_due_date_does_not_count_as_changing_an_overdue_date():
    yesterday_utc = datetime(2026, 12, 1, tzinfo=timezone.utc)
    repo = FakeTaskRepository({1: build_task(due_date=yesterday_utc)})

    updated = fixed_service(repo).update_task(
        7, 1, TaskUpdate(due_date=datetime(2026, 12, 1))
    )

    assert updated.due_date == yesterday_utc


def test_overdue_tasks_exclude_done_today_and_missing_due_dates():
    repo = FakeTaskRepository(
        {
            1: build_task(1, 7, "done", datetime(2026, 12, 1, tzinfo=timezone.utc)),
            2: build_task(2, 7, "todo", datetime(2026, 12, 1, tzinfo=timezone.utc)),
            3: build_task(3, 7, "todo", datetime(2026, 12, 2, tzinfo=timezone.utc)),
            4: build_task(4, 7, "todo", None),
        }
    )

    overdue = fixed_service(repo).list_overdue_tasks(7)

    assert [task.id for task in overdue] == [2]


def test_task_summary_returns_zero_counts_and_user_scoped_counts():
    repo = FakeTaskRepository({1: build_task(1, 8, "done")})

    assert fixed_service(repo).task_summary(7) == {
        "todo": 0,
        "in_progress": 0,
        "done": 0,
        "overdue": 0,
        "total": 0,
    }


def test_task_summary_status_counts_add_up_to_total():
    repo = FakeTaskRepository(
        {
            1: build_task(1, 7, "todo"),
            2: build_task(2, 7, "in_progress"),
            3: build_task(3, 7, "done"),
        }
    )

    summary = fixed_service(repo).task_summary(7)

    assert summary == {"todo": 1, "in_progress": 1, "done": 1, "overdue": 0, "total": 3}
    assert summary["todo"] + summary["in_progress"] + summary["done"] == summary["total"]
