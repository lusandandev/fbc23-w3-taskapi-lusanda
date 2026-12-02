from datetime import date, datetime, time, timezone

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.task import Task


class TaskRepository:
    """Implement database persistence and retrieval for task records."""

    def __init__(self, db: Session) -> None:
        """Store the SQLAlchemy session used by task queries and writes."""
        self.db = db

    def create(self, user_id: int, data: dict) -> Task:
        """Insert a task for a user, commit it, and refresh its database-generated values."""
        task = Task(user_id=user_id, **data)
        self.db.add(task)
        self.db.commit()
        self.db.refresh(task)
        return task

    def list_by_user(
        self,
        user_id: int,
        status_filter: str | None = None,
        limit: int = 10,
        offset: int = 0,
    ) -> tuple[list[Task], int]:
        """Return one ordered page and the total count after applying the status filter."""
        filters = [Task.user_id == user_id]
        if status_filter is not None:
            filters.append(Task.status == status_filter)

        total = self.db.scalar(select(func.count(Task.id)).where(*filters)) or 0
        stmt = (
            select(Task)
            .where(*filters)
            .order_by(Task.due_date.asc().nulls_last(), Task.id.asc())
            .limit(limit)
            .offset(offset)
        )
        return list(self.db.scalars(stmt).all()), int(total)

    def list_overdue_by_user(self, user_id: int, today: date) -> list[Task]:
        """Return unfinished tasks due before UTC midnight today, oldest due date first."""
        start_of_today = datetime.combine(today, time.min, tzinfo=timezone.utc)
        stmt = (
            select(Task)
            .where(
                Task.user_id == user_id,
                Task.due_date.is_not(None),
                Task.due_date < start_of_today,
                Task.status != "done",
            )
            .order_by(Task.due_date.asc(), Task.id.asc())
        )
        return list(self.db.scalars(stmt).all())

    def summary_by_user(self, user_id: int, today: date) -> dict[str, int]:
        """Calculate status, overdue, and total counts for one user."""
        status_rows = self.db.execute(
            select(Task.status, func.count(Task.id))
            .where(Task.user_id == user_id)
            .group_by(Task.status)
        ).all()
        counts = {"todo": 0, "in_progress": 0, "done": 0}
        for task_status, count in status_rows:
            if task_status in counts:
                counts[task_status] = int(count)

        start_of_today = datetime.combine(today, time.min, tzinfo=timezone.utc)
        overdue = self.db.scalar(
            select(func.count(Task.id)).where(
                Task.user_id == user_id,
                Task.due_date.is_not(None),
                Task.due_date < start_of_today,
                Task.status != "done",
            )
        ) or 0
        counts["overdue"] = int(overdue)
        counts["total"] = sum(counts[status] for status in ("todo", "in_progress", "done"))
        return counts

    def get_by_id_and_user(self, task_id: int, user_id: int) -> Task | None:
        """Find a task only when both its ID and owning user ID match."""
        # Filter by owner in the database query so another user's task is never returned.
        stmt = select(Task).where(Task.id == task_id, Task.user_id == user_id)
        return self.db.scalar(stmt)

    def save(self, task: Task) -> Task:
        """Commit changes to a task and refresh its persisted state."""
        self.db.commit()
        self.db.refresh(task)
        return task

    def delete(self, task: Task) -> None:
        """Delete a task record and commit the transaction."""
        self.db.delete(task)
        self.db.commit()
