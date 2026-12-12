#!/usr/bin/env bash

#MISE description="Make a license file for an instance, to try uploading it (for development)"
#USAGE flag "--seats <seats>" default="5" help="How many users the license covers"
#USAGE flag "--days <days>" default="365" help="How many days it lasts, from now"
#USAGE flag "--grace-days <grace_days>" default="30" help="Days of grace after it ends"
#USAGE flag "--licensee <licensee>" default="Dev" help="Who the license is for"
#USAGE flag "--out <out>" default="dev.thrive-license" help="The file to write"
#USAGE flag "--log <log>" default="info" help="Log output" {
#USAGE   choices "info" "debug" "trace"
#USAGE }

: "${usage_seats:=5}"
: "${usage_days:=365}"
: "${usage_grace_days:=30}"
: "${usage_licensee:=Dev}"
: "${usage_out:=dev.thrive-license}"

set -e -o pipefail

source tasks/_common.sh

# Like `generate-client-code`: start a small Jupiter of its own, on a fresh
# database, poke some data in, make the call, and stop it. The license is signed
# with the dev key from `secrets/` (`mise run install` makes it), which every dev
# instance trusts, so the file uploads on any of them. Nothing here touches your
# own instances.

out_path="$PWD/${usage_out}"
if [[ "${usage_out}" == /* ]]; then
    out_path="${usage_out}"
fi

if [[ ! -f secrets/license-dev-private.pem ]]; then
    log error "There is no dev signing key. Run 'mise run install' first."
    exit 1
fi

webapi_port=$(get_free_port)
webapi_postgres_port=$(get_free_port)
api_port=$(get_free_port)
webui_port=$(get_free_port)
published_port=$(get_free_port)
docs_port=$(get_free_port)
mcp_port=$(get_free_port)
webapi_url="http://localhost:${webapi_port}"

_cleanup() {
    local exit_code=$?
    log info "Stopping the license maker's Jupiter"
    npx pm2 delete "$RUN_ROOT/licgen/pm2.config.js" 2>/dev/null || true
    exit "$exit_code"
}
trap _cleanup EXIT

# A fresh database each time: the first user can only be made once.
rm -rf "${RUN_ROOT:?}/licgen"

log info "Starting Jupiter for making a license on webapi port $webapi_port"
run_jupiter_webapp \
    dev licgen \
    "$webapi_port" "$webapi_postgres_port" "$api_port" "$webui_port" "$published_port" "$docs_port" "$mcp_port" \
    wait:webapi:srv no-monit ci local latest pm2 "" sqlite local sql noop

# The password is made up for this throwaway instance, which is never reachable
# from outside.
email="license-maker@example.com"
password="$(openssl rand -hex 16)"

# On a fresh instance its first user is its admin, and a logged-in call needs a
# workspace too, which `init` makes along with the user.
log info "Making the admin of the throwaway instance"
http --ignore-stdin --check-status --timeout 30 POST "$webapi_url/init" \
    user_email_address="$email" \
    user_name="License maker" \
    user_timezone="UTC" \
    user_feature_flags:='[]' \
    auth_password="$password" \
    auth_password_repeat="$password" \
    user_birthday="12 Sep" \
    user_birth_year:=1990 \
    workspace_name="License maker" \
    workspace_root_aspect_name="Root Aspect" \
    workspace_first_schedule_stream_name="Life" \
    workspace_feature_flags:='[]' >/dev/null

access_token=$(http --ignore-stdin --check-status --timeout 30 --form POST "$webapi_url/simple-login" \
    username="$email" password="$password" | jq -r .access_token)

log info "Making the license"
http --ignore-stdin --check-status --timeout 30 POST "$webapi_url/issue-manual-license" \
    "Authorization:Bearer $access_token" \
    seats:="$usage_seats" \
    duration_days:="$usage_days" \
    grace_days:="$usage_grace_days" \
    licensee_name="$usage_licensee" \
    licensee_email:=null | jq -r .token >"$out_path"

log info "Wrote the license to ${out_path}. Upload it on the License page of an instance's admin pages."
