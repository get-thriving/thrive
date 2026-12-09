# Thrive Mobile App

This is the Thrive mobile app.

## Error reporting

The app reports errors from the shell's pages and native crashes to its own Sentry project, while it
points at the official server (ADR 0025). A production build reads the project's
DSN from `SENTRY_DSN_MOBILE` in `secrets/Config.secrets` and fails without it; development
builds report nothing.
