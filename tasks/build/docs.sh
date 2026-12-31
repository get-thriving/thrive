#!/usr/bin/env bash

#MISE description="Build documentation using mkdocs"
#USAGE flag "--log <log>" default="info" help="Log output" {
#USAGE   choices "info" "debug" "trace"
#USAGE }

set -e -o pipefail

mkdir -p secrets
touch secrets/Config.secrets # In build this doesn't exist
source tasks/_common.sh
source tasks/_sentry-build-canary.sh

mkdir -p .build-cache/docs

source src/Config.global

export PUBLIC_NAME
export AUTHOR
export COPYRIGHT
export SITE_URL="${RENDER_EXTERNAL_URL:-https://docs.get-thriving.com}"
# Material's notice about MkDocs 2.0, which this site isn't on (it is pinned
# below 2 in pyproject.toml).
export NO_MKDOCS_2_WARNING=true

log info "Building documentation"

# Install what the docs need, and leave the rest of the shared environment be:
# locally it also holds the other packages, which an exact sync would remove.
(cd src/docs && uv sync --active --inexact)

mkdocs build --config-file src/docs/mkdocs.yml --site-dir ../../.build-cache/docs --clean

log info "Documentation built in .build-cache/docs"

send_build_canary docs
