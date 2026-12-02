"""Verify Week 4.2 task requirements through FastAPI and a real PostgreSQL database."""

from fastapi.testclient import TestClient
import pytest

from datetime import datetime, timezone

from tests.api.helpers import add_task_record, create_task, task_payload

pytestmark = pytest.mark.api

YESTERDAY = "2026-12-01T00:00:00Z"
TODAY = "2026-12-02T00:00:00Z"
TOMORROW = "2026-12-03T00:00:00Z"


def test_s1_second_page_contains_tasks_four_to_six_and_total_seven(client: TestClient, make_headers):
    headers = make_headers("s1@example.com")
    for number in range(1, 8):
        create_task(client, headers, f"Task {number}")

    response = client.get("/tasks?limit=3&offset=3", headers=headers)

    assert response.status_code == 200
    assert [item["title"] for item in response.json()["tasks"]] == ["Task 4", "Task 5", "Task 6"]
    assert response.json()["total"] == 7


def test_s2_offset_past_end_returns_empty_page_and_total(client: TestClient, make_headers):
    headers = make_headers("s2@example.com")
    for number in range(3):
        create_task(client, headers, f"Task {number}")

    response = client.get("/tasks?limit=2&offset=20", headers=headers)

    assert response.status_code == 200
    assert response.json() == {"tasks": [], "total": 3}


@pytest.mark.parametrize("query", ["limit=0", "limit=51", "offset=-1"])
def test_s3_invalid_pagination_returns_400(client: TestClient, make_headers, query: str):
    headers = make_headers(f"s3-{query.replace('=', '-')}.example.com")

    response = client.get(f"/tasks?{query}", headers=headers)

    assert response.status_code == 400
    assert response.json()["detail"]


def test_s4_create_task_due_yesterday_returns_400(client: TestClient, make_headers):
    headers = make_headers("s4@example.com")

    response = client.post(
        "/tasks", headers=headers, json=task_payload("Past task", due_date=YESTERDAY)
    )

    assert response.status_code == 400
    assert "due_date" in response.text


def test_s5_create_task_due_today_returns_201(client: TestClient, make_headers):
    headers = make_headers("s5@example.com")

    response = client.post(
        "/tasks", headers=headers, json=task_payload("Today task", due_date=TODAY)
    )

    assert response.status_code == 201
    assert response.json()["title"] == "Today task"


def test_s6_title_update_preserves_existing_overdue_due_date(client: TestClient, make_headers, db_session):
    headers = make_headers("s6@example.com")
    task = add_task_record(db_session, "s6@example.com", "Overdue title", datetime(2026, 12, 1, tzinfo=timezone.utc))

    response = client.patch(f"/tasks/{task.id}", headers=headers, json={"title": "Updated title"})

    assert response.status_code == 200
    assert response.json()["title"] == "Updated title"
    assert response.json()["due_date"].startswith("2026-12-01")


def test_s7_overdue_endpoint_returns_only_yesterday_todo_task(client: TestClient, make_headers, db_session):
    headers = make_headers("s7@example.com")
    add_task_record(db_session, "s7@example.com", "Done yesterday", datetime(2026, 12, 1, tzinfo=timezone.utc), "done")
    add_task_record(db_session, "s7@example.com", "Todo yesterday", datetime(2026, 12, 1, tzinfo=timezone.utc))
    create_task(client, headers, "Due tomorrow", due_date=TOMORROW)
    create_task(client, headers, "No due date")

    response = client.get("/tasks/overdue", headers=headers)

    assert response.status_code == 200
    assert [item["title"] for item in response.json()] == ["Todo yesterday"]


def test_s8_overdue_endpoint_is_scoped_to_signed_in_user(client: TestClient, make_headers, db_session):
    first_user = make_headers("s8-first@example.com")
    second_user = make_headers("s8-second@example.com")
    add_task_record(db_session, "s8-first@example.com", "First user's overdue", datetime(2026, 12, 1, tzinfo=timezone.utc))
    add_task_record(db_session, "s8-second@example.com", "Second user's overdue", datetime(2026, 12, 1, tzinfo=timezone.utc))

    first_response = client.get("/tasks/overdue", headers=first_user)
    second_response = client.get("/tasks/overdue?user_id=1", headers=second_user)

    assert [item["title"] for item in first_response.json()] == ["First user's overdue"]
    assert [item["title"] for item in second_response.json()] == ["Second user's overdue"]


def test_s9_empty_task_summary_returns_zero_counts(client: TestClient, make_headers):
    headers = make_headers("s9@example.com")

    response = client.get("/tasks/summary", headers=headers)

    assert response.status_code == 200
    assert response.json() == {
        "todo": 0, "in_progress": 0, "done": 0, "overdue": 0, "total": 0
    }


def test_s10_summary_counts_each_status_and_total(client: TestClient, make_headers, db_session):
    headers = make_headers("s10@example.com")
    add_task_record(db_session, "s10@example.com", "Todo", datetime(2026, 12, 1, tzinfo=timezone.utc))
    add_task_record(db_session, "s10@example.com", "In progress", datetime(2026, 12, 2, tzinfo=timezone.utc), "in_progress")
    add_task_record(db_session, "s10@example.com", "Done", datetime(2026, 12, 3, tzinfo=timezone.utc), "done")

    response = client.get("/tasks/summary", headers=headers)
    summary = response.json()

    assert response.status_code == 200
    assert summary == {"todo": 1, "in_progress": 1, "done": 1, "overdue": 1, "total": 3}
    assert summary["todo"] + summary["in_progress"] + summary["done"] == summary["total"]


def test_extra_status_filter_is_applied_before_pagination(client: TestClient, make_headers):
    headers = make_headers("extra-filter-page@example.com")
    create_task(client, headers, "Todo 1")
    create_task(client, headers, "Done 1", status="done")
    create_task(client, headers, "Todo 2")
    create_task(client, headers, "Done 2", status="done")

    response = client.get("/tasks?status=done&limit=1&offset=1", headers=headers)

    assert response.status_code == 200
    assert [item["title"] for item in response.json()["tasks"]] == ["Done 2"]
    assert response.json()["total"] == 2


def test_extra_task_due_today_is_not_overdue(client: TestClient, make_headers):
    headers = make_headers("extra-overdue-boundary@example.com")
    create_task(client, headers, "Due today", due_date=TODAY)

    response = client.get("/tasks/overdue", headers=headers)

    assert response.status_code == 200
    assert response.json() == []


def test_extra_summary_does_not_include_another_users_tasks(client: TestClient, make_headers):
    first_user = make_headers("extra-summary-first@example.com")
    second_user = make_headers("extra-summary-second@example.com")
    create_task(client, first_user, "First user's task")
    create_task(client, second_user, "Second user's done task", status="done")

    response = client.get("/tasks/summary", headers=first_user)

    assert response.json() == {"todo": 1, "in_progress": 0, "done": 0, "overdue": 0, "total": 1}


def test_extra_changing_overdue_due_date_is_rejected_but_clearing_is_allowed(
    client: TestClient, make_headers, db_session
):
    headers = make_headers("extra-date-change@example.com")
    task = add_task_record(db_session, "extra-date-change@example.com", "Overdue", datetime(2026, 12, 1, tzinfo=timezone.utc))

    changed_past_date = client.patch(
        f"/tasks/{task.id}",
        headers=headers,
        json={"due_date": "2026-12-01T01:00:00Z"},
    )
    cleared_date = client.patch(
        f"/tasks/{task.id}", headers=headers, json={"due_date": None}
    )

    assert changed_past_date.status_code == 400
    assert cleared_date.status_code == 200
    assert cleared_date.json()["due_date"] is None


def test_extra_crud_auth_and_status_transition_regressions(client: TestClient, make_headers):
    headers = make_headers("extra-crud@example.com")
    task = create_task(client, headers, "CRUD")

    assert client.get(f"/tasks/{task["id"]}", headers=headers).status_code == 200
    invalid_filter = client.get("/tasks?status=blocked", headers=headers)
    assert invalid_filter.status_code == 400
    completed = client.patch(
        f"/tasks/{task["id"]}", headers=headers, json={"status": "done"}
    )
    assert completed.status_code == 200
    invalid_transition = client.patch(
        f"/tasks/{task["id"]}", headers=headers, json={"status": "todo"}
    )
    assert invalid_transition.status_code == 409
    assert client.delete(f"/tasks/{task["id"]}", headers=headers).status_code == 204
    assert client.get(f"/tasks/{task["id"]}", headers=headers).status_code == 404


def test_extra_health_auth_register_and_login(client: TestClient):
    health = client.get("/health")
    assert health.status_code == 200

    registered = client.post(
        "/auth/register",
        json={"email": "auth-check@example.com", "password": "test-password-123"},
    )
    assert registered.status_code == 201
    login = client.post(
        "/auth/login",
        json={"email": "auth-check@example.com", "password": "test-password-123"},
    )
    assert login.status_code == 200
    assert login.json()["access_token"]
    wrong_password = client.post(
        "/auth/login",
        json={"email": "auth-check@example.com", "password": "wrong-password"},
    )
    assert wrong_password.status_code == 401
    duplicate = client.post(
        "/auth/register",
        json={"email": "auth-check@example.com", "password": "test-password-123"},
    )
    assert duplicate.status_code == 409


def test_extra_task_endpoints_require_authentication(client: TestClient):
    assert client.get("/tasks").status_code == 401
    assert client.get("/tasks/overdue").status_code == 401
    assert client.get("/tasks/summary").status_code == 401


def test_extra_health_dependency_failure_returns_503(client, monkeypatch):
    from app.repositories.health_repository import HealthRepository

    def unavailable(self):
        raise RuntimeError("database unavailable in test")

    monkeypatch.setattr(HealthRepository, "database_is_available", unavailable)
    response = client.get("/health")

    assert response.status_code == 503
    assert response.json()["detail"] == "Database unavailable"


def test_extra_unexpected_exception_returns_generic_500(client, make_headers):
    from app.routes.task_routes import get_task_controller
    from app.main import app

    def fail_controller():
        raise RuntimeError("internal test failure")

    app.dependency_overrides[get_task_controller] = fail_controller
    headers = make_headers("unexpected-error@example.com")
    response = client.get("/tasks", headers=headers)

    assert response.status_code == 500
    assert response.json()["detail"] == "An unexpected server error occurred"


def test_extra_task_list_keeps_soonest_due_date_first_and_nulls_last(client, make_headers):
    headers = make_headers("extra-ordering@example.com")
    create_task(client, headers, "Later due", due_date="2026-12-10T00:00:00Z")
    create_task(client, headers, "No due date")
    create_task(client, headers, "Sooner due", due_date=TOMORROW)

    response = client.get("/tasks", headers=headers)

    assert response.status_code == 200
    assert [task["title"] for task in response.json()["tasks"]] == [
        "Sooner due", "Later due", "No due date"
    ]
    assert response.json()["total"] == 3


def test_extra_overdue_tasks_are_ordered_most_overdue_first(client, make_headers, db_session):
    headers = make_headers("extra-overdue-order@example.com")
    add_task_record(
        db_session,
        "extra-overdue-order@example.com",
        "Less overdue",
        datetime(2026, 12, 1, tzinfo=timezone.utc),
    )
    add_task_record(
        db_session,
        "extra-overdue-order@example.com",
        "Most overdue",
        datetime(2026, 11, 28, tzinfo=timezone.utc),
    )

    response = client.get("/tasks/overdue", headers=headers)

    assert [task["title"] for task in response.json()] == ["Most overdue", "Less overdue"]
