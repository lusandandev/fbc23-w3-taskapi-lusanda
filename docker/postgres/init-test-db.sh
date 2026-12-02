#!/bin/sh
# Create a separate database for API tests; never point tests at development data.
set -eu
TEST_DB_NAME="${POSTGRES_TEST_DB:-taskdb_test}"
createdb --username "$POSTGRES_USER" "$TEST_DB_NAME"
