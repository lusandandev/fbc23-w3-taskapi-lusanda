Test Plan

## Approach

Two layers:

1. **Unit/service tests** use an in-memory fake task repository and an injected fixed date provider. They do not need PostgreSQL or network access. These tests isolate service rules and edge cases.
2. **API tests** use FastAPI `TestClient` against a dedicated PostgreSQL test database. They cover routing, request handling, authentication, persistence, ownership, HTTP responses, and integration with repositories.

API test fixtures clear the `tasks` and `users` tables before each test. API tests require `TEST_DATABASE_URL`; the fixture fails if it points at the development `DATABASE_URL`. The task-service and API fixtures use a fixed date of **2 December 2026** so date-boundary tests are deterministic. The service receives the date through its `today_provider` dependency.

## A. Required scenarios

| ID | Test | Bug it should catch |
|---|---|---|
| S-1 | `test_s1_second_page_contains_tasks_four_to_six_and_total_seven` | With seven tasks and `limit=3&offset=3`, the page contains tasks 4–6 and reports the filtered total of 7. Catches incorrect offset/limit slicing or a total calculated after pagination. |
| S-2 | `test_s2_offset_past_end_returns_empty_page_and_total` | An offset beyond the last task returns an empty page, preserves the correct total, and does not return an error. |
| S-3 | `test_s3_invalid_pagination_returns_400` | `limit=0`, `limit=51`, and `offset=-1` each return HTTP 400 with a useful detail. This is parameterized into three test cases. |
| S-4 | `test_s4_create_task_due_yesterday_returns_400` | Creating a task with yesterday's due date is rejected with HTTP 400. |
| S-5 | `test_s5_create_task_due_today_returns_201` | Creating a task due today is allowed and returns HTTP 201. Protects the inclusive today boundary. |
| S-6 | `test_s6_title_update_preserves_existing_overdue_due_date` | A task that is already overdue can have its title updated without changing its due date; the API returns HTTP 200 and retains the original date. |
| S-7 | `test_s7_overdue_endpoint_returns_only_yesterday_todo_task` | The overdue endpoint includes yesterday's unfinished task, but excludes a completed task, a task due tomorrow, and a task with no due date. |
| S-8 | `test_s8_overdue_endpoint_is_scoped_to_signed_in_user` | Two authenticated users see only their own overdue tasks. A query-string `user_id` does not let one user read another user's tasks. |
| S-9 | `test_s9_empty_task_summary_returns_zero_counts` | A user with no tasks receives zero for every summary count rather than an error or null values. |
| S-10 | `test_s10_summary_counts_each_status_and_total` | Summary counts for `todo`, `in_progress`, and `done` are correct and add up to `total`; overdue is counted separately. |

## B. Additional API scenarios

The brief asks for at least four additional scenarios. The repository contains eleven additional API test functions, exceeding that minimum.

| Additional scenario | Test | Bug it should catch |
|---|---|---|
| EX-1 – Combine filtering and pagination | `test_extra_status_filter_is_applied_before_pagination` | The status filter is applied before `limit` and `offset`; the returned total counts only matching tasks. |
| EX-2 – Overdue date boundary | `test_extra_task_due_today_is_not_overdue` | A task due today is not overdue. Catches changing the strict past-date comparison into an inclusive comparison. |
| EX-3 – Summary ownership | `test_extra_summary_does_not_include_another_users_tasks` | Another user's tasks do not affect the signed-in user's summary. |
| EX-4 – Updating an overdue due date | `test_extra_changing_overdue_due_date_is_rejected_but_clearing_is_allowed` | Changing an existing overdue date to another past date is rejected, while explicitly clearing the date is allowed. |
| EX-5 – Existing CRUD and status regressions | `test_extra_crud_auth_and_status_transition_regressions` | Existing get, list-filter validation, completion, invalid `done`-to-`todo` transition, delete, and post-delete not-found behaviour remain intact. |
| EX-6 – Health and authentication flow | `test_extra_health_auth_register_and_login` | Health responds successfully; registration and login work; a wrong password is rejected; duplicate registration returns conflict. |
| EX-7 – Authentication required | `test_extra_task_endpoints_require_authentication` | Task list, overdue, and summary endpoints reject unauthenticated requests with HTTP 401. |
| EX-8 – Health dependency failure | `test_extra_health_dependency_failure_returns_503` | A database availability failure is translated into HTTP 503 with a safe message. |
| EX-9 – Unexpected exception handling | `test_extra_unexpected_exception_returns_generic_500` | An unexpected controller exception returns a generic HTTP 500 response rather than exposing the internal exception. |
| EX-10 – Task-list ordering | `test_extra_task_list_keeps_soonest_due_date_first_and_nulls_last` | Tasks retain soonest-due-date-first ordering, with tasks without due dates last. |
| EX-11 – Overdue ordering | `test_extra_overdue_tasks_are_ordered_most_overdue_first` | The most overdue task appears first. |

## C. Unit tests

### Task service (`tests/test_task_service.py`)

| Test | Bug it should catch |
|---|---|
| `test_create_task_uses_authenticated_user_and_default_status` | A created task is assigned to the authenticated user and receives the default `todo` status. |
| `test_list_tasks_can_filter_by_status` | The service returns only tasks matching the requested status. |
| `test_list_tasks_applies_limit_offset_and_keeps_filtered_total` | The service applies pagination while retaining the pre-pagination total. |
| `test_list_tasks_rejects_unknown_status` | Unsupported status filters raise the expected service error. |
| `test_get_task_returns_only_task_owned_by_user` | A user can retrieve their own task but cannot retrieve another user's task. |
| `test_update_task_applies_only_supplied_fields` | A partial update changes only fields supplied by the client. |
| `test_done_task_cannot_move_back_to_todo` | A completed task cannot transition back to `todo`. |
| `test_delete_task_removes_owned_task` | Deleting an owned task removes it from the repository. |
| `test_update_missing_task_returns_not_found` | Updating a nonexistent task raises the not-found service error. |
| `test_create_task_rejects_due_date_yesterday` | The service rejects a new task whose due date is before the injected current date. |
| `test_create_task_accepts_due_date_today` | The service accepts a due date equal to the injected current date and normalizes it to UTC. |
| `test_update_title_keeps_existing_overdue_due_date` | Updating a non-date field does not invalidate an unchanged overdue due date. |
| `test_update_rejects_changing_due_date_to_yesterday` | A date change to a past date is rejected. |
| `test_update_can_clear_an_overdue_due_date` | An overdue due date can be explicitly cleared. |
| `test_equivalent_naive_due_date_does_not_count_as_changing_an_overdue_date` | A naive date equivalent to the stored UTC date is treated as unchanged rather than as a new past-date change. |
| `test_overdue_tasks_exclude_done_today_and_missing_due_dates` | The overdue service excludes completed tasks, tasks due today, and tasks without a due date. |
| `test_task_summary_returns_zero_counts_and_user_scoped_counts` | A user with no owned tasks receives zero counts even when another user has a task. |
| `test_task_summary_status_counts_add_up_to_total` | Status counts are correct and their sum equals the total. |

### Configuration, security, date conversion, and database session tests (`tests/test_config_security_db.py`)

| Test | Bug it should catch |
|---|---|
| `test_settings_load_and_cache_valid_environment` | Valid environment settings load successfully and the settings object is cached. |
| `test_settings_reject_invalid_environment` | Invalid database URL, non-PostgreSQL URL, short JWT secret, non-integer expiry, and non-positive expiry are rejected. This is parameterized into five test cases. |
| `test_settings_reject_missing_required_environment` | Missing required JWT configuration is rejected clearly. |
| `test_password_hash_and_access_token_round_trip` | Passwords are hashed and verified, wrong passwords fail, valid tokens identify the user, and malformed tokens are rejected. |
| `test_expired_access_token_is_rejected` | An expired access token cannot authenticate a user. |
| `test_due_date_conversion_uses_utc_and_naive_values_use_their_date` | Offset-aware timestamps are converted to their UTC calendar date; naive timestamps use their stated date and are normalized to UTC. |
| `test_database_session_factory_and_generator_cleanup` | The database session factory can create a session and the dependency generator closes/cleans up sessions. |

## D. Test data independence and execution

- Unit tests create a fresh fake repository for each case and use a fixed date provider where date rules are exercised.
- API tests use the isolated PostgreSQL test database and clear task/user rows before each test.
- Environment-variable tests use pytest monkeypatching and clear the settings cache after each case.
- The test suite is split into fast unit/service tests and PostgreSQL-backed API tests so service rules can be tested without database/network dependencies, while API tests verify the components together.

Commands used for verification:

```bash
# Unit/service tests in the Docker test image
pytest -q -m "not api"

# Complete PostgreSQL-backed suite and coverage gate
# (run from the project root with .env configured)
docker compose run --build --rm test
```