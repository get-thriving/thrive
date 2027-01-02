# Doing a Release

This guide describes how maintainers ship Thrive. Versions use
[semantic versioning](https://semver.org/) (`X.Y.Z`). Git tags and GitHub
releases use a `v` prefix (for example `v1.3.4`).

There are two kinds of release:

- **A server-side release** ships the hosted service: the WebAPI, its cron jobs,
  the API, MCP, webhooks, WebUI, published pages, docs and the landing page.
  Every merge into `develop` is one of these, as Render deploys `develop` as soon
  as it moves. A named version (a tag, notes, Docker images for self-hosters) is
  the same thing with a few more steps.
- **A release with the apps** is a named version that also builds the desktop
  and mobile apps and sends them to GitHub and the stores. The apps are thin
  shells around the WebUI, which they load from the server, so most changes
  reach their users without a new app. Ship new apps when the shell itself
  changed, or the stores need a newer build.

Both end with the same check: did every service come up, and does it report to
Sentry ([Checking a deploy](#checking-a-deploy)).

## Before you start

You need [mise](https://mise.jdx.dev/) and the usual project setup (`mise run
install`, `mise run prepare`). The release tasks read credentials from
`secrets/Config.secrets`:

| Secret | Needed for |
| --- | --- |
| GitHub CLI login (`gh auth login`) | `release:versioned:upload-gh` |
| Docker Hub login, `DOCKER_REGISTRY_NAME` | `release:versioned:upload-docker` |
| `SENTRY_AUTH_TOKEN` | `infra:check-sentry`, and source maps in the app builds |
| `SENTRY_DSN_DESKTOP`, `SENTRY_DSN_MOBILE` | Production desktop and mobile builds, which fail without them |
| `APPLE_ID`, `APPLE_NOTARIZATION_PASSWORD` | `build:desktop`, `release:versioned:upload-appstore-*` |
| `secrets/Thrive_MacOS.provisionprofile` and three certificates ([below](#signing-the-mac-apps)) | `build:desktop` |
| `ANDROID_UPLOAD_KEYSTORE_*`, `secrets/play-store-bundle-uploader-key.json` | `build:mobile-android`, `release:versioned:upload-playstore` |

The key that uploads to Google Play comes from Terraform. Its service account also has to
be invited in the Play Console, under **Users and permissions**, with the right to
release Thrive to testing tracks:

```bash
mise run infra:output play_store_bundle_uploader_key > secrets/play-store-bundle-uploader-key.json
```

The Sentry DSNs come from Terraform (ADR 0026), by Render service name or app
project slug. After `mise run infra:plan` has initialised `infra/`:

```bash
cd infra && terraform output -json sentry_dsns | jq -r '.desktop, .mobile'
```

`SENTRY_AUTH_TOKEN` is not in Terraform: create it in Sentry as an internal
integration of the `get-thriving` organization. One token does two jobs here:
the app builds upload source maps with it (`project:releases`, `org:read`) and
`infra:check-sentry` reads issues with it (`project:read`, `event:read`). A token
without the read scopes makes the check stop with "Sentry answered 403".

The web apps' source maps are sent by CI, not by Render, so they need a token
of their own as the `SENTRY_AUTH_TOKEN` secret of the GitHub repository. Give
it the upload scopes alone (`project:releases`, `org:read`). Render's services
need no token: they build their images with none.

## Server-side release

### Every merge into `develop`

This is the everyday path, and has no release steps of its own:

1. Finish the work as usual (`work:feature:finish`, `work:bugfix:finish`), so
   that it merges into `develop`. Each pull request already got its own preview
   environment on Render while it was open.
2. If the change touched `infra/terraform.tf`, apply it first, as a service may
   need what it creates (a Sentry project, a DNS record):

   ```bash
   mise run infra:plan
   ```

   ```bash
   mise run infra:apply
   ```

   A new Sentry project also needs its DSN set by hand on its Render service
   (`SENTRY_DSN`, which is `sync: false` in `render.yaml`).

3. Render deploys every service whose build filter the change matched. Wait for
   the deploys to go green in the Render dashboard.
4. [Check the deploy](#checking-a-deploy).

`VERSION` in `src/Config.global` does not change on this path, so every deploy
between two named releases reports to Sentry under the same release.

### A named version, server side only

Use this to give the hosted service a new version number, release notes and
Docker images for self-hosted users, without new apps.

```mermaid
flowchart LR
  prepare["release:versioned:prepare"]
  edit["Notes and stats"]
  finish["release:versioned:finish"]
  check["infra:check-sentry"]
  publish["upload-gh, upload-docker"]
  prepare --> edit --> finish --> check
  finish --> publish
```

1. **Prepare**, from an up-to-date `develop`:

   ```bash
   mise run release:versioned:prepare X.Y.Z
   ```

   This creates the branch `release/vX.Y.Z`, sets `VERSION=X.Y.Z` in
   `src/Config.global` and adds `src/docs/material/releases/version-X.Y.Z.md`
   from the template. Stay on that branch.

2. **Edit the release files** on the branch:
   - Write the notes in `src/docs/material/releases/version-X.Y.Z.md`.
   - Add the page under **Releases** in `src/docs/mkdocs.yml`, newest first.
   - Commit any other change the release needs.

3. **Make the stats** that the GitHub release carries (`release:versioned:upload-gh`
   refuses to run without them). They go under `.build-cache/cloc/X.Y.Z/`:

   ```bash
   mise run build:stats-for-nerds
   ```

   ```bash
   mise run build:stats-over-time
   ```

4. **Finish**, on the release branch:

   ```bash
   mise run release:versioned:finish
   ```

   It commits what is pending, squash-merges into `master`, tags `vX.Y.Z`,
   pushes `master` and the tag, merges `master` back into `develop`, pushes
   `develop` and deletes the release branch. The push to `develop` is what
   deploys: Render rebuilds the services with the new `VERSION`. To give up
   instead, run `mise run release:versioned:abandon` from the release branch.

5. **Check the deploy** ([Checking a deploy](#checking-a-deploy)). You are back
   on `develop`, whose `VERSION` is now `X.Y.Z`, which is the release the check
   looks for.

6. **Publish the GitHub release** with the notes, the release manifest, the
   stats and the self-hosted compose and nginx files:

   ```bash
   mise run release:versioned:upload-gh X.Y.Z
   ```

   It starts as a draft, is published once every upload worked, and is deleted
   again if one fails. With no platform flags, the manifest marks every app
   as not available for this version.

7. **Publish the Docker images** for self-hosted users. Build both
   architectures first; add `--no-cache` or `--pull` for a full rebuild:

   ```bash
   mise run build:docker --arch all
   ```

   ```bash
   mise run release:versioned:upload-docker X.Y.Z
   ```

   `upload-docker` refuses to run if `X.Y.Z` is not `VERSION` in
   `src/Config.global`, or if an image of either architecture is missing. It
   pushes `webapi-srv`, `api`, `mcp`, `webui`, `published`, `docs`, `cli` and
   every WebAPI cron image, each as `X.Y.Z` and `latest`. Images built here
   have no Sentry source maps, which is right: self-hosted instances do not
   report to our Sentry.

## Release with the apps

This is a named version, as above, with the apps built and shipped between
finishing and publishing. Not every release ships every platform: build and
upload only the ones you mean to ship.

```mermaid
flowchart LR
  prepare["release:versioned:prepare"]
  edit["Notes and stats"]
  finish["release:versioned:finish"]
  check["infra:check-sentry"]
  build["build:desktop, build:mobile-*"]
  publish["upload-gh with flags, upload-docker"]
  stores["upload-appstore-*, upload-playstore"]
  manifest["release:versioned:adjust-distribution"]
  prepare --> edit --> finish --> check
  finish --> build --> publish --> stores --> manifest
```

1. **Prepare, edit, make the stats and finish**, as in steps 1 to 4 of
   [A named version](#a-named-version-server-side-only).

2. **Check the server deploy** ([Checking a deploy](#checking-a-deploy)). The
   apps load the WebUI from the server, so the server should be healthy before
   new apps point people at it.

3. **Build the apps.** Every build reads `VERSION` from `src/Config.global`:

   | App | Command | Output |
   | --- | --- | --- |
   | macOS (.dmg and Mac App Store .pkg) | `mise run build:desktop` | `.build-cache/desktop/` |
   | iOS (.ipa) | `mise run build:mobile-ios` | `.build-cache/mobile/ios/vX.Y.Z/` |
   | Android (.aab) | `mise run build:mobile-android` | `.build-cache/mobile/android/vX.Y.Z/` |

   A production build stops if its Sentry DSN (`SENTRY_DSN_DESKTOP`,
   `SENTRY_DSN_MOBILE`) is not set. The iOS build installs its
   pods, so it needs a Mac with the CocoaPods of our `Gemfile` (`bundle install`).

4. **Check that the source maps went to Sentry.** Each app build sends the
   source maps of its shell pages to its Sentry project (`desktop` or `mobile`)
   and deletes them, so they are not packaged with the app. The WebUI's own maps
   are not part of this: they go up with the WebUI's deploy. Look for this
   line in each build's output:

   ```text
   [info] Uploading source maps of desktop for release X.Y.Z
   ```

   `No SENTRY_AUTH_TOKEN` instead means the app shipped without maps, and its
   stack traces will be minified. Rebuilding uploads again, which is harmless.
   Native symbols (iOS dSYMs, Android ProGuard mappings) are not uploaded, on
   purpose (ADR 0026).

5. **Publish the GitHub release**, with a flag for each app you built:

   ```bash
   mise run release:versioned:upload-gh X.Y.Z --desktop-macos --mobile-ios --mobile-android
   ```

   The manifest marks the macOS download as ready and each store as in review.
   The in-app "new release" banner reads it.

6. **Publish the Docker images**, as in step 7 of
   [A named version](#a-named-version-server-side-only).

7. **Send the apps to the stores:**

   | Store | Command |
   | --- | --- |
   | App Store (iOS) | `mise run release:versioned:upload-appstore-ios X.Y.Z` |
   | Mac App Store | `mise run release:versioned:upload-appstore-macos X.Y.Z` |
   | Google Play | `mise run release:versioned:upload-playstore X.Y.Z` |

   The Google Play one only adds the app to the library of the Play Console. Make a
   release of it there, with **Add from library**: first under **Internal testing**,
   to try it on a phone, and then promote that one to **Production**.

   When the apps look different, make new pictures for the App Store and Google
   Play with `mise run build:store-screenshots`, and upload them by hand. See
   [which go where](../src/docs/screenshots/README.md#the-stores).

8. **Update the manifest once a store has reviewed the app**, so the banner
   offers what can really be installed. For example, after the App Store
   approves the iOS app:

   ```bash
   mise run release:versioned:adjust-distribution X.Y.Z --app-store ready
   ```

   Each flag (`--mac-web`, `--mac-store`, `--app-store`,
   `--google-play-store`) takes `ready`, `in-review` or `not-available`.

### Signing the Mac apps

There are two: the one in the Mac App Store, and the one people download from our
site. `mise run build:desktop` looks for what signs them before it builds, and lists
all that is missing. Each is made once, for the team in `src/desktop/forge/signing.js`:

- **Apple Distribution** (or Mac App Distribution), **Mac Installer Distribution** and
  **Developer ID Application** certificates, in the keychain of the Mac that builds.
  Xcode makes them: Settings, Accounts, the team, Manage Certificates. Only the
  Account Holder of the team can make the last one.
- **A Mac App Store profile** for the app's id, made at developer.apple.com (Profiles,
  Mac App Store Connect) with the first of those certificates. It goes in
  `secrets/Thrive_MacOS.provisionprofile`, and has to be made again when it or the
  certificate expires, after a year.

Open the built app before it is sent anywhere. The `.dmg` is the one that opens on any
Mac; the one for the store only opens once the store has signed it.

## Checking a deploy

After every production deploy, check that each service came up, can be reached
and reports to Sentry. A service whose DSN is wrong, or is another project's,
sends nothing, which looks just like a service with no errors. This check finds
it while the deploy can still be rolled back, not weeks later.

1. **Render**: every service that was deployed is green. A Python service
   refuses to start with `TELEMETRY=sentry` and no DSN, so a missing DSN shows
   up here as a failed deploy.

2. **The canaries**: each server that keeps running (`webapi-srv`, `api`,
   `mcp`, `webhooks`, `webui`, `published`) sends one canary event to its own
   Sentry project when it starts, naming its release. Ask Sentry for them:

   ```bash
   mise run infra:check-sentry
   ```

   It looks for the canary of `VERSION` from `src/Config.global` in each
   project, asking again every 15 seconds for up to ten minutes while the deploy
   rolls out (`--wait <seconds>` to change that), and prints a line per project:

   ```text
   ok      webapi-srv 1.3.4
   MISSING mcp 1.3.4
   ```

   It exits with 0 if every canary arrived, 1 if one is missing and 2 if it
   could not ask Sentry (the token, its scopes, the network). For a missing
   one, look at that service on Render: its `SENTRY_DSN` and `TELEMETRY`
   variables, and its logs from the start.

   The check is sharpest right after a version bump. Between two named
   releases every deploy has the same `VERSION`, and the check accepts a
   canary from any time in the last day, so it can pass on an earlier deploy's.
   After an everyday deploy, look at the time of the newest canary in the
   project if you need to be sure.

3. **Uptime**: Sentry asks each public program's health path, and the landing
   page's home page, from outside every minute. Three misses in a row open an
   issue in that program's project and email its owners, so there is nothing to
   run: an alert means the service, its DNS, its certificate or Render's router
   needs a look.

4. **The web apps' source maps**: the `Send the source maps to Sentry` step of
   the push's `Web source maps` job has an
   `Uploading source maps of ... for release ...` line for `webui` and for
   `published`. A `No SENTRY_AUTH_TOKEN` line instead means
   the repository has no such secret, and their errors arrive with minified
   stack traces. If an error from a build whose job passed still shows minified
   frames, Render's build and CI's made different bytes (ADR 0026): compare
   the file names in the frames with those in the job's build. To send the maps
   of a commit by hand, check it out and run `mise run build:web-source-maps`
   and then `mise run release:continuous:upload-sourcemaps`, with the token in
   `secrets/Config.secrets`.

The cron jobs prove themselves with check-ins to Sentry's cron monitors on each
run, and are not part of this check.

## Quick reference

| Step | Command |
| --- | --- |
| Apply infrastructure changes | `mise run infra:plan`, then `mise run infra:apply` |
| Start a release | `mise run release:versioned:prepare X.Y.Z` |
| List tags | `mise run release:versioned:list` |
| Release stats | `mise run build:stats-for-nerds`, `mise run build:stats-over-time` |
| Finish the git side, and deploy | `mise run release:versioned:finish` |
| Abandon a release | `mise run release:versioned:abandon` |
| Check the deploy | `mise run infra:check-sentry` |
| Build the apps | `mise run build:desktop`, `build:mobile-ios`, `build:mobile-android` |
| GitHub release | `mise run release:versioned:upload-gh X.Y.Z [--desktop-macos] [--mobile-ios] [--mobile-android]` |
| Docker Hub | `mise run build:docker --arch all`, then `mise run release:versioned:upload-docker X.Y.Z` |
| App Store (iOS) | `mise run release:versioned:upload-appstore-ios X.Y.Z` |
| Mac App Store | `mise run release:versioned:upload-appstore-macos X.Y.Z` |
| Google Play | `mise run release:versioned:upload-playstore X.Y.Z` |
| Store review status | `mise run release:versioned:adjust-distribution X.Y.Z --app-store ready ...` |

## Related

- User-facing release notes are published under **Releases** on
  [docs.get-thriving.com](https://docs.get-thriving.com).
- The in-app "new release" banner reads `release-manifest.json` from GitHub
  releases (see `tasks/release/versioned/` for how it is generated).
- Background on release versioning and CD vs named releases:
  [Releases](README.md#releases) in the developer README.
- What reaches Sentry, and why: ADR 0026,
  [Error tracking and structured logging](adrs/0026.error-tracking-and-structured-logging.md).
