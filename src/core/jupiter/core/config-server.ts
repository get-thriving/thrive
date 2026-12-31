import { existsSync } from "node:fs";

import {
  Env,
  Hosting,
  Instance,
  JupiterAuthProvider,
  JupiterCommerceBackend,
  JupiterCrmBackend,
  JupiterEmailVerificationStrategy,
  JupiterLocationResolver,
  JupiterNotificationsBackend,
  JupiterTelemetry,
  Universe,
} from "@jupiter/webapi-client";
import { config } from "dotenv";

import { checkedCommerceBackend } from "#/core/commerce-backend";
import { newOrGenerateInstance } from "#/core/instance";
import { parseTracesSampleRate } from "#/core/infra/telemetry/sentry/sentry-server";
import { checkedNotificationsBackend } from "#/core/notifications/notifications-backend";
import { effectiveHosting, isThriveUniverse } from "#/core/universe";

export interface GlobalPropertiesServer {
  publicName: string;
  description: string;
  universe: Universe;
  hosting: Hosting;
  env: Env;
  instance: Instance;
  version: string;
  authProvider: JupiterAuthProvider;
  emailVerificationStrategy: JupiterEmailVerificationStrategy;
  telemetry: JupiterTelemetry;
  // The DSN of this program's Sentry project. Empty unless one is set, which is
  // how a self-hosted instance stays out of ours (ADR 0026).
  sentryDsn: string;
  // The share of requests that are traced, from 0 to 1.
  sentryTracesSampleRate: number;
  crmBackend: JupiterCrmBackend;
  commerceBackend: JupiterCommerceBackend;
  notificationsBackend: JupiterNotificationsBackend;
  locationResolver: JupiterLocationResolver;
  hostedGlobalWebUiUrl: string;
  hostedGlobalPublishedUrl: string;
  globalHostedInfraRoot: string;
  communityUrl: string;
  appsStorageUrl: string;
  macStoreUrl: string;
  appStoreUrl: string;
  googlePlayStoreUrl: string;
  termsOfServiceUrl: string;
  privacyPolicyUrl: string;
}

// @secureFn
function loadGlobalPropertiesOnServer(): GlobalPropertiesServer {
  // Quiet, as its banner goes to stderr, which is reported as an error (ADR 0026).
  config({ path: `${process.cwd()}/../Config.global`, quiet: true });

  const universe = process.env.UNIVERSE as Universe;
  const hosting = effectiveHosting(universe, process.env.HOSTING);

  const globalProperties = {
    publicName: process.env.PUBLIC_NAME as string,
    description: process.env.DESCRIPTION as string,
    universe,
    hosting,
    env: process.env.ENV as Env,
    instance: process.env.RENDER
      ? newOrGenerateInstance(
          process.env.INSTANCE as string,
          process.env.RENDER_GIT_BRANCH as string,
        )
      : (process.env.INSTANCE as Instance),
    version: process.env.VERSION as string,
    // Google and Apple are not for a self-hosted instance, whatever it says.
    authProvider:
      hosting === Hosting.SELF_HOSTED
        ? JupiterAuthProvider.LOCAL
        : ((process.env.AUTH_PROVIDER ?? "local") as JupiterAuthProvider),
    emailVerificationStrategy: (process.env.EMAIL_VERIFICATION_STRATEGY ??
      "none") as JupiterEmailVerificationStrategy,
    telemetry: (process.env.TELEMETRY ?? "local") as JupiterTelemetry,
    sentryDsn: (process.env.SENTRY_DSN ?? "").trim(),
    sentryTracesSampleRate: parseTracesSampleRate(
      process.env.SENTRY_TRACES_SAMPLE_RATE,
    ),
    crmBackend: (process.env.CRM ?? "noop") as JupiterCrmBackend,
    commerceBackend: checkedCommerceBackend(process.env.COMMERCE, hosting),
    notificationsBackend: checkedNotificationsBackend(
      process.env.NOTIFICATIONS,
      hosting,
    ),
    locationResolver: (process.env.LOCATION_RESOLVER ??
      "noop") as JupiterLocationResolver,
    hostedGlobalWebUiUrl: process.env.HOSTED_GLOBAL_WEBUI_URL as string,
    hostedGlobalPublishedUrl: process.env.HOSTED_GLOBAL_PUBLISHED_URL as string,
    globalHostedInfraRoot: process.env.GLOBAL_HOSTED_INFRA_ROOT as string,
    communityUrl: process.env.COMMUNITY_URL as string,
    appsStorageUrl: process.env.APPS_STORAGE_URL as string,
    macStoreUrl: process.env.MAC_STORE_URL as string,
    appStoreUrl: process.env.APP_STORE_URL as string,
    googlePlayStoreUrl: process.env.GOOGLE_PLAY_STORE_URL as string,
    termsOfServiceUrl: process.env.TERMS_OF_SERVICE_URL as string,
    privacyPolicyUrl: process.env.PRIVACY_POLICY_URL as string,
  };

  return globalProperties;
}

export function resolveWebUiUrl(
  globalProperties: GlobalPropertiesServer,
): string {
  const webUiUrl = process.env.WEBUI_URL as string;

  if (
    isThriveUniverse(globalProperties.universe) &&
    globalProperties.env === Env.PRODUCTION
  ) {
    return globalProperties.hostedGlobalWebUiUrl;
  }

  return webUiUrl;
}

export function resolvePublishedUrl(
  globalProperties: GlobalPropertiesServer,
): string {
  const publishedUrl = process.env.PUBLISHED_URL as string;

  if (
    isThriveUniverse(globalProperties.universe) &&
    globalProperties.env === Env.PRODUCTION
  ) {
    return globalProperties.hostedGlobalPublishedUrl;
  }

  return publishedUrl;
}

export const GLOBAL_PROPERTIES = loadGlobalPropertiesOnServer();

/** Load Config.project and optional Config.project.secret from the same directory. */
export function loadConfigProjectEnv(configProjectPath: string): void {
  config({ path: configProjectPath, quiet: true });
  const secretsPath = `${configProjectPath}.secret`;
  if (existsSync(secretsPath)) {
    config({ path: secretsPath, override: true, quiet: true });
  }
}

// Each service calls this once from its own config module, mirroring the
// startup banners that the Python services print.
export function logServiceStartupBanner(serviceName: string) {
  console.log("=".repeat(80));
  console.log(`Starting Jupiter ${serviceName}:`);
  console.log(`  Version: ${GLOBAL_PROPERTIES.version}`);
  console.log(`  Universe: ${GLOBAL_PROPERTIES.universe}`);
  console.log(`  Environment: ${GLOBAL_PROPERTIES.env}`);
  console.log(`  Instance: ${GLOBAL_PROPERTIES.instance}`);
  console.log(`  Hosting: ${GLOBAL_PROPERTIES.hosting}`);
  console.log("-".repeat(80));
  console.log(`  Auth Provider: ${GLOBAL_PROPERTIES.authProvider}`);
  console.log(
    `  Email Verification Strategy: ${GLOBAL_PROPERTIES.emailVerificationStrategy}`,
  );
  console.log(`  CRM Backend: ${GLOBAL_PROPERTIES.crmBackend}`);
  console.log(`  Commerce Backend: ${GLOBAL_PROPERTIES.commerceBackend}`);
  console.log(
    `  Notifications Backend: ${GLOBAL_PROPERTIES.notificationsBackend}`,
  );
  console.log(`  Location Resolver: ${GLOBAL_PROPERTIES.locationResolver}`);
  console.log(`  Telemetry: ${GLOBAL_PROPERTIES.telemetry}`);
  console.log("=".repeat(80));
}
