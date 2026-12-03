# Decision 0004: Use the UTC Calendar Date for Due-Date Rules

## Why?

Week 4.2 requirement NR-2 says that a task cannot be created with a due date earlier than today, and that an existing due date cannot be changed to a past date.

The brief also requires the project to define what "today" means and make the current date replaceable in tests.

Using the machine's local date would make the result depend on the timezone configured on the host running the API.

The API may run on a Codespace, a Docker container, or another environment, and those environments should apply the same rule.

## Decision

The project defines **today as the current calendar date in UTC**.

The implementation follows this rule:

- `utc_today()` gets the current UTC date using `datetime.now(timezone.utc).date()`.
- Offset-aware due-date timestamps are converted to UTC before their calendar date is compared or before they are stored.
- Naive due-date timestamps are treated as UTC, rather than being interpreted using the host machine's local timezone.
- `TaskService` receives a `today_provider` dependency. Production uses `utc_today`; unit tests inject a fixed date provider so date-related behaviour can be tested deterministically.
- A due date equal to today's UTC date is accepted.
- A due date before today's UTC date is rejected when creating a task or when changing its due date.
- An existing overdue due date may remain unchanged while other task fields, such as the title or status, are updated.

The implementation is in `app/services/task_service.py`, as:

- `utc_today`
- `normalize_due_date`
- `due_date_as_utc_date`
- The `TaskService` constructor
- The due-date validation methods

## Consequences

- The same timestamp is evaluated against the same calendar date regardless of the server's local timezone.
- Unit tests can cover yesterday, today, and future dates by injecting a fixed date; they do not need to wait or change the machine clock.
- Offset-aware timestamps are compared consistently after conversion to UTC.
- A naive timestamp is assumed to represent UTC. Clients should preferably send timezone-aware timestamps with an explicit offset so that their intended instant is unambiguous.
- Around midnight, the UTC date may differ from the calendar date in a user's local timezone. The API intentionally applies the UTC rule consistently rather than switching rules based on the user's or server's location.

## Verification

The test suite includes unit coverage for:

- Rejecting a due date from yesterday.
- Accepting a due date from today.
- Preserving an unchanged overdue date during an unrelated update.
- Rejecting a changed due date in the past.
- UTC conversion.
- The injected date provider.

The PostgreSQL test container should exit with code `0`.
