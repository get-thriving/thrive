#!/bin/sh
# Builds a React Router app and sends its source maps to Sentry (ADR 0025).
#
# Run from the app's directory, by its Dockerfile:
#
#   RUN --mount=type=secret,id=SENTRY_AUTH_TOKEN,required=false \
#       sh ../core/jupiter/core/infra/sentry/build-with-source-maps.sh
#
# The token is a build secret, so it is not in the image; Render passes a
# service's environment variables to its Docker build as secrets of that name.
# With none, the app is built as it was, without maps. `SENTRY_SERVICE` names the
# Sentry project, as it names the `service` tag of what the app sends.
set -eu

secret=/run/secrets/SENTRY_AUTH_TOKEN
if [ -z "${SENTRY_AUTH_TOKEN:-}" ] && [ -r "$secret" ]; then
  SENTRY_AUTH_TOKEN="$(cat "$secret")"
  export SENTRY_AUTH_TOKEN
fi

# The Vite config makes the maps while there is a token to send them with.
pnpm exec react-router build

node ../core/jupiter/core/infra/sentry/upload-sourcemaps.mjs \
  "${SENTRY_SERVICE:?SENTRY_SERVICE names the Sentry project}" build
