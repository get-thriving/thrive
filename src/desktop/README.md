# Thrive Desktop App

This is the Thrive Desktop app.

## Packaging

`mise run build:desktop` makes the app for the Mac App Store and the one for our site.
Two things happen around Electron Forge, both in `forge/`:

- What the main process imports is copied into the app (`runtime-modules.js`). It is
  hoisted to the workspace's `node_modules`, which Forge does not package.
- The certificates are found by our team at Apple (`signing.js`). What they are and how
  they are made is in [do-a-release.md](../../docs/do-a-release.md#signing-the-mac-apps).

## Error reporting

The app reports errors from the main process and native crashes to its own Sentry project, while it
points at the official server (ADR 0026). A production build reads the project's
DSN from `SENTRY_DSN_DESKTOP` in `secrets/Config.secrets` and fails without it; development
builds report nothing. With `SENTRY_AUTH_TOKEN` in the same file, the build sends the
shell's source maps to Sentry and removes them from the app (`tasks/release/versioned/upload-app-sourcemaps.sh`); without it
the app builds with none.
