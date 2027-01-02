#!/usr/bin/env bash

#MISE description="Upload Android app to Google Play Store"
#USAGE arg "<version>" required help="Release version (X.Y.Z format)"
#USAGE complete "version" run="./tasks/release/versioned/list.sh"
#USAGE flag "--log <log>" default="info" help="Log output" {
#USAGE   choices "info" "debug" "trace"
#USAGE }

set -e -o pipefail

source tasks/_common.sh

: "${usage_version:=}"

if ! [[ "${usage_version}" =~ ^[0-9]+\.[0-9]+\.[0-9]+$ ]]
then
    log info "Not a valid X.Y.Z version string"
    exit 1
fi

release_tag="v${usage_version}"

if ! git tag | grep -q "^${release_tag}$"
then
    log info "Release tag ${usage_version} seems to not exist"
    exit 1
fi

source src/Config.global
# shellcheck disable=SC1091
source secrets/Config.secrets

bundle_path=".build-cache/mobile/android/v${usage_version}/app-${usage_version}.aab"
key_path="secrets/play-store-bundle-uploader-key.json"

for path in "$bundle_path" "$key_path"
do
    if [ ! -f "$path" ]
    then
        log error "${path} does not exist"
        exit 1
    fi
done

access_token=$(GOOGLE_APPLICATION_CREDENTIALS="$key_path" gcloud auth application-default print-access-token --scopes=https://www.googleapis.com/auth/androidpublisher)

# Send one request to Google Play and print what it answers. What it refuses stops
# the script, with its reason.
google_play() {
    local response
    if ! response=$(curl --silent --show-error --fail-with-body -X POST -H "Authorization: Bearer $access_token" "$@")
    then
        log error "Google Play refused it: ${response}"
        return 1
    fi
    echo "$response"
}

edits_path="androidpublisher/v3/applications/${BUNDLE_ID}/edits"

# Start the edit

log info "Starting an edit on Google Play Store as $(jq -r .client_email "$key_path")"

edit=$(google_play -H "Content-Type: application/json" "https://androidpublisher.googleapis.com/${edits_path}")
edit_id=$(jq -er .id <<< "$edit")

# Upload the bundle

log info "Uploading Android app to Google Play Store"

bundle=$(google_play -T "$bundle_path" -H "Content-Type: application/octet-stream" "https://androidpublisher.googleapis.com/upload/${edits_path}/${edit_id}/bundles")
version_code=$(jq -er .versionCode <<< "$bundle")

# Close the edit

log info "Closing edit"

google_play "https://androidpublisher.googleapis.com/${edits_path}/${edit_id}:commit" > /dev/null

log info "Uploaded with version code ${version_code}. Now make a release of it in the Play Console, with \"Add from library\""
