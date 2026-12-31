# Thrive Mobile App

This is the Thrive mobile app.

## Error reporting

The app reports errors from the shell's pages and native crashes to its own Sentry project, while it
points at the official server (ADR 0026). A production build reads the project's
DSN from `SENTRY_DSN_MOBILE` in `secrets/Config.secrets` and fails without it; development
builds report nothing. With `SENTRY_AUTH_TOKEN` in the same file, the build sends the
shell's source maps to Sentry and removes them from the app (`tasks/release/versioned/upload-app-sourcemaps.sh`); without it
the app builds with none.

## Push notifications

The app gets its notifications through Apple on an iPhone or an iPad, and through
Firebase on Android (ADR 0032). It tells the WebUI that it can with the
`push-notifications` shell feature in `Config.project`.

- **iPhone and iPad**: the app id needs the Push Notifications capability at Apple,
  which `App.entitlements` asks for. Xcode signs the app for Apple's sandbox when it
  runs from there, and for production when it is exported to the App Store. A simulator
  gets pushes only on a Mac with Apple silicon.
- **Android**: the build needs `secrets/google-services.json`, which names our Firebase
  project. Terraform makes it, and this puts it there:
  `mise run infra:output firebase_android_config > secrets/google-services.json`.
  A release does not build without it. A development build does, and then does not offer
  notifications, as the app would crash when it asks for them.

The keys the WebAPI sends with are in `src/webapi/srv/Config.project`.

To try it on an Android emulator, take one with Google Play, which Firebase needs. Put
`FIREBASE_SERVICE_ACCOUNT` (`mise run infra:output firebase_service_account`, on one
line) next to the `WEB_PUSH_PRIVATE_KEY` that
`src/webapi/notifications-do-all/README.md` describes, and then:

```bash
mise run run:srv --instance <instance-name> --notifications push --run-all-crons
mise run run:mobile --instance <instance-name> --platform android
```

In the account, open the device, turn its notifications on, and send a test.

To try it on an iPhone simulator, make a key for the Apple Push Notifications service at
developer.apple.com, team scoped and for both sandbox and production. Put it next to the
others as `APPLE_PUSH_KEY_ID` and `APPLE_PUSH_PRIVATE_KEY` (what the `.p8` file says, in
single quotes), with our real `APPLE_TEAM_ID`. Then run the same with `--platform ios`.
