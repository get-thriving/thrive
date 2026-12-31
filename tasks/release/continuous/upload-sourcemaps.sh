#!/usr/bin/env bash

#MISE description="Upload the web apps' source maps to Sentry, from build:web-source-maps"
#USAGE flag "--log <log>" default="info" help="Log output" {
#USAGE   choices "info" "debug" "trace"
#USAGE }

# The platform builds the web apps from the same commit with no maps, and
# `build:web-source-maps` builds the same bytes here with them (ADR 0026).
#
# Nothing is written into the files, so the maps are matched by release and file
# name: the browser's files by their URL, which has a hash of their content in
# it, and the server's bundle by `app:///server/...` and a hash of its content
# as the dist. A build that differs finds no map, rather than the wrong one.

set -e -o pipefail

source tasks/_common.sh

# Each app, which is also its Sentry project, and where it serves its client
# files from (Vite's `base`).
APPS=(
    "webui /"
    "published /publish/build/"
)

# The dist the running server gives its events. It is worked out by the server's
# own code, as a map uploaded under any other dist is never found.
server_bundle_dist() {
    node --input-type=module -e '
        import { serverBundleDist } from "./src/core/jupiter/core/infra/telemetry/sentry/sentry-server.ts";
        console.log(serverBundleDist(process.argv[1]));
    ' "$1"
}

# The token is in secrets/Config.secrets; infra/Config.infra has a placeholder.
if [ -z "${SENTRY_AUTH_TOKEN:-}" ] || [ "$SENTRY_AUTH_TOKEN" = "FAKEFAKE" ]; then
    log info "No SENTRY_AUTH_TOKEN: not uploading source maps, so stack traces of this build will be minified"
    exit 0
fi

export SENTRY_AUTH_TOKEN
export SENTRY_ORG=get-thriving

for entry in "${APPS[@]}"; do
    read -r app base <<<"$entry"
    build="src/${app}/build"

    if [ ! -f "${build}/server/index.js" ]; then
        log info "No ${build}/server/index.js: run mise run build:web-source-maps first"
        exit 1
    fi
    dist=$(server_bundle_dist "${build}/server/index.js")

    log info "Uploading source maps of ${app} for release ${VERSION}"

    # `~` is Sentry's "any scheme and host", not a home directory.
    npx --no-install sentry-cli sourcemaps upload --project "$app" --release "$VERSION" \
        --url-prefix "~${base%/}" "${build}/client"
    npx --no-install sentry-cli sourcemaps upload --project "$app" --release "$VERSION" \
        --dist "$dist" --url-prefix "app:///server" "${build}/server"
done
