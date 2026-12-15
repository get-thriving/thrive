import { Env, Hosting, JupiterTelemetry } from "@jupiter/webapi-client";
import { describe, expect, it } from "vitest";

import type { GlobalPropertiesServer } from "#/core/config-server";
import { buildSentryClientConfig } from "#/core/infra/telemetry/sentry/sentry-shared";
import { SENTRY_CONFIG_ELEMENT_ID } from "#/core/infra/telemetry/sentry/sentry-config-script";
import { readSentryClientConfig } from "#/core/infra/telemetry/sentry/sentry-client";

function props(
  telemetry: JupiterTelemetry,
  sentryDsn: string,
): GlobalPropertiesServer {
  return {
    env: Env.PRODUCTION,
    hosting: Hosting.HOSTED_GLOBAL,
    universe: "thrive",
    instance: "Main",
    version: "1.2.3",
    telemetry,
    sentryDsn,
    sentryTracesSampleRate: 0.02,
  } as GlobalPropertiesServer;
}

describe("buildSentryClientConfig", () => {
  it("is what the browser reports with, when Sentry is chosen and has a DSN", () => {
    expect(
      buildSentryClientConfig(
        props(JupiterTelemetry.SENTRY, "https://k@o0.ingest.sentry.io/1"),
        "webui",
      ),
    ).toEqual({
      dsn: "https://k@o0.ingest.sentry.io/1",
      environment: "production",
      release: "1.2.3",
      universe: "thrive",
      instance: "Main",
      service: "webui",
      tracesSampleRate: 0.02,
    });
  });

  it("is nothing for local telemetry, even with a DSN", () => {
    expect(
      buildSentryClientConfig(
        props(JupiterTelemetry.LOCAL, "https://k@o0.ingest.sentry.io/1"),
        "webui",
      ),
    ).toBeUndefined();
  });

  it("is nothing without a DSN, so a self-hosted instance stays quiet", () => {
    expect(
      buildSentryClientConfig(props(JupiterTelemetry.SENTRY, ""), "published"),
    ).toBeUndefined();
  });
});

describe("readSentryClientConfig", () => {
  function documentWith(textContent: string | null): Document {
    return {
      getElementById: (id: string) =>
        id === SENTRY_CONFIG_ELEMENT_ID && textContent !== null
          ? { textContent }
          : null,
    } as unknown as Document;
  }

  it("reads what the server wrote", () => {
    const config = {
      dsn: "https://k@o0.ingest.sentry.io/1",
      environment: "production",
      release: "1.2.3",
      universe: "thrive",
      instance: "Main",
      service: "webui",
    };

    expect(
      readSentryClientConfig(documentWith(JSON.stringify(config))),
    ).toEqual(config);
  });

  it("is nothing where the server wrote nothing", () => {
    expect(readSentryClientConfig(documentWith(null))).toBeUndefined();
  });

  it("is nothing, rather than a failure, for a config it cannot read", () => {
    expect(readSentryClientConfig(documentWith("{not json"))).toBeUndefined();
  });
});
