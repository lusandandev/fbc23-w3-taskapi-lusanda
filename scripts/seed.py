
"""Refresh the existing pagination demo tasks without resetting the database."""

import os
from collections import Counter
from datetime import date, datetime, time, timedelta, timezone

from sqlalchemy import func, select

from app.db.session import SessionLocal
from app.models.task import Task
from app.models.user import User


TASK_COUNT = 200
TASK_TITLE_PREFIX = "Pagination demo task"


def get_existing_user(db, email: str, label: str) -> User:
    """Find an existing seed user without creating or modifying accounts."""
    if not email:
        raise RuntimeError(f"{label} email is missing from the environment.")

    user = db.scalar(
        select(User).where(User.email == email.strip().lower())
    )

    if user is None:
        raise RuntimeError(
            f"{label} account '{email}' was not found. "
            "Check SEED_USER1_EMAIL and SEED_USER2_EMAIL in .env."
        )

    return user


def due_datetime(day: date, minute: int = 0) -> datetime:
    """Build a consistent UTC due date."""
    return datetime.combine(
        day,
        time(hour=12, minute=minute),
        tzinfo=timezone.utc,
    )


def get_task_data(number: int, today: date) -> tuple:
    """Return the status, due date and description for one demo task."""

    if number <= 8:
        # Eight overdue tasks that are still unfinished.
        status = "todo" if number % 2 == 1 else "in_progress"
        due_day = today - timedelta(days=9 - number)
        group = "Overdue and unfinished"

    elif number <= 10:
        # Two completed overdue tasks. These must not appear in the overdue endpoint.
        status = "done"
        days_ago = 12 if number == 9 else 14
        due_day = today - timedelta(days=days_ago)
        group = "Overdue but completed"

    elif number <= 20:
        # Ten tasks due today.
        remaining = number - 11
        status = ("todo", "in_progress", "done")[
            remaining % 3
        ]
        due_day = today
        group = "Due today"

    elif number <= 50:
        # Thirty tasks spread across the next seven days.
        remaining = number - 21
        status = get_regular_status(remaining)
        days_ahead = (remaining % 7) + 1
        due_day = today + timedelta(days=days_ahead)
        group = "Due within seven days"

    elif number <= 170:
        # One hundred and twenty tasks with comfortably future dates.
        remaining = number - 11
        status = get_regular_status(remaining)
        days_ahead = number - 37
        due_day = today + timedelta(days=days_ahead)
        group = "Future"

    else:
        # Thirty tasks without a due date.
        remaining = number - 11
        status = get_regular_status(remaining)
        due_day = None
        group = "No due date"

    if due_day is None:
        due_date = None
    elif number == 11:
        due_date = due_datetime(due_day)
    else:
        due_date = due_datetime(due_day, minute=number % 60)

    description = (
        f"Demo task {number:03d}. Group: {group}. "
        "Use this task to explore pagination, filtering, summaries and due dates."
    )

    return status, due_date, description, group


def get_regular_status(index: int) -> str:
    """Keep the 200 tasks balanced across all three statuses.

    The first ten tasks have fixed statuses. The remaining 190 contain
    63 todo, 63 in_progress and 64 done tasks.
    """
    if index < 189:
        return ("todo", "in_progress", "done")[index % 3]

    return "done"


def main() -> None:
    """Update existing demo tasks and create only any missing numbered tasks."""
    user1_email = os.getenv("SEED_USER1_EMAIL", "")
    user2_email = os.getenv("SEED_USER2_EMAIL", "")

    today = datetime.now(timezone.utc).date()

    with SessionLocal() as db:
        user1 = get_existing_user(db, user1_email, "User 1")
        user2 = get_existing_user(db, user2_email, "User 2")

        if user1.id == user2.id:
            raise RuntimeError(
                "User 1 and User 2 must be two different accounts."
            )

        existing_tasks = db.scalars(
            select(Task).where(
                Task.user_id == user1.id,
                Task.title.like(f"{TASK_TITLE_PREFIX} %"),
            )
        ).all()

        tasks_by_title = {
            task.title: task for task in existing_tasks
        }

        created = 0
        updated = 0
        status_counts = Counter()
        group_counts = Counter()

        for number in range(1, TASK_COUNT + 1):
            title = f"{TASK_TITLE_PREFIX} {number:03d}"
            status, due_date, description, group = get_task_data(
                number,
                today,
            )

            task = tasks_by_title.get(title)

            if task is None:
                task = Task(
                    user_id=user1.id,
                    title=title,
                    description=description,
                    status=status,
                    due_date=due_date,
                )
                db.add(task)
                created += 1
            else:
                # Refresh existing rows instead of creating duplicates.
                task.description = description
                task.status = status
                task.due_date = due_date
                updated += 1

            status_counts[status] += 1
            group_counts[group] += 1

        db.commit()

        user2_task_count = db.scalar(
            select(func.count(Task.id)).where(
                Task.user_id == user2.id
            )
        )

    print(f"Demo date (UTC): {today.isoformat()}")
    print(f"User 1: {user1_email}")
    print(f"Tasks created: {created}")
    print(f"Tasks updated: {updated}")
    print()
    print("Due-date distribution:")
    for group, count in group_counts.items():
        print(f"  {group}: {count}")

    print()
    print("Status distribution:")
    for status in ("todo", "in_progress", "done"):
        print(f"  {status}: {status_counts[status]}")

    print()
    print(f"User 2: {user2_email}")
    print(f"Existing User 2 tasks left unchanged: {user2_task_count}")
    print("Seeding complete.")


if __name__ == "__main__":
    main()
