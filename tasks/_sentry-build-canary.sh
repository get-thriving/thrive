#!/usr/bin/env bash

# Sourced by the builds of the static sites, after `tasks/_common.sh`.

# Tells Sentry that a static site was built, with one info-level event in the
# site's own project, as the services do when they start (ADR 0026). A static
# site runs nothing that could send it, so its build does. It says that the build
# went through, not that the site can be reached: that is what the uptime checks
# in `infra/terraform.tf` are for.
#
# Only a production build on Render sends it. It never fails the build: a site
# that is fine must not stay undeployed because Sentry is not.
#
# The argument is the name of the service. SENTRY_DSN says where to send it.
send_build_canary() {
    local service=$1
    if [[ "${RENDER:-}" != "true" || "${IS_PULL_REQUEST:-}" == "true" ]]; then
        return 0
    fi
    if [[ ! "${SENTRY_DSN:-}" =~ ^(https?)://([^@:/]+)@([^/]+)/([0-9]+)$ ]]; then
        log info "No canary sent: SENTRY_DSN is missing or is not a DSN"
        return 0
    fi
    local url="${BASH_REMATCH[1]}://${BASH_REMATCH[3]}/api/${BASH_REMATCH[4]}/envelope/"
    local key=${BASH_REMATCH[2]}

    local event_id
    event_id=$(od -An -N16 -tx1 /dev/urandom | tr -d ' \n')
    local event
    event=$(printf '{"event_id":"%s","timestamp":%s,"platform":"other","level":"info","message":"canary: %s %s built","release":"%s","environment":"production","server_name":"%s","fingerprint":["canary","%s"],"tags":{"canary":"true","service":"%s"}}' \
        "$event_id" "$(date +%s)" "$service" "$VERSION" "$VERSION" "$service" "$service" "$service")

    if printf '{"event_id":"%s"}\n{"type":"event"}\n%s\n' "$event_id" "$event" |
        curl --silent --show-error --fail --max-time 15 --output /dev/null \
            --header "Content-Type: application/x-sentry-envelope" \
            --header "X-Sentry-Auth: Sentry sentry_version=7, sentry_client=thrive-build/1.0, sentry_key=${key}" \
            --data-binary @- "$url"; then
        log info "Sent the canary of $service $VERSION to Sentry"
    else
        log info "Could not send the canary of $service to Sentry"
    fi
}
