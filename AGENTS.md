# AGENTS.md

## Cursor Cloud specific instructions

### Overview

Thrive (codenamed Jupiter) is a life planning tool with a monorepo containing:

| Service | Tech |
| --- | --- |
| **WebAPI** (backend) | Python/FastAPI, SQLite |
| **WebUI** (frontend) | TypeScript/React Router/React |
| **Published** (public pages) | TypeScript/React Router/React |
| **Landing** (get-thriving.com) | TypeScript/React Router/React, prerendered static site |
| **API** | Python/FastAPI |
| **MCP** | Python/FastAPI |
| **Webhooks** | Python/FastAPI, what other systems push to us (Stripe), handed on to the WebAPI |
| **Docs** | Python/MkDocs |

### Tool versions

The project uses **mise** as its tool/task runner. Required tools: Python 3.13.0, Node 22.23.3, pnpm, uv. Activate mise in your shell with `eval "$(~/.local/bin/mise activate bash)"`.

### Installing dependencies

```bash
mise run install
mise run prepare
```

### Running services

Start all 8 services (WebAPI, API, MCP, Webhooks, WebUI, Published, Docs, Landing) via mise (the landing page also runs alone, with no instance: `mise run run:landing`; neither it nor the webhooks service runs in `--run-mode docker`, which is the self-hosted compose file, and the webhooks service does not run in a `--hosting self-hosted` instance either):

```bash
mise run run:srv --instance <instance-name>
```

An instance sells nothing unless it is given a Stripe sandbox (`--stripe dev` or
`--stripe ci`, with its keys in `secrets/stripe/<sandbox>.env`; see ADR 0024). It
also runs `stripe listen` (the Stripe CLI) into the instance's webhooks service.

Nor does it send notifications, unless it is given `--notifications push`, with a
`WEB_PUSH_PRIVATE_KEY` in the `Config.project.secret` of the WebAPI and of the
notifications cron; see `src/webapi/notifications-do-all/README.md` and ADR 0032.

An instance is local (`--hosting local`, the default) and has every way of signing
up open, as the itests need. `--hosting self-hosted` makes it a self-hosted one
(first user, then invites only, admin pages) and `--hosting hosted-global` a
hosted one (open sign-up, no admin pages). See ADR 0023.

Then open the browser to the running instance:

```bash
mise run run:web --instance <instance-name>
```

Check service status: `npx pm2 status`. Check logs: `tail .build-cache/run/<instance-name>/<service>.log`.

## Architecture decision records (ADRs)

Accepted architecture and product decisions live in [`docs/adrs/`](docs/adrs/). Each file is a numbered ADR (e.g. `0008.webapi-backend-blend-via-config-global.md`) with **Context**, **Decision**, and **Consequences**.

**When working on a task, read any ADR that matches the area you are changing** — especially for configuration, deployment blends, search/CRM indexing, auth, client generation, and cross-cutting conventions. Do not contradict an accepted ADR without updating it or adding a new ADR that supersedes it.

Current topics include (non-exhaustive; browse the directory):

| ADR | Topic |
| --- | --- |
| 0002 | Dev environment and mise tasks |
| 0004 | API and MCP |
| 0005 | Recording events |
| 0006 | Client-side instant search |
| 0007 | Search entity indexing and backfill |
| 0008 | WebAPI backend blend via `Config.global` |
| 0009 | Search index method version |
| 0010 | Entity publish mechanism (public sharing) |
| 0011 | Access control and authenticated sharing |
| 0012 | Undo/redo sessions and groups (proposed) |
| 0014 | Section filters live in the URL |
| 0015 | Shared shell for the desktop and mobile apps |
| 0017 | Multiple auth methods per user |
| 0018 | Image store |
| 0019 | UI style (Strata) |
| 0020 | Strata unit layout (partly superseded by 0021) |
| 0021 | Strata layout: columns, sizes, headers |
| 0022 | The landing page is a static site |
| 0023 | Instance admins (roles on users, admin use cases) |
| 0024 | Commerce and licensing (trial, read-only, signed licenses, Stripe) |
| 0025 | The code is under the Elastic License 2.0; nothing shipped may be GPL or AGPL |
| 0026 | Error tracking and structured logging (what must reach Sentry) |
| 0027 | Unit tests (one test file per source file, a `World` on real SQLite or Postgres, TS harness) |
| 0028 | The OAuth redirect state is signed, and the hosted ready route checks it |
| 0029 | Inline edit and explicit sync (proposed) |
| 0030 | Streaks are part of gamification |
| 0031 | The devices of a user |
| 0032 | Notifications: habits of the day and streak nudges, by push, hosted only (web and mobile built, desktop not yet) |

## Code layout

Keep one definition per file:

- **One use case per file.** The use case, its args and its result live together
  in a file named for the use case (for example `token_exchange.py`). A result
  that several use cases share gets its own file.
- **One value, one enum and one entity per file.** Each file is named after the
  thing it defines (`client_id.py`, `pkce_code_challenge_method.py`, `root.py`
  for an entity). The codecs for a value live in the same file as the value.

## Framework and core

The Python code is in two layers, and dependencies only go one way:

- **Framework** (`src/alib/py/framework`, `jupiter.framework`) is generic code
  that could serve any kind of project: use cases, entities, storage, app forms,
  services, telemetry.
- **Core** (`src/core`, `jupiter.core`) is Thrive itself: its entities, use
  cases and concepts, and its integrations with third parties (Stripe, Algolia,
  Resend and so on).

Core may depend on the framework. The framework must not depend on core, and
that covers ideas as well as imports. A framework module does not import from
`jupiter.core`, and it does not name core concepts either, not even as plain
strings or fields: universe, environment, instance, hosting, workspace, Thrive's
services or its third parties. When the framework needs
something only core knows, it takes it through an opaque extension that core
fills in, the way `jupiter/core/config.py` extends the framework's use case
classes, global properties and contexts.

`package_dependencies.test.py` among the convention checks holds the layers of
every Python and TypeScript package: what each may import, and that each Python
package declares it. A new package is placed there. `framework_names.test.py`
keeps Thrive's names out of the framework.

## Generating code

Whenever some model from the core package is changed, code on the
client-side needs to be updated too. This is achieved by running:

```bash
mise run generate-client-code
```

This is the **only** way to properly update the code in `gen`.
This script exits non-zero on failure — wait for the line Client code generation complete on stderr before considering it done

## Adding migrations

If you want to make changes to the database, generate a migration
scaffold with

```bash
mise run add-migration "The name of the migration"
```

This generates a new file in src/core/migrations/sqlite/versions,
linked in the sequence of SQLite migrations, and you can then edit it
there, based on the patterns established.

The Postgres migrations in src/core/migrations/postgres/versions are a
sequence of their own, and the task does not make one for them: write it by
hand, with the same name, a new revision id and the latest Postgres migration
as its `down_revision`. `mise run test --storage postgres` builds its database
from them, so it checks that they apply. Every `mise run test` also checks that the
database they make has each column the repositories write, and that a column a
repository keeps a composite value in is JSONB (`jupiter/core/testing/world.test.py`).

## Updating the docs pictures

The pictures in the docs are generated from a demo workspace, not taken by
hand. When the UI changes, regenerate them with:

```bash
mise run build:docs-screenshots
```

It starts a fresh `docs-screenshots` instance, seeds it, takes the pictures and
installs them under `src/docs/material/assets`. The demo data and the list of
screens (desktop, mobile) live in `src/docs/screenshots/screenshots.toml`; see
`src/docs/screenshots/README.md` before adding a picture to the docs.

The pictures of the mobile and Mac apps for the App Store and Google Play come from the same
demo workspace, with `mise run build:store-screenshots`. They go to
`assets/showcase-{iphone,ipad,android,desktop}-*.png`, and their screens are in
`src/docs/screenshots/store.toml`.

### Lint, fix & check commands

- Auto-fix: `mise run lint:fix`
- Lint check: `mise run lint:lint`
- Full check (linters and type checkers only, no tests): `mise run check`. It also
  runs the convention checks in `tasks/_resources/check/conventions`: pytest files that
  check the repository as a whole (every admin use case is gated, every mutation is
  gated by the license or open on purpose, Terraform sells what the code says and
  sets up the search index it uses, the Dockerfiles, CI and Sentry agree, every route
  has a label, every kind of entity that tags, notes and the like may hang off
  declares that it owns them, every form label is tied to the box it names, each
  package imports only the packages below it, no program imports a `testing`
  package, the framework names nothing of Thrive's). A check like that goes
  there, not next to a source file.

### Unit tests and coverage

- `mise run test` runs the unit tests of every package (Python with pytest, TypeScript
  and JavaScript with vitest) and ends with a report of the tests that ran and the
  coverage by file, by package and of the whole code base. `--lang python|ts` runs one
  side only; `--no-files` leaves the coverage of each file out.
- The framework's storage tests run on SQLite and on Postgres every time. Core's run on
  SQLite, or on Postgres with `mise run test --storage postgres` (CI runs both). The
  tests start a throwaway Postgres server of their own from the programs `mise install`
  puts on the path (or `TEST_POSTGRES_BIN_DIR`), or use `TEST_POSTGRES_URL`. See ADR 0027.
- Python unit tests are named `*.test.py` and TypeScript ones `*.test.ts(x)`, next to the
  code: one test file per source file, testing only that file (no `tests/` folders).
  Their configs (pytest, coverage, vitest) are in `tasks/_resources/test`.
- The Python code is at full coverage of lines and branches, and `mise run test` fails
  when a Python file falls short (ADR 0027). The TypeScript code is held to a floor
  on the share of its lines that ran (`TS_LINES_FLOOR` in
  `tasks/_resources/test/report.py`), which is raised as the code gets there and
  never lowered to let a change in. Delete code no test can reach, or make it
  an `assert` that says why; only the end of an exhaustive `match` or `if` chain on an
  enum is left out of coverage, by ending on `assert_never(...)`.
- Read ADR 0027 before writing a unit test. Python use cases, services and repositories
  run against a real database (SQLite, or Postgres) through the `world` fixture
  (`jupiter.core.testing.world`). Each app, and each other area of core (users, admin,
  licensing, commerce, auth), keeps the builders and fakes for its test data in its own
  `testing` package (e.g. `jupiter.core.apps.chores.testing.builders`), which
  production never imports. React components render with `renderWithProviders`
  from `#/core/testing/render`, and a route module's page with `renderRoute`, in
  the same test file as its loader and action. Python tests are plain functions, and they are
  type-checked by the packages' mypy lint tasks.
- The report at the end of `mise run test` says how many source files still lack a test
  file; the list is in `.build-cache/test/one-to-one.txt`. A file that only wires a
  service together (its `jupiter.py` entry point, its `webapi_client.py`) says so with a
  `# Wiring (ADR 0027): ...` line near its top, and is left out of the count and the
  coverage.
- CI (`.github/workflows/develop.yml`) runs the Python tests on SQLite and on
  Postgres, and the TypeScript tests, each in four shards (`mise run test --lang
  <lang> --shard i/4`) whose results one more job merges and reports on (`mise run
  test --lang <lang> --merge`). See ADR 0027.
- The integration tests are separate: `mise run test:int`.

### Gotchas

- The `secrets/` directory is gitignored and must exist with a `Config.secrets` file (can be empty) before running services. It is sourced by `tasks/_common.sh`.
- `mise run install` also generates a key in `secrets/license-dev-private.pem` for signing development licenses (ADR 0024). `tasks/_common.sh` hands it to the instances it starts as `LICENSE_SIGNING_PRIVATE_KEY`. It is not committed and never trusted in production.
- The generated TS WebAPI client (`gen/ts/webapi-client`) must be compiled (handled by `mise run prepare`) before the WebUI can build/run.
