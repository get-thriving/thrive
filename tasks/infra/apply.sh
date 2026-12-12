#!/usr/bin/env bash

#MISE description="Apply the infrastructure"
#USAGE flag "--log <log>" default="info" help="Log output" {
#USAGE   choices "info" "debug" "trace"
#USAGE }

set -e -o pipefail

source tasks/_common.sh

log info "Applying infrastructure"

trap 'rm -f infra/infra.tfvars infra/secrets.tfvars' EXIT

sed 's/\([^=]*\)=\(.*\)/\1 = "\2"/' infra/Config.infra > infra/infra.tfvars
sed 's/\([^=]*\)=\(.*\)/\1 = "\2"/' secrets/Config.secrets > infra/secrets.tfvars
# From src/Config.global, which tasks/_common.sh sources.
export TF_VAR_HOSTED_GLOBAL_LANDING_URL="$HOSTED_GLOBAL_LANDING_URL"

(cd infra && terraform init -upgrade)
(cd infra && terraform apply -var-file=infra.tfvars -var-file=secrets.tfvars -compact-warnings)
