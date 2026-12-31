import {
  Env,
  Hosting,
  JupiterAuthProvider,
  JupiterCommerceBackend,
  JupiterNotificationsBackend,
  JupiterCrmBackend,
  JupiterEmailVerificationStrategy,
  JupiterLocationResolver,
  JupiterTelemetry,
} from "@jupiter/webapi-client";
import { describe, expect, it } from "vitest";

import { serverToClientGlobalProperties } from "#/core/config-client";
import type { GlobalPropertiesServer } from "#/core/config-server";

const SERVER: GlobalPropertiesServer = {
  publicName: "Thrive",
  description: "Plan your life",
  universe: "dev",
  hosting: Hosting.SELF_HOSTED,
  env: Env.STAGING,
  instance: "home",
  version: "1.2.3",
  authProvider: JupiterAuthProvider.LOCAL,
  emailVerificationStrategy: JupiterEmailVerificationStrategy.NONE,
  telemetry: JupiterTelemetry.LOCAL,
  sentryDsn: "https://secret@sentry.example.com/1",
  sentryTracesSampleRate: 0.5,
  crmBackend: JupiterCrmBackend.NOOP,
  commerceBackend: JupiterCommerceBackend.NOOP,
  notificationsBackend: JupiterNotificationsBackend.PUSH,
  locationResolver: JupiterLocationResolver.NOOP,
  hostedGlobalWebUiUrl: "https://app.example.com",
  hostedGlobalPublishedUrl: "https://pub.example.com",
  globalHostedInfraRoot: "/infra",
  communityUrl: "https://community.example.com",
  appsStorageUrl: "https://apps.example.com",
  macStoreUrl: "https://mac.example.com",
  appStoreUrl: "https://ios.example.com",
  googlePlayStoreUrl: "https://play.example.com",
  termsOfServiceUrl: "https://example.com/terms",
  privacyPolicyUrl: "https://example.com/privacy",
};

describe("serverToClientGlobalProperties", () => {
  it("hands the browser what it needs, and nothing secret", () => {
    const client = serverToClientGlobalProperties(SERVER);

    expect(client).toEqual({
      publicName: "Thrive",
      description: "Plan your life",
      universe: "dev",
      hosting: Hosting.SELF_HOSTED,
      env: Env.STAGING,
      instance: "home",
      version: "1.2.3",
      authProvider: JupiterAuthProvider.LOCAL,
      telemetry: JupiterTelemetry.LOCAL,
      crmBackend: JupiterCrmBackend.NOOP,
      commerceBackend: JupiterCommerceBackend.NOOP,
      notificationsBackend: JupiterNotificationsBackend.PUSH,
      locationResolver: JupiterLocationResolver.NOOP,
      hostedGlobalDomain: "https://app.example.com",
      communityUrl: "https://community.example.com",
      termsOfServiceUrl: "https://example.com/terms",
      privacyPolicyUrl: "https://example.com/privacy",
    });
    expect(JSON.stringify(client)).not.toContain("secret");
  });
});
