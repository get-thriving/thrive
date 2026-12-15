# Thrive Desktop App

This is the Thrive Desktop app.

## Error reporting

The app reports errors from the main process and native crashes to its own Sentry project, while it
points at the official server (ADR 0026). A production build reads the project's
DSN from `SENTRY_DSN_DESKTOP` in `secrets/Config.secrets` and fails without it; development
builds report nothing. With `SENTRY_AUTH_TOKEN` in the same file, the build sends the
shell's source maps to Sentry and removes them from the app (`tasks/release/versioned/upload-app-sourcemaps.sh`); without it
the app builds with none.
