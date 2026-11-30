#!/usr/bin/env bash

#MISE description="Make a license file for an instance, to try uploading it (for development)"
#USAGE flag "--instance [instance]" help="Jupiter instance (defaults to standard instance)"
#USAGE complete "instance" run="./tasks/run/instance/_list-fast.sh"
#USAGE flag "--seats <seats>" default="5" help="How many users the license covers"
#USAGE flag "--days <days>" default="365" help="How many days it lasts, from now"
#USAGE flag "--grace-days <grace_days>" default="30" help="Days of grace after it ends"
#USAGE flag "--licensee <licensee>" default="Dev" help="Who the license is for"
#USAGE flag "--out <out>" default="dev.thrive-license" help="The file to write"
#USAGE flag "--log <log>" default="info" help="Log output" {
#USAGE   choices "info" "debug" "trace"
#USAGE }

: "${usage_instance:=}"
: "${usage_seats:=5}"
: "${usage_days:=365}"
: "${usage_grace_days:=30}"
: "${usage_licensee:=Dev}"
: "${usage_out:=dev.thrive-license}"

set -e -o pipefail

source tasks/_common.sh

instance="${usage_instance}"

if [[ -z "${instance}" ]]; then
    instance=$STANDARD_INSTANCE
fi

# The CLI acts as a logged in admin, so this needs `mise run run:cli --instance <instance> login`
# first. What it prints is the content of the file, and only that.
out_path="$PWD/${usage_out}"
if [[ "${usage_out}" == /* ]]; then
    out_path="${usage_out}"
fi

run_jupiter_cli "$instance" "issue-manual-license --seats ${usage_seats} --duration-days ${usage_days} --grace-days ${usage_grace_days} --licensee-name '${usage_licensee}'" >"$out_path"

log info "Wrote the license to ${out_path}. Upload it on the License page of the instance's admin pages."
