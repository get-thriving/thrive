#!/usr/bin/env bash
# Type check the unit tests of the package in the current directory (ADR 0027).
#
# Mypy's `--package` leaves out the `*.test.py` files, whose names are no module
# names, so they are given to it as files. Tests may say `Any`: fakes and
# builders stand in for anything.

set -euo pipefail

CONFIG="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/mypy"

mapfile -t TEST_FILES < <(git ls-files --cached --others --exclude-standard -- '*.test.py')

if [ "${#TEST_FILES[@]}" -eq 0 ]; then
    exit 0
fi

uv run mypy --config="$CONFIG" --explicit-package-bases --show-absolute-path \
    --disable-error-code=explicit-any "${TEST_FILES[@]}"
