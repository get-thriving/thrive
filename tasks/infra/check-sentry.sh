#!/usr/bin/env bash

#MISE description="Check that each deployed service's canary reached its Sentry project"
#USAGE flag "--log <log>" default="info" help="Log output" {
#USAGE   choices "info" "debug" "trace"
#USAGE }
#USAGE flag "--wait <seconds>" default="600" help="How long to wait for a deploy that is still rolling out"

set -e -o pipefail

source tasks/_common.sh

: "${usage_wait:=600}"

# The version that was deployed, and the token that reads Sentry.
# shellcheck disable=SC1091
source src/Config.global
# shellcheck disable=SC1091
source secrets/Config.secrets

log info "Checking the Sentry canaries of version $VERSION"

# Exits non-zero, and says which service, if one did not report. See ADR 0025.
uv run python -m jupiter.framework.telemetry.sentry.canary_check \
  --token "$SENTRY_AUTH_TOKEN" \
  --organization get-thriving \
  --release "$VERSION" \
  --wait "$usage_wait"
