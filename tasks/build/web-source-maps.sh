#!/usr/bin/env bash

#MISE description="Build the web apps with their source maps, for release:continuous:upload-sourcemaps"
#USAGE flag "--log <log>" default="info" help="Log output" {
#USAGE   choices "info" "debug" "trace"
#USAGE }

# The platform builds the web apps' images from their Dockerfiles with no maps.
# This builds the same commit here, as their Dockerfiles do but with
# BUILD_SOURCE_MAPS=hidden: the same bytes, plus the maps, which
# `release:continuous:upload-sourcemaps` then sends to Sentry (ADR 0026). It
# wants the dependencies installed and the API client compiled, as
# `mise run install` and `mise run prepare` leave them.

set -e -o pipefail

source tasks/_common.sh

for app in webui published; do
  log info "Building $app with its source maps"
  (cd "src/$app" && rm -rf build && BUILD_SOURCE_MAPS=hidden pnpm exec react-router build)
done
