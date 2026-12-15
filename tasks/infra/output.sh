#!/usr/bin/env bash

#MISE description="Print an output of the infrastructure (all of them if none is named)"
#USAGE arg "[name]" help="The output to print, such as stripe_dev_portal_login_url. Printed bare, so it can be pasted or captured"
#USAGE flag "--log <log>" default="info" help="Log output" {
#USAGE   choices "info" "debug" "trace"
#USAGE }

set -e -o pipefail

source tasks/_common.sh

: "${usage_name:=}"

# Everything but the value goes to stderr, so that stdout is only the value.
log info "Reading the infrastructure output ${usage_name:-(all)}"

(cd infra && terraform init -upgrade -input=false >&2)

if [[ -z "$usage_name" ]]; then
    (cd infra && terraform output)
else
    (cd infra && terraform output -json "$usage_name" | jq -r '.')
    # `-raw` ends without a newline, which a terminal shows glued to the prompt.
    if [[ -t 1 ]]; then
        echo
    fi
fi
