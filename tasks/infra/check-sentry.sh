#!/usr/bin/env bash

#MISE description="Check that each deployed service's canary reached its Sentry project"
#USAGE flag "--log <log>" default="info" help="Log output" {
#USAGE   choices "info" "debug" "trace"
#USAGE }
#USAGE flag "--wait <seconds>" default="600" help="How long to wait for a deploy that is still rolling out"

# A long-running service sends one canary event when it starts, with its release.
# This asks Sentry whether each project has one for the release that was
# deployed: a service whose events do not arrive, because its DSN is wrong,
# missing or another project's, shows up here, when a deploy can still be rolled
# back, and not weeks later as an error that was never reported (ADR 0026).
#
# Exits with 1 if a canary is missing, and with 2 if Sentry could not be asked.

set -e -o pipefail

source tasks/_common.sh

: "${usage_wait:=600}"

SENTRY_ORG=get-thriving
SENTRY_URL=https://sentry.io
POLL_SECONDS=15

# The projects of the services that send a canary: the ones that keep running.
PROJECTS=(webapi-srv api mcp webhooks webui published)

# Gets a path of Sentry's API. What comes after it is curl's, such as a query.
sentry_get() {
    local path=$1
    shift

    # The token goes in through stdin, as arguments show in the process list.
    curl --silent --show-error --fail --get --max-time 30 --config - "$@" \
        "${SENTRY_URL}/api/0/${path}" <<<"header = \"Authorization: Bearer ${SENTRY_AUTH_TOKEN}\""
}

could_not_check() {
    log info "Could not check: $1"
    exit 2
}

if [ -z "${SENTRY_AUTH_TOKEN:-}" ] || [ "$SENTRY_AUTH_TOKEN" = "FAKEFAKE" ]; then
    could_not_check "there is no SENTRY_AUTH_TOKEN in secrets/Config.secrets"
fi

log info "Checking the Sentry canaries of version $VERSION"

# The issue search is by a project's id. One that does not exist is a mistake
# here or in Sentry, and not a missing canary, so it is found before any waiting.
ids=()
for project in "${PROJECTS[@]}"; do
    id=$(sentry_get "projects/${SENTRY_ORG}/${project}/" | jq --exit-status --raw-output .id) ||
        could_not_check "Sentry did not answer for the project ${project}"
    ids+=("$id")
done

# A deploy takes minutes to roll out, so the first look can find nothing.
deadline=$((SECONDS + usage_wait))
missing=("${!PROJECTS[@]}")
while true; do
    still_missing=()
    for i in "${missing[@]}"; do
        count=$(sentry_get "organizations/${SENTRY_ORG}/issues/" \
            --data-urlencode "project=${ids[$i]}" \
            --data-urlencode "query=canary:true release:${VERSION}" \
            --data-urlencode "statsPeriod=1d" | jq --exit-status "arrays | length") ||
            could_not_check "Sentry did not answer for the issues of ${PROJECTS[$i]}"
        if [ "$count" -gt 0 ]; then
            echo "ok      ${PROJECTS[$i]} ${VERSION}"
        else
            still_missing+=("$i")
        fi
    done
    missing=("${still_missing[@]}")

    if [ ${#missing[@]} -eq 0 ]; then
        exit 0
    fi
    if [ "$SECONDS" -ge "$deadline" ]; then
        break
    fi
    sleep "$POLL_SECONDS"
done

for i in "${missing[@]}"; do
    echo "MISSING ${PROJECTS[$i]} ${VERSION}"
done
exit 1
