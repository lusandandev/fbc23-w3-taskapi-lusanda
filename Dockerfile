# Install the pinned runtime and test packages without contacting PyPI.
FROM python:3.12-slim AS dependencies
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1
COPY requirements.txt .
COPY wheelhouse/ /wheelhouse/
RUN python -m pip install \
    --no-cache-dir \
    --no-index \
    --find-links=/wheelhouse \
    -r requirements.txt \
    && rm -rf /wheelhouse

# Build gate: unit/service tests run while the API image is being built.
# PostgreSQL API tests run in the Compose `test` service after the test DB is healthy.
FROM dependencies AS test
COPY . .
RUN pytest -q -m "not api"
CMD ["pytest", "-q", "--cov=app", "--cov-report=term-missing", "--cov-fail-under=80"]

# Keep the runtime image small: copy only application files and installed packages.
# Building this target necessarily builds the `test` stage first, so unit-test failures
# stop the API image build. Compose then runs the full PostgreSQL-backed coverage gate.
FROM python:3.12-slim AS runtime
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1
COPY --from=test /usr/local/lib/python3.12/site-packages/ /usr/local/lib/python3.12/site-packages/
COPY --from=test /usr/local/bin/ /usr/local/bin/
COPY --from=test /app/app ./app
COPY --from=test /app/alembic ./alembic
COPY --from=test /app/alembic.ini ./alembic.ini
COPY --from=test /app/scripts ./scripts
EXPOSE 8000
CMD ["sh", "-c", "alembic upgrade head && exec uvicorn app.main:app --host 0.0.0.0 --port 8000"]
