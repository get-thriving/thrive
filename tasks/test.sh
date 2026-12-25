#!/usr/bin/env bash

#MISE description="Run the unit tests of every package, with coverage"
#USAGE flag "--lang <lang>" default="all" help="Which unit tests to run" {
#USAGE   choices "all" "python" "ts"
#USAGE }
#USAGE flag "--storage <storage>" default="sqlite" help="The storage core's tests run on (the framework's run on both)" {
#USAGE   choices "sqlite" "postgres"
#USAGE }
#USAGE flag "--no-files" help="Leave the coverage of each file out of the report at the end"
#USAGE flag "--log <log>" default="info" help="Log output" {
#USAGE   choices "info" "debug" "trace"
#USAGE }

# The unit tests of the Python packages run in one pytest run, and those of the
# TypeScript and JavaScript packages in one vitest run, each measuring coverage over
# every source file of every package. At the end comes one report over both: the
# tests that ran, and the coverage by file, by package and of the whole code base.
# The Python tests run on one worker per CPU (pytest-xdist), each with its own
# copy of the seed database (ADR 0027). The integration tests are `test:int`.
#
# The framework's storage tests run on SQLite and on Postgres. The tests of the
# use cases and services of core run on SQLite, or on Postgres with
# `--storage postgres`. Postgres is a throwaway server each worker starts from the
# server programs `mise install` puts on the path (or `TEST_POSTGRES_BIN_DIR`, or
# a running server at `TEST_POSTGRES_URL`).

: "${usage_lang:=all}"
: "${usage_storage:=sqlite}"
: "${usage_no_files:=}"

set -e -o pipefail

source tasks/_common.sh

OUT=.build-cache/test

rm -rf "$OUT/coverage" "$OUT/python-junit.xml" "$OUT/ts-junit.xml"
mkdir -p "$OUT"

failed=()

if [[ "$usage_lang" == "all" || "$usage_lang" == "python" ]]; then
    log info "Running the Python unit tests"
    if ! pytest \
        -c tasks/_resources/test/pytest.ini \
        --rootdir . \
        -n "${PYTEST_WORKERS:-auto}" \
        --storage "$usage_storage" \
        -v \
        --cov \
        --cov-config=tasks/_resources/test/coveragerc \
        --cov-report=json \
        --cov-report=html \
        --junitxml="$OUT/python-junit.xml"; then
        failed+=("python")
    fi
fi

if [[ "$usage_lang" == "all" || "$usage_lang" == "ts" ]]; then
    if [[ ! -d gen/ts/webapi-client/dist ]]; then
        log error "The TypeScript WebAPI client is not compiled: run mise run prepare first"
        exit 1
    fi
    log info "Running the TypeScript unit tests"
    if ! npx vitest run \
        --config tasks/_resources/test/vitest.config.ts \
        --coverage; then
        failed+=("typescript")
    fi
fi

# The report fails when the Python code is short of full coverage, or the
# TypeScript code below its floor (ADR 0027).
if ! python tasks/_resources/test/report.py --out "$OUT" ${usage_no_files:+--no-files}; then
    failed+=("coverage")
fi

if [[ ${#failed[@]} -gt 0 ]]; then
    log error "Unit tests failed: ${failed[*]}"
    exit 1
fi
