#!/usr/bin/env bash

#MISE description="Upload a desktop or mobile shell's source maps to Sentry, and remove them from the build"
#USAGE arg "<project>" help="The Sentry project: desktop or mobile"
#USAGE arg "<dir>" help="The shell's build, such as src/desktop/dist"
#USAGE flag "--log <log>" default="info" help="Log output" {
#USAGE   choices "info" "debug" "trace"
#USAGE }

# The shells are shipped as they are built, so their builds call this between
# building the pages and packaging them (ADR 0026). `sentry-cli` writes a debug
# id into each file and its map, so a map cannot be matched to the wrong build.

set -e -o pipefail

source tasks/_common.sh

project=${1:?the Sentry project is missing}
dir=${2:?the build directory is missing}

# A map is the whole source and is not for shipping, so none is left behind,
# whether it was uploaded, there was no token, or the upload failed.
trap 'find "$dir" -name "*.map" -type f -delete' EXIT

# The token is in secrets/Config.secrets; infra/Config.infra has a placeholder.
if [ -z "${SENTRY_AUTH_TOKEN:-}" ] || [ "$SENTRY_AUTH_TOKEN" = "FAKEFAKE" ]; then
    log info "No SENTRY_AUTH_TOKEN: not uploading source maps, so stack traces of this build will be minified"
    exit 0
fi

export SENTRY_AUTH_TOKEN
export SENTRY_ORG=get-thriving

log info "Uploading source maps of ${project} for release ${VERSION}"

npx --no-install sentry-cli sourcemaps inject "$dir"
npx --no-install sentry-cli sourcemaps upload --project "$project" --release "$VERSION" "$dir"
