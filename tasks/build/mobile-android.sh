#!/usr/bin/env bash

#MISE description="Build Android mobile app"
#USAGE flag "--log <log>" default="info" help="Log output" {
#USAGE   choices "info" "debug" "trace"
#USAGE }

set -e -o pipefail

source tasks/_common.sh

# If the secrets/Config.secrets file does not exist, bail
if [ ! -f secrets/Config.secrets ]; then
    echo "secrets/Config.secrets file does not exist"
    exit 1
fi

source src/Config.global
# shellcheck disable=SC1091
source secrets/Config.secrets

aab_output_path="app/build/outputs/bundle/release"

export VERSION
export BUNDLE_ID
export PUBLIC_NAME

# What Android gets push notifications with (ADR 0032). The app is built without them
# if it is not there, which is never what a release wants.
if [ ! -f secrets/google-services.json ]; then
    echo "secrets/google-services.json file does not exist (src/mobile/README.md says how to get it)"
    exit 1
fi
cp secrets/google-services.json src/mobile/android/app/google-services.json

mkdir -p .build-cache/mobile

cd src/mobile

log info "Generating Android mobile app"

npx @capacitor/assets generate --iconBackgroundColor '#eeeeee' --iconBackgroundColorDark '#222222' --splashBackgroundColor '#eeeeee' --splashBackgroundColorDark '#111111'  --ios --android
# It writes these with no newline at the end, which the linter does not take.
npx prettier --write --log-level warn ios/App/App/Assets.xcassets
npx trapeze run config.yaml --diff
ENV=production BUILD_TARGET=android npx vite build --mode production --config vite.config.ts
# The shell's source maps go to Sentry and are deleted, so they are not packaged
# with the app (ADR 0026). With no SENTRY_AUTH_TOKEN there are none to send.
(cd ../.. && ./tasks/release/versioned/upload-app-sourcemaps.sh mobile src/mobile/dist)
# Not just a copy, which leaves out the list of the plugins the app loads.
ENV=production BUILD_TARGET=android npx cap sync android

cd android

log info "Building Android mobile app"

./gradlew clean
./gradlew assembleRelease
./gradlew bundleRelease

log info "Signing Android mobile app"

jarsigner -verbose -sigalg SHA256withRSA -digestalg SHA-256 \
  -keystore "../../../$ANDROID_UPLOAD_KEYSTORE_PATH" \
  -storepass "$ANDROID_UPLOAD_KEYSTORE_PASSWORD" \
  -keypass "$ANDROID_UPLOAD_KEYSTORE_PASSWORD" \
  "$aab_output_path/app-release.aab" \
  "$ANDROID_UPLOAD_KEYSTORE_ALIAS"

mkdir -p "../../../.build-cache/mobile/android/v$VERSION"
cp "$aab_output_path/app-release.aab" "../../../.build-cache/mobile/android/v$VERSION/app-${VERSION}.aab"

log info "Android mobile app signed in .build-cache/mobile/android/v$VERSION/app-${VERSION}.aab"