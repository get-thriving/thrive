#!/usr/bin/env bash

#MISE description="Run the unit tests of every package, with coverage"
#USAGE flag "--lang <lang>" default="all" help="Which unit tests to run" {
#USAGE   choices "all" "python" "ts"
#USAGE }
#USAGE flag "--storage <storage>" default="sqlite" help="The storage core's tests run on (the framework's run on both)" {
#USAGE   choices "sqlite" "postgres"
#USAGE }
#USAGE flag "--no-files" help="Leave the coverage of each file out of the report at the end"
#USAGE flag "--shard <shard>" help="Run one shard (i/n) of the tests of --lang, keeping its results for --merge, with no report"
#USAGE flag "--merge" help="Merge the results the shards of the tests of --lang kept, and report on them"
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
#
# CI splits the tests of each language over machines. Each runs `--lang <lang>
# --shard i/n`, which keeps its results and its coverage in
# `.build-cache/test/blob/<lang>`. One more machine gathers them there and runs
# `--lang <lang> --merge`, which makes of them the JUnit file and the coverage a
# whole run makes, and reports on them.

: "${usage_lang:=all}"
: "${usage_storage:=sqlite}"
: "${usage_no_files:=}"
: "${usage_shard:=}"
: "${usage_merge:=}"

set -e -o pipefail

source tasks/_common.sh

OUT=.build-cache/test
BLOBS="$OUT/blob"
# vitest's default of 5s a test is too short for the tests that render a whole
# page on a busy machine, such as a CI runner, though they do not hang.
TS_TEST_TIMEOUT=15000

if [[ -n "$usage_shard" && -n "$usage_merge" ]]; then
    log error "Run a shard of the tests or merge the shards, not both"
    exit 1
fi
if [[ (-n "$usage_shard" || -n "$usage_merge") && "$usage_lang" == "all" ]]; then
    log error "Say whose tests to run in shards: --lang python or --lang ts"
    exit 1
fi
# What names a shard's results: 2-of-4 for --shard 2/4.
PART="${usage_shard//\//-of-}"

rm -rf "$OUT/coverage" "$OUT/python-junit.xml" "$OUT/ts-junit.xml"
mkdir -p "$OUT"

failed=()

if [[ "$usage_lang" == "all" || "$usage_lang" == "python" ]]; then
    if [[ -n "$usage_merge" ]]; then
        log info "Merging the shards of the Python unit tests"
        mkdir -p "$OUT/coverage/python"
        if ! {
            coverage combine --rcfile=tasks/_resources/test/coveragerc --keep \
                "$BLOBS"/python/*.coverage &&
                coverage json --rcfile=tasks/_resources/test/coveragerc -q &&
                coverage html --rcfile=tasks/_resources/test/coveragerc -q &&
                python - "$OUT/python-junit.xml" "$BLOBS"/python/junit-*.xml <<'MERGE'
"""One JUnit file of the test suites of each shard's."""
import sys
from xml.etree import ElementTree

merged = ElementTree.Element("testsuites")
for path in sys.argv[2:]:
    merged.extend(ElementTree.parse(path).getroot().iter("testsuite"))  # nosec B314
ElementTree.ElementTree(merged).write(sys.argv[1], encoding="utf-8")
MERGE
        }; then
            failed+=("python")
        fi
    else
        if [[ -n "$usage_shard" ]]; then
            log info "Running shard $usage_shard of the Python unit tests"
            # The report, and the coverage gate with it, come once the shards
            # are merged: a shard alone covers only part of the code.
            mkdir -p "$BLOBS/python"
            part=(--shard "$usage_shard" --cov-report= --junitxml="$BLOBS/python/junit-$PART.xml")
        else
            log info "Running the Python unit tests"
            part=(--cov-report=json --cov-report=html --junitxml="$OUT/python-junit.xml")
        fi
        if ! pytest \
            -c tasks/_resources/test/pytest.ini \
            --rootdir . \
            -n "${PYTEST_WORKERS:-auto}" \
            --storage "$usage_storage" \
            -v \
            --cov \
            --cov-config=tasks/_resources/test/coveragerc \
            "${part[@]}"; then
            failed+=("python")
        fi
        if [[ -n "$usage_shard" ]]; then
            mv "$OUT/coverage/python/.coverage" "$BLOBS/python/$PART.coverage"
            if [[ ${#failed[@]} -gt 0 ]]; then
                log error "Unit tests failed: python, shard $usage_shard"
                exit 1
            fi
            exit 0
        fi
    fi
fi

if [[ "$usage_lang" == "all" || "$usage_lang" == "ts" ]]; then
    if [[ ! -d gen/ts/webapi-client/dist ]]; then
        log error "The TypeScript WebAPI client is not compiled: run mise run prepare first"
        exit 1
    fi
    if [[ -n "$usage_shard" ]]; then
        log info "Running shard $usage_shard of the TypeScript unit tests"
        # The report, and the coverage gate with it, come once the shards are
        # merged: a shard alone covers only part of the code.
        if ! npx vitest run \
            --config tasks/_resources/test/vitest.config.ts \
            --coverage \
            --testTimeout="$TS_TEST_TIMEOUT" \
            --shard="$usage_shard" \
            --reporter=default \
            --reporter=blob \
            --outputFile.blob="$BLOBS/ts/$PART.blob"; then
            log error "Unit tests failed: typescript, shard $usage_shard"
            exit 1
        fi
        exit 0
    elif [[ -n "$usage_merge" ]]; then
        log info "Merging the shards of the TypeScript unit tests"
        if ! npx vitest run \
            --config tasks/_resources/test/vitest.config.ts \
            --coverage \
            --merge-reports="$BLOBS/ts"; then
            failed+=("typescript")
        fi
    else
        log info "Running the TypeScript unit tests"
        if ! npx vitest run \
            --config tasks/_resources/test/vitest.config.ts \
            --coverage \
            --testTimeout="$TS_TEST_TIMEOUT"; then
            failed+=("typescript")
        fi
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
