#!/bin/sh
set -e

# Both are loaded before react-router-serve:
# - Sentry first, as its instrumentation patches what loads after it (ADR 0026).
#   It starts only when TELEMETRY=sentry.
# - trust-proxy, so Express trusts nginx's forwarded proto and host.
export NODE_OPTIONS="--import ${PWD}/../core/jupiter/core/infra/telemetry/sentry/instrument.server.ts --require ${PWD}/trust-proxy.cjs${NODE_OPTIONS:+ ${NODE_OPTIONS}}"
exec npx react-router-serve ./build/server/index.js
