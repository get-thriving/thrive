#!/usr/bin/env bash

#MISE description="Run the linters and type checkers of every package (not the tests: see test)"
#MISE depends=["lint:tasks", "lint:lint"]
#USAGE flag "--log <log>" default="info" help="Log output" {
#USAGE   choices "info" "debug" "trace"
#USAGE }

set -e -o pipefail

source tasks/_common.sh

